"""Espaces de travail, membres et création de tableaux."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session, selectinload

from app.api.deps import audit, check_workspace, get_current_user
from app.api.schemas import (
    AuditOut,
    BoardBrief,
    BoardCreate,
    MemberOut,
    MemberSet,
    UserBrief,
    WorkspaceCreate,
    WorkspaceOut,
    brief,
)
from app.core.database import get_db
from app.core.models import (
    ROLE_MEMBER,
    ROLE_OWNER,
    ROLE_VIEWER,
    AuditLog,
    Board,
    BoardColumn,
    Group,
    User,
    Workspace,
    WorkspaceMember,
    WorkspaceRole,
)
from app.core.columns import default_settings
from app.core.palette import COULEUR_PAR_DEFAUT

router = APIRouter(prefix="/workspaces", tags=["workspaces"])


def _out(ws: Workspace, role: WorkspaceRole) -> WorkspaceOut:
    return WorkspaceOut(
        id=ws.id,
        name=ws.name,
        role=role,
        boards=[BoardBrief.model_validate(b) for b in ws.boards],
    )


@router.get("", response_model=list[WorkspaceOut])
def list_workspaces(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.execute(
        select(Workspace, WorkspaceMember.role)
        .join(WorkspaceMember)
        .where(WorkspaceMember.user_id == user.id)
        .options(selectinload(Workspace.boards))
        .order_by(Workspace.name)
    ).all()
    return [_out(ws, role) for ws, role in rows]


@router.post("", response_model=WorkspaceOut, status_code=201)
def create_workspace(
    body: WorkspaceCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    ws = Workspace(name=body.name)
    ws.members.append(WorkspaceMember(user_id=user.id, role=ROLE_OWNER))
    db.add(ws)
    db.flush()
    audit(db, user, "create", "workspace", ws.id, ws.id, name=ws.name)
    db.commit()
    return _out(ws, ROLE_OWNER)


@router.patch("/{workspace_id}", response_model=WorkspaceOut)
def rename_workspace(
    workspace_id: int,
    body: WorkspaceCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    role = check_workspace(db, user, workspace_id, ROLE_OWNER)
    ws = db.get_one(Workspace, workspace_id)
    ws.name = body.name
    audit(db, user, "update", "workspace", ws.id, ws.id, name=ws.name)
    db.commit()
    return _out(ws, role)


@router.delete("/{workspace_id}", status_code=204)
def delete_workspace(
    workspace_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    check_workspace(db, user, workspace_id, ROLE_OWNER)
    ws = db.get_one(Workspace, workspace_id)
    # ESP-09 : supprime aussi les membres et tous les projets (éléments compris)
    audit(db, user, "delete", "workspace", ws.id, None, name=ws.name, boards=len(ws.boards))
    # Suppression en une requête : la base supprime le reste en cascade (clés ON DELETE CASCADE)
    db.execute(delete(Workspace).where(Workspace.id == ws.id))
    db.commit()


# ─── Membres ────────────────────────────────────────────────────────────────


@router.get("/{workspace_id}/members", response_model=list[MemberOut])
def list_members(
    workspace_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    check_workspace(db, user, workspace_id, ROLE_VIEWER)
    members = db.scalars(
        select(WorkspaceMember)
        .where(WorkspaceMember.workspace_id == workspace_id)
        .options(selectinload(WorkspaceMember.user))
    ).all()
    return [
        MemberOut(user=UserBrief.model_validate(m.user), role=m.role)
        for m in sorted(members, key=lambda m: m.user.name.lower())
    ]


def _owner_count(db: Session, workspace_id: int) -> int:
    return db.scalar(
        select(func.count()).where(
            WorkspaceMember.workspace_id == workspace_id, WorkspaceMember.role == ROLE_OWNER
        )
    ) or 0


@router.put("/{workspace_id}/members", response_model=MemberOut)
def set_member(
    workspace_id: int,
    body: MemberSet,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Ajoute un membre ou change son rôle."""
    check_workspace(db, user, workspace_id, ROLE_OWNER)
    target = db.get(User, body.user_id)
    if target is None or not target.is_active:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Utilisateur introuvable")
    member = db.scalar(
        select(WorkspaceMember).where(
            WorkspaceMember.workspace_id == workspace_id, WorkspaceMember.user_id == target.id
        )
    )
    if member is None:
        member = WorkspaceMember(workspace_id=workspace_id, user_id=target.id, role=body.role)
        db.add(member)
        action = "add_member"
    else:
        if member.role == ROLE_OWNER and body.role != ROLE_OWNER and _owner_count(db, workspace_id) == 1:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "L'espace doit garder au moins un propriétaire")
        member.role = body.role
        action = "set_role"
    audit(db, user, action, "workspace", workspace_id, workspace_id, user_id=target.id, role=body.role)
    db.commit()
    return MemberOut(user=UserBrief.model_validate(target), role=body.role)


@router.delete("/{workspace_id}/members/{user_id}", status_code=204)
def remove_member(
    workspace_id: int,
    user_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    check_workspace(db, user, workspace_id, ROLE_OWNER)
    member = db.scalar(
        select(WorkspaceMember).where(
            WorkspaceMember.workspace_id == workspace_id, WorkspaceMember.user_id == user_id
        )
    )
    if member is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Membre introuvable")
    if member.role == ROLE_OWNER and _owner_count(db, workspace_id) == 1:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "L'espace doit garder au moins un propriétaire")
    db.delete(member)
    audit(db, user, "remove_member", "workspace", workspace_id, workspace_id, user_id=user_id)
    db.commit()


# ─── Tableaux ───────────────────────────────────────────────────────────────


def create_board_with_defaults(db: Session, workspace_id: int, name: str, description: str = "") -> Board:
    position = (db.scalar(select(func.max(Board.position)).where(Board.workspace_id == workspace_id)) or 0) + 1
    board = Board(workspace_id=workspace_id, name=name, description=description, position=position)
    board.columns = [
        BoardColumn(title="Statut", type="status", settings=default_settings("status"), position=1),
        BoardColumn(title="Responsable", type="person", settings={}, position=2),
        # DEP-02 : chronologie (début / fin) à la place de l'échéance
        BoardColumn(title="Début → Fin", type="timeline", settings={}, position=3, width=200),
        # CHG-01 : charge en jours-homme
        BoardColumn(title="Charge prévue", type="number", settings={"role": "load_planned", "unit": "j"}, position=4, width=120),
        BoardColumn(title="Charge consommée", type="number", settings={"role": "load_spent", "unit": "j"}, position=5, width=140),
        BoardColumn(title="Dépend de", type="dependency", settings={}, position=6, width=180),  # DEP-20
    ]
    board.groups = [Group(title="Nouveau groupe", color=COULEUR_PAR_DEFAUT, position=1)]
    db.add(board)
    db.flush()
    return board


@router.post("/{workspace_id}/boards", response_model=BoardBrief, status_code=201)
def create_board(
    workspace_id: int,
    body: BoardCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """PORT-02, PORT-32 : le créateur est chef de projet ; portefeuille facultatif."""
    from app.api.routes.portfolios import request_link
    from app.api.routes.templates import create_board_from_template
    from app.api.schemas import TemplateUse

    check_workspace(db, user, workspace_id, ROLE_MEMBER)
    if body.template_id is not None:  # MOD-30, MOD-31
        use = TemplateUse(template_id=body.template_id, keep_dates=body.keep_dates, start_date=body.start_date)
        board = create_board_from_template(db, user, workspace_id, body.name, use)
    else:
        board = create_board_with_defaults(db, workspace_id, body.name, body.description)
        board.manager_id = user.id
        audit(db, user, "create", "board", board.id, workspace_id, name=board.name)
    if body.portfolio_id is not None:
        request_link(db, user, board, body.portfolio_id)  # lève 403 si pas contributeur
    db.commit()
    return board


# ─── Journal d'audit ────────────────────────────────────────────────────────


@router.get("/{workspace_id}/audit", response_model=list[AuditOut])
def workspace_audit(
    workspace_id: int,
    limit: int = 100,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    check_workspace(db, user, workspace_id, ROLE_OWNER)
    logs = db.scalars(
        select(AuditLog)
        .where(AuditLog.workspace_id == workspace_id)
        .order_by(AuditLog.at.desc(), AuditLog.id.desc())
        .limit(min(max(limit, 1), 500))
    ).all()
    users = {u.id: u for u in db.scalars(select(User).where(User.id.in_({log.user_id for log in logs if log.user_id})))}
    return [
        AuditOut(
            id=log.id, at=log.at, user=brief(users.get(log.user_id) if log.user_id else None), entity=log.entity,
            entity_id=log.entity_id, action=log.action, details=log.details,
        )
        for log in logs
    ]
