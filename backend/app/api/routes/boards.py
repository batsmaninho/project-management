"""Tableaux : colonnes, groupes, éléments et export Excel."""

import io
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import audit, get_board_checked, get_current_user
from app.api.schemas import (
    BoardOut,
    BoardUpdate,
    ColumnCreate,
    ColumnOut,
    ColumnUpdate,
    GroupCreate,
    GroupOut,
    GroupUpdate,
    ItemCreate,
    ItemOut,
    ItemUpdate,
    ProjectFields,
)
from app.core.columns import InvalidValue, default_settings, normalize_value
from app.core.database import get_db
from app.core.projects import portfolio_info
from app.core.models import (
    ROLE_MEMBER,
    ROLE_OWNER,
    ROLE_VIEWER,
    Board,
    BoardColumn,
    Group,
    Item,
    User,
    WorkspaceMember,
)
from app.api.deps import workspace_role

router = APIRouter(tags=["boards"])


def _member_users(db: Session, workspace_id: int) -> list[User]:
    return list(
        db.scalars(
            select(User)
            .join(WorkspaceMember, WorkspaceMember.user_id == User.id)
            .where(WorkspaceMember.workspace_id == workspace_id)
            .order_by(User.name)
        )
    )


def _next_position(db: Session, model, **filters) -> float:
    stmt = select(func.max(model.position))
    for key, value in filters.items():
        stmt = stmt.where(getattr(model, key) == value)
    return (db.scalar(stmt) or 0) + 1


def _get_child(db: Session, model, obj_id: int, user: User, min_role: str):
    """Charge une colonne / un groupe / un élément et vérifie les droits sur son tableau."""
    obj = db.get(model, obj_id)
    if obj is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Introuvable")
    try:
        board = get_board_checked(db, user, obj.board_id, min_role)
    except HTTPException as exc:
        if exc.status_code == status.HTTP_404_NOT_FOUND:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Introuvable") from None
        raise
    return obj, board


def _clean_values(
    db: Session, board: Board, values: dict[str, Any], current: dict[str, Any] | None = None
) -> dict[str, Any]:
    """Valide des valeurs de colonnes et les fusionne avec les valeurs actuelles."""
    columns = {str(c.id): c for c in board.columns}
    member_ids = {u.id for u in _member_users(db, board.workspace_id)}
    result = dict(current or {})
    for key, value in values.items():
        column = columns.get(str(key))
        if column is None:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, f"Colonne inconnue : {key}")
        if value is None or value == "":
            result.pop(str(key), None)
            continue
        try:
            result[str(key)] = normalize_value(column.type, column.settings, value, member_ids)
        except InvalidValue as exc:
            raise HTTPException(
                status.HTTP_422_UNPROCESSABLE_CONTENT, f"{column.title} : {exc}"
            ) from None
    return result


# ─── Tableau ────────────────────────────────────────────────────────────────


@router.get("/boards/{board_id}", response_model=BoardOut)
def get_board(board_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    board = get_board_checked(db, user, board_id, ROLE_VIEWER)
    return BoardOut(
        **ProjectFields.model_validate(board).model_dump(),
        **portfolio_info(board),
        id=board.id,
        workspace_id=board.workspace_id,
        name=board.name,
        description=board.description,
        role=workspace_role(db, user, board.workspace_id),
        columns=board.columns,
        groups=board.groups,
        items=board.items,
        members=_member_users(db, board.workspace_id),
    )


@router.patch("/boards/{board_id}", response_model=BoardOut)
def update_board(
    board_id: int,
    body: BoardUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    board = get_board_checked(db, user, board_id, ROLE_MEMBER)
    changes = body.model_dump(exclude_unset=True)
    if (
        "manager_id" in changes
        and changes["manager_id"] != board.manager_id
        and board.manager_id is not None
        and user.id != board.manager_id
        and workspace_role(db, user, board.workspace_id) != ROLE_OWNER
    ):
        raise HTTPException(
            status.HTTP_403_FORBIDDEN,
            "Seul le chef de projet ou un propriétaire de l'espace peut changer le chef de projet",
        )
    if changes.get("manager_id") is not None and changes["manager_id"] not in {
        u.id for u in _member_users(db, board.workspace_id)
    }:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, "Le chef de projet doit être membre de l'espace"
        )
    for key, value in changes.items():
        if value is None and key in (
            "name", "description", "phase", "health", "health_cost", "health_time",
            "health_resources", "priority", "sponsor", "health_comment",
        ):
            continue  # champs obligatoires : null ignoré
        setattr(board, key, value)
    if board.start_date and board.end_date and board.start_date > board.end_date:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, "La date de début doit précéder la date de fin"
        )
    audit(db, user, "update", "board", board.id, board.workspace_id, **body.model_dump(mode="json", exclude_unset=True))
    db.commit()
    return get_board(board_id, user, db)


@router.delete("/boards/{board_id}", status_code=204)
def delete_board(board_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    board = get_board_checked(db, user, board_id, ROLE_MEMBER)
    audit(db, user, "delete", "board", board.id, board.workspace_id, name=board.name)
    db.delete(board)
    db.commit()


# ─── Colonnes ───────────────────────────────────────────────────────────────


@router.post("/boards/{board_id}/columns", response_model=ColumnOut, status_code=201)
def create_column(
    board_id: int,
    body: ColumnCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    board = get_board_checked(db, user, board_id, ROLE_MEMBER)
    settings = default_settings(body.type)
    if body.type == "status" and body.labels:
        settings = {"labels": [label.model_dump() for label in body.labels]}
    column = BoardColumn(
        board_id=board.id,
        title=body.title,
        type=body.type,
        settings=settings,
        position=_next_position(db, BoardColumn, board_id=board.id),
    )
    db.add(column)
    db.flush()
    audit(db, user, "create", "column", column.id, board.workspace_id, title=column.title, type=column.type)
    db.commit()
    return column


@router.patch("/columns/{column_id}", response_model=ColumnOut)
def update_column(
    column_id: int,
    body: ColumnUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    column, board = _get_child(db, BoardColumn, column_id, user, ROLE_MEMBER)
    changes = body.model_dump(exclude_unset=True)
    if "labels" in changes:
        if column.type != "status":
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Seule une colonne statut a des étiquettes")
        labels = changes.pop("labels") or []
        if len({label["id"] for label in labels}) != len(labels):
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Identifiants d'étiquettes en double")
        column.settings = {**column.settings, "labels": labels}
        # Les éléments dont le statut a été supprimé repassent à « vide »
        kept = {label["id"] for label in labels}
        key = str(column.id)
        for item in board.items:
            if key in item.values and item.values[key] not in kept:
                item.values = {k: v for k, v in item.values.items() if k != key}
        changes["labels"] = [label["label"] for label in labels]
    for key in ("title", "position", "width"):
        if key in changes:
            setattr(column, key, changes[key])
    audit(db, user, "update", "column", column.id, board.workspace_id, **changes)
    db.commit()
    return column


@router.delete("/columns/{column_id}", status_code=204)
def delete_column(column_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    column, board = _get_child(db, BoardColumn, column_id, user, ROLE_MEMBER)
    key = str(column.id)
    for item in board.items:
        if key in item.values:
            item.values = {k: v for k, v in item.values.items() if k != key}
    audit(db, user, "delete", "column", column.id, board.workspace_id, title=column.title)
    db.delete(column)
    db.commit()


# ─── Groupes ────────────────────────────────────────────────────────────────


@router.post("/boards/{board_id}/groups", response_model=GroupOut, status_code=201)
def create_group(
    board_id: int,
    body: GroupCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    board = get_board_checked(db, user, board_id, ROLE_MEMBER)
    group = Group(
        board_id=board.id,
        title=body.title,
        color=body.color,
        position=_next_position(db, Group, board_id=board.id),
    )
    db.add(group)
    db.flush()
    audit(db, user, "create", "group", group.id, board.workspace_id, title=group.title)
    db.commit()
    return group


@router.patch("/groups/{group_id}", response_model=GroupOut)
def update_group(
    group_id: int,
    body: GroupUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    group, board = _get_child(db, Group, group_id, user, ROLE_MEMBER)
    changes = body.model_dump(exclude_unset=True)
    for key, value in changes.items():
        setattr(group, key, value)
    audit(db, user, "update", "group", group.id, board.workspace_id, **changes)
    db.commit()
    return group


@router.delete("/groups/{group_id}", status_code=204)
def delete_group(group_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    group, board = _get_child(db, Group, group_id, user, ROLE_MEMBER)
    if len(board.groups) <= 1:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Un tableau doit garder au moins un groupe")
    audit(db, user, "delete", "group", group.id, board.workspace_id, title=group.title)
    db.delete(group)
    db.commit()


# ─── Éléments ───────────────────────────────────────────────────────────────


def _check_group(board: Board, group_id: int) -> None:
    if group_id not in {g.id for g in board.groups}:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Groupe inconnu pour ce tableau")


@router.post("/boards/{board_id}/items", response_model=ItemOut, status_code=201)
def create_item(
    board_id: int,
    body: ItemCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    board = get_board_checked(db, user, board_id, ROLE_MEMBER)
    _check_group(board, body.group_id)
    item = Item(
        board_id=board.id,
        group_id=body.group_id,
        name=body.name,
        values=_clean_values(db, board, body.values),
        position=_next_position(db, Item, group_id=body.group_id),
        created_by_id=user.id,
    )
    db.add(item)
    db.flush()
    audit(db, user, "create", "item", item.id, board.workspace_id, name=item.name)
    db.commit()
    return item


@router.patch("/items/{item_id}", response_model=ItemOut)
def update_item(
    item_id: int,
    body: ItemUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    item, board = _get_child(db, Item, item_id, user, ROLE_MEMBER)
    changes = body.model_dump(exclude_unset=True)
    if "group_id" in changes:
        _check_group(board, changes["group_id"])
    if changes.get("values") is not None:
        item.values = _clean_values(db, board, changes["values"], item.values)
    for key in ("name", "group_id", "position"):
        if key in changes:
            setattr(item, key, changes[key])
    audit(db, user, "update", "item", item.id, board.workspace_id, **body.model_dump(mode="json", exclude_unset=True))
    db.commit()
    return item


@router.delete("/items/{item_id}", status_code=204)
def delete_item(item_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    item, board = _get_child(db, Item, item_id, user, ROLE_MEMBER)
    audit(db, user, "delete", "item", item.id, board.workspace_id, name=item.name)
    db.delete(item)
    db.commit()


# ─── Export Excel ───────────────────────────────────────────────────────────


def _display(column: BoardColumn, value: Any, users: dict[int, str]) -> Any:
    if value is None:
        return ""
    if column.type == "status":
        labels = {label["id"]: label["label"] for label in column.settings.get("labels", [])}
        return labels.get(value, "")
    if column.type == "person":
        return users.get(value, "")
    return value


def _safe_cell(value: Any) -> Any:
    """Neutralise les textes qu'Excel interpréterait comme des formules."""
    if isinstance(value, str) and value[:1] in ("=", "+", "-", "@"):
        return "'" + value
    return value


@router.get("/boards/{board_id}/export.xlsx")
def export_board(board_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    board = get_board_checked(db, user, board_id, ROLE_VIEWER)
    users = {u.id: u.name for u in _member_users(db, board.workspace_id)}
    wb = Workbook()
    ws = wb.active
    ws.title = board.name[:31] or "Tableau"
    header = ["Groupe", "Élément"] + [c.title for c in board.columns]
    ws.append(header)
    for cell in ws[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="323338")
    groups = {g.id: g for g in board.groups}
    items = sorted(board.items, key=lambda i: (groups[i.group_id].position, i.position))
    for item in items:
        row = [groups[item.group_id].title, item.name]
        row += [_display(c, item.values.get(str(c.id)), users) for c in board.columns]
        ws.append([_safe_cell(v) for v in row])
    for idx, _ in enumerate(header, start=1):
        ws.column_dimensions[ws.cell(1, idx).column_letter].width = 22
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    filename = f"tableau-{board.id}.xlsx"
    return StreamingResponse(
        buf,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
