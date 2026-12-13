"""Opérations utilisées par plusieurs routes : rattachement d'un projet à un portefeuille,
choix d'un modèle utilisable et création d'un projet depuis un modèle."""

from datetime import date

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import audit, portfolio_role
from app.api.schemas import TemplateUse
from app.core.boards import new_board
from app.core.copying import apply_template
from app.core.models import (
    LINK_APPROVED,
    LINK_PENDING,
    PF_CONTRIBUTOR,
    PF_MANAGER,
    TEMPLATE_PROJECT,
    Board,
    PortfolioMember,
    Template,
    User,
)


def request_link(db: Session, user: User, board: Board, portfolio_id: int) -> None:
    """PORT-32 à PORT-34, PORT-46 : demande de rattachement par le chef de projet."""
    role = portfolio_role(db, user, portfolio_id)
    if role not in (PF_CONTRIBUTOR, PF_MANAGER):
        raise HTTPException(
            status.HTTP_403_FORBIDDEN,
            "Il faut être contributeur ou gestionnaire de ce portefeuille",
        )
    previous = board.portfolio_id
    board.portfolio_id = portfolio_id
    board.portfolio_status = LINK_APPROVED if role == PF_MANAGER else LINK_PENDING
    board.portfolio_note = ""
    db.flush()
    db.refresh(board, ["portfolio"])
    audit(
        db, user, "portfolio_request", "board", board.id, board.workspace_id,
        portfolio_id=portfolio_id, previous_portfolio_id=previous, status=board.portfolio_status,
    )


def portfolio_roles(db: Session, user: User) -> dict[int, str]:
    """Portefeuilles dont l'utilisateur est membre, avec son rôle."""
    return dict(db.execute(
        select(PortfolioMember.portfolio_id, PortfolioMember.role).where(PortfolioMember.user_id == user.id)
    ).all())


def usable_template(db: Session, user: User, template_id: int, kind: str) -> Template:
    """MOD-03, MOD-22 : son propre modèle personnel, ou un modèle approuvé d'un de ses portefeuilles."""
    t = db.get(Template, template_id)
    ok = t is not None and t.kind == kind and (
        (t.portfolio_id is None and t.author_id == user.id)
        or (t.status == LINK_APPROVED and t.portfolio_id in portfolio_roles(db, user))
    )
    if not ok:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Modèle introuvable")
    return t  # type: ignore[return-value]


def create_board_from_template(
    db: Session, user: User, workspace_id: int, name: str, use: TemplateUse
) -> Board:
    """MOD-30, MOD-31, MOD-33."""
    t = usable_template(db, user, use.template_id, TEMPLATE_PROJECT)
    board = new_board(db, workspace_id, name, phase="idea")
    board.manager_id = user.id
    apply_template(db, user, board, t.content, new_board=True, keep_dates=use.keep_dates,
                   start=use.start_date or date.today())
    audit(db, user, "create", "board", board.id, workspace_id, name=board.name,
          template_id=t.id, keep_dates=use.keep_dates)
    return board
