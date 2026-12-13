"""Dépendances communes : utilisateur connecté et contrôle des droits."""

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.models import (
    PF_CONTRIBUTOR,
    PF_MANAGER,
    PF_VIEWER,
    PortfolioMember,
    PortfolioRole,
    ROLE_MEMBER,
    ROLE_OWNER,
    ROLE_VIEWER,
    AuditLog,
    Board,
    User,
    WorkspaceMember,
    WorkspaceRole,
)
from app.core.security import read_session_token
from app.core.settings import get_settings

_RANK = {ROLE_VIEWER: 1, ROLE_MEMBER: 2, ROLE_OWNER: 3}


def get_current_user(request: Request, db: Session = Depends(get_db)) -> User:
    token = request.cookies.get(get_settings().COOKIE_NAME)
    user_id = read_session_token(token) if token else None
    user = db.get(User, user_id) if user_id else None
    if user is None or not user.is_active:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Non authentifié")
    return user


def require_superadmin(user: User = Depends(get_current_user)) -> User:
    if not user.is_superadmin:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Réservé aux administrateurs")
    return user


def workspace_role(db: Session, user: User, workspace_id: int) -> WorkspaceRole | None:
    return db.scalar(
        select(WorkspaceMember.role).where(
            WorkspaceMember.workspace_id == workspace_id,
            WorkspaceMember.user_id == user.id,
        )
    )


def check_workspace(db: Session, user: User, workspace_id: int, min_role: str) -> WorkspaceRole:
    """Vérifie l'accès à un espace. Renvoie 404 si l'utilisateur n'en est pas membre,
    pour ne pas révéler l'existence des espaces des autres."""
    role = workspace_role(db, user, workspace_id)
    if role is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Espace introuvable")
    if _RANK[role] < _RANK[min_role]:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Droits insuffisants")
    return role


_PF_RANK = {PF_VIEWER: 1, PF_CONTRIBUTOR: 2, PF_MANAGER: 3}


def portfolio_role(db: Session, user: User, portfolio_id: int) -> PortfolioRole | None:
    return db.scalar(
        select(PortfolioMember.role).where(
            PortfolioMember.portfolio_id == portfolio_id,
            PortfolioMember.user_id == user.id,
        )
    )


def check_portfolio(db: Session, user: User, portfolio_id: int, min_role: str) -> PortfolioRole:
    """PORT-37 : un non-membre reçoit 404, comme pour les espaces."""
    role = portfolio_role(db, user, portfolio_id)
    if role is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Portefeuille introuvable")
    if _PF_RANK[role] < _PF_RANK[min_role]:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Droits insuffisants sur ce portefeuille")
    return role


def get_board_checked(db: Session, user: User, board_id: int, min_role: str) -> Board:
    board = db.get(Board, board_id)
    if board is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Tableau introuvable")
    try:
        check_workspace(db, user, board.workspace_id, min_role)
    except HTTPException as exc:
        if exc.status_code == status.HTTP_404_NOT_FOUND:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Tableau introuvable") from None
        raise
    return board


def get_child_checked(db: Session, model, obj_id: int, user: User, min_role: str):
    """Charge une colonne, un groupe ou un élément et vérifie les droits sur son projet.
    Renvoie 404 « Introuvable » si l'objet n'existe pas ou si l'utilisateur n'a pas accès à l'espace."""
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


def audit(
    db: Session,
    user: User | None,
    action: str,
    entity: str,
    entity_id: int | None = None,
    workspace_id: int | None = None,
    **details,
) -> None:
    db.add(
        AuditLog(
            user_id=user.id if user else None,
            workspace_id=workspace_id,
            entity=entity,
            entity_id=entity_id,
            action=action,
            details=details,
        )
    )
