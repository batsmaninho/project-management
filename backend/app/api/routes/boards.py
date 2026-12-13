"""Tableaux : colonnes, groupes, éléments et export Excel."""

import io
import re
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import audit, check_workspace, get_board_checked, get_current_user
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
    UserBrief,
)
from datetime import date

from app.core import planning
from app.core.columns import LOAD_ROLES, InvalidValue, default_settings, normalize_value
from app.core.database import get_db
from app.core.projects import load_column_ids, load_totals, portfolio_info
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
        if value is None or value == "" or value == []:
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
        role=check_workspace(db, user, board.workspace_id, ROLE_VIEWER),
        columns=[ColumnOut.model_validate(c) for c in board.columns],
        groups=[GroupOut.model_validate(g) for g in board.groups],
        items=[ItemOut.model_validate(i) for i in board.items],
        members=[UserBrief.model_validate(u) for u in _member_users(db, board.workspace_id)],
        **load_totals(board),
        planning_end=planning.planning_end(board, {i.id: i.values for i in board.items}),
        planning_version=planning.planning_version(board),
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
    if body.type == "dependency" and planning.dependency_column(board) is not None:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, "Le tableau a déjà une colonne « Dépend de »"
        )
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
    if column.settings.get("role") in LOAD_ROLES:  # CHG-04
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, "Les colonnes de charge ne peuvent pas être supprimées"
        )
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
    _drop_dependencies_to(board, {i.id for i in board.items if i.group_id == group.id})
    db.delete(group)
    db.commit()


# ─── Éléments ───────────────────────────────────────────────────────────────


def _check_group(board: Board, group_id: int) -> None:
    if group_id not in {g.id for g in board.groups}:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Groupe inconnu pour ce tableau")


def _unprocessable(message: str) -> HTTPException:
    return HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, message)


def _fr(iso: str) -> str:
    return date.fromisoformat(iso).strftime("%d/%m/%Y")


def _check_item_rules(
    board: Board,
    item_id: int | None,
    parent_id: int | None,
    is_milestone: bool,
    has_children: bool,
    values: dict[str, Any],
    changed: set[str],
) -> None:
    """Règles propres aux sous-éléments, à la charge, aux jalons et aux dépendances."""
    load_keys = set(load_column_ids(board).values())
    if changed & load_keys and any(k in values for k in changed & load_keys):
        if is_milestone:
            raise _unprocessable("Un jalon n'a pas de charge")  # DEP-11
        if has_children:  # CHG-10
            raise _unprocessable("La charge d'une tâche avec sous-éléments est la somme de leurs charges")
    tl = planning.timeline_column(board)
    if is_milestone and tl is not None and (v := values.get(str(tl.id))) and v["start"] != v["end"]:
        raise _unprocessable("Un jalon n'a qu'une date : début et fin identiques")  # DEP-10
    dep = planning.dependency_column(board)
    if dep is None or str(dep.id) not in changed or not values.get(str(dep.id)):
        return
    if parent_id is not None:
        raise _unprocessable("Un sous-élément n'a pas de dépendances")  # DEP-22
    targets = values[str(dep.id)]
    tasks = {i.id for i in board.items if i.parent_id is None}
    if item_id in targets:
        raise _unprocessable("Un élément ne peut pas dépendre de lui-même")
    if not set(targets) <= tasks:
        raise _unprocessable("Dépend de : élément inconnu dans ce projet (tâches et jalons uniquement)")
    graph = {i.id: list(i.values.get(str(dep.id)) or []) for i in board.items if i.parent_id is None}
    graph[item_id if item_id is not None else -1] = targets
    if planning.has_cycle(graph):
        raise _unprocessable("Cette dépendance crée une boucle")  # DEP-23


def _drop_dependencies_to(board: Board, removed: set[int]) -> None:
    """DEP-29 : supprimer un élément retire les dépendances vers lui."""
    dep = planning.dependency_column(board)
    if dep is None or not removed:
        return
    key = str(dep.id)
    for other in board.items:
        targets = other.values.get(key)
        if targets and set(targets) & removed:
            kept = [t for t in targets if t not in removed]
            other.values = {k: v for k, v in other.values.items() if k != key} | ({key: kept} if kept else {})


@router.post("/boards/{board_id}/items", response_model=ItemOut, status_code=201)
def create_item(
    board_id: int,
    body: ItemCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    board = get_board_checked(db, user, board_id, ROLE_MEMBER)
    group_id = body.group_id
    if body.parent_id is not None:
        parent = db.get(Item, body.parent_id)
        if parent is None or parent.board_id != board.id:
            raise _unprocessable("Tâche parente inconnue pour ce tableau")
        if parent.parent_id is not None:
            raise _unprocessable("Un sous-élément ne peut pas avoir de sous-éléments")  # SUB-02
        if parent.is_milestone:
            raise _unprocessable("Un jalon n'a pas de sous-éléments")  # DEP-11
        if body.is_milestone:
            raise _unprocessable("Un sous-élément ne peut pas être un jalon")
        group_id = parent.group_id  # SUB-04 : le sous-élément suit sa tâche
    _check_group(board, group_id)
    values = _clean_values(db, board, body.values)
    _check_item_rules(board, None, body.parent_id, body.is_milestone, False, values, set(values))
    item = Item(
        board_id=board.id,
        group_id=group_id,
        parent_id=body.parent_id,
        is_milestone=body.is_milestone,
        name=body.name,
        values=values,
        position=_next_position(db, Item, group_id=group_id),
        created_by_id=user.id,
    )
    db.add(item)
    db.flush()
    db.refresh(board, ["items"])
    if planning.propagate(board, {i.id: dict(i.values) for i in board.items}):
        raise _unprocessable("Les dates de cet élément ne respectent pas ses dépendances")
    audit(
        db, user, "create", "item", item.id, board.workspace_id,
        name=item.name, parent_id=item.parent_id, is_milestone=item.is_milestone,
    )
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
    changes = body.model_dump(exclude_unset=True, exclude={"apply_shifts", "planning_version"})
    children = [i for i in board.items if i.parent_id == item.id]
    if "group_id" in changes:
        if item.parent_id is not None and changes["group_id"] != item.group_id:
            raise _unprocessable("Un sous-élément reste dans le groupe de sa tâche")  # SUB-05
        _check_group(board, changes["group_id"])
    is_milestone = item.is_milestone if changes.get("is_milestone") is None else changes["is_milestone"]
    new_values = dict(item.values)
    if is_milestone and not item.is_milestone:  # DEP-10, DEP-11 : passage en jalon
        if item.parent_id is not None:
            raise _unprocessable("Un sous-élément ne peut pas être un jalon")
        if children:
            raise _unprocessable("Une tâche avec sous-éléments ne peut pas devenir un jalon")
        load_keys = set(load_column_ids(board).values())
        new_values = {k: v for k, v in new_values.items() if k not in load_keys}
        tl = planning.timeline_column(board)
        if tl is not None and (v := new_values.get(str(tl.id))):
            new_values[str(tl.id)] = {"start": v["end"], "end": v["end"]}
    changed: set[str] = set()
    if changes.get("values") is not None:
        changed = {str(k) for k in changes["values"]}
        new_values = _clean_values(db, board, changes["values"], new_values)
    _check_item_rules(board, item.id, item.parent_id, is_milestone, bool(children), new_values, changed)

    # Planning : contrôle des dépendances et report automatique (DEP-21, DEP-24, DEP-50 à DEP-56)
    tl, dep = planning.timeline_column(board), planning.dependency_column(board)
    shifts: dict[int, int] = {}
    if (
        tl is not None and dep is not None and item.parent_id is None
        and (changed & {str(tl.id), str(dep.id)} or is_milestone != item.is_milestone)
    ):
        before = {i.id: dict(i.values) for i in board.items}
        after = {**before, item.id: new_values}
        tl_key, dep_key = str(tl.id), str(dep.id)
        need = planning.required_start(item.id, after, tl_key, dep_key)
        own = new_values.get(tl_key)
        if tl_key in changed and dep_key not in changed and own and need and date.fromisoformat(own["start"]) < need:
            raise _unprocessable(
                f"« {item.name} » ne peut pas commencer avant le {need.strftime('%d/%m/%Y')} : "
                "il dépend d'éléments qui finissent plus tard"
            )
        shifts = planning.propagate(board, after)
        if shifts:
            current_version = planning.planning_version(board)
            if not body.apply_shifts or body.planning_version != current_version:
                detail = planning.impact(board, item, before, after, shifts)
                raise HTTPException(
                    status.HTTP_409_CONFLICT,
                    {
                        "message": "Cette modification décale d'autres éléments : confirmation requise",
                        "impact": detail,
                    },
                )
            new_values = after[item.id]
            by_id = {i.id: i for i in board.items}
            for other_id, delta in shifts.items():
                if other_id == item.id:
                    continue
                other = by_id[other_id]
                old = other.values.get(tl_key)
                other.values = after[other_id]
                audit(
                    db, user, "planning_shift", "item", other.id, board.workspace_id,
                    name=other.name, cause_item_id=item.id, old=old, new=after[other_id][tl_key],
                    delta_days=delta,
                )

    item.values = new_values
    item.is_milestone = is_milestone
    for key in ("name", "group_id", "position"):
        if key in changes:
            setattr(item, key, changes[key])
    if "group_id" in changes:  # SUB-04 : les sous-éléments suivent leur tâche
        for child in children:
            child.group_id = changes["group_id"]
    audit(
        db, user, "update", "item", item.id, board.workspace_id,
        **body.model_dump(mode="json", exclude_unset=True, exclude={"apply_shifts", "planning_version"}),
        **({"shifted_items": len(shifts)} if shifts else {}),
    )
    db.commit()
    return item


@router.delete("/items/{item_id}", status_code=204)
def delete_item(item_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    item, board = _get_child(db, Item, item_id, user, ROLE_MEMBER)
    audit(db, user, "delete", "item", item.id, board.workspace_id, name=item.name, parent_id=item.parent_id)
    _drop_dependencies_to(board, {item.id})
    db.delete(item)
    db.commit()


# ─── Export Excel ───────────────────────────────────────────────────────────


def _display(column: BoardColumn, value: Any, users: dict[int, str], names: dict[int, str]) -> Any:
    if value is None:
        return ""
    if column.type == "status":
        labels = {label["id"]: label["label"] for label in column.settings.get("labels", [])}
        return labels.get(value, "")
    if column.type == "person":
        return users.get(value, "")
    if column.type == "timeline":
        return f"{_fr(value['start'])} → {_fr(value['end'])}"
    if column.type == "dependency":
        return ", ".join(names.get(v, "") for v in value)
    return value


def _safe_cell(value: Any) -> Any:
    """Neutralise les textes qu'Excel interpréterait comme des formules."""
    if isinstance(value, str) and value[:1] in ("=", "+", "-", "@"):
        return "'" + value
    return value


def _sheet_title(name: str) -> str:
    """Nom d'onglet Excel valide : sans / \\ ? * [ ] :, 31 caractères, sans apostrophe aux bords."""
    title = re.sub(r"[/\\?*\[\]:]", "-", name)[:31].strip().strip("'").strip()
    return title or "Tableau"


@router.get("/boards/{board_id}/export.xlsx")
def export_board(board_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    board = get_board_checked(db, user, board_id, ROLE_VIEWER)
    users = {u.id: u.name for u in _member_users(db, board.workspace_id)}
    wb = Workbook()
    ws = wb.active
    ws.title = _sheet_title(board.name)
    header = ["Groupe", "Élément"] + [c.title for c in board.columns]
    ws.append([_safe_cell(v) for v in header])  # EXP-03 : en-têtes compris
    for cell in ws[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="323338")
    groups = {g.id: g for g in board.groups}
    names = {i.id: i.name for i in board.items}
    tasks = sorted(
        (i for i in board.items if i.parent_id is None), key=lambda i: (groups[i.group_id].position, i.position)
    )
    for task in tasks:  # SUB-24 : sous-éléments sous leur tâche
        subs = sorted((i for i in board.items if i.parent_id == task.id), key=lambda i: i.position)
        for item in [task, *subs]:
            label = ("↳ " if item.parent_id else "") + ("◆ " if item.is_milestone else "") + item.name
            row = [groups[item.group_id].title, label]
            row += [_display(c, item.values.get(str(c.id)), users, names) for c in board.columns]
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
