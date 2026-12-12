"""Portefeuilles de projets par service (spec 004, PORT-30 à PORT-50)."""

from datetime import date

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.api.deps import (
    audit,
    check_portfolio,
    get_board_checked,
    get_current_user,
    portfolio_role,
    require_superadmin,
    workspace_role,
)
from app.api.schemas import (
    Assessment,
    LinkDecision,
    LinkRequest,
    PortfolioCreate,
    PortfolioMemberOut,
    PortfolioMemberSet,
    PortfolioOut,
    PortfolioProject,
    PortfolioSummary,
    PortfolioUpdate,
    ProjectFields,
    UserBrief,
)
from app.core.database import get_db
from app.core.models import (
    LINK_APPROVED,
    LINK_PENDING,
    LINK_REJECTED,
    PF_CONTRIBUTOR,
    PF_MANAGER,
    PF_VIEWER,
    ROLE_MEMBER,
    Board,
    Portfolio,
    PortfolioMember,
    User,
)
from app.core.projects import portfolio_info, project_indicators

router = APIRouter(tags=["portfolios"])


def _clear_portfolio(board: Board) -> None:
    """Le projet redevient hors portefeuille : plus de surcharge ni de criticité orphelines."""
    board.portfolio_id, board.portfolio_status, board.portfolio_note = None, None, ""
    board.override_health = board.override_cost = None
    board.override_time = board.override_resources = None
    board.override_comment, board.criticality = "", None


# ─── Rattachement (utilisé aussi à la création d'un projet) ────────────────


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


@router.post("/boards/{board_id}/portfolio", response_model=dict)
def link_board(
    board_id: int,
    body: LinkRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    board = get_board_checked(db, user, board_id, ROLE_MEMBER)
    if board.manager_id != user.id:
        raise HTTPException(
            status.HTTP_403_FORBIDDEN, "Seul le chef de projet peut demander le rattachement"
        )
    if body.portfolio_id is None:  # PORT-48 : retrait du portefeuille
        previous = board.portfolio_id
        _clear_portfolio(board)
        db.flush()
        db.refresh(board, ["portfolio"])
        audit(db, user, "portfolio_leave", "board", board.id, board.workspace_id, previous_portfolio_id=previous)
        db.commit()
        return portfolio_info(board)
    if board.portfolio_id == body.portfolio_id and board.portfolio_status != LINK_REJECTED:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Le projet est déjà rattaché à ce portefeuille")
    request_link(db, user, board, body.portfolio_id)
    db.commit()
    return portfolio_info(board)


@router.patch("/boards/{board_id}/assessment", response_model=dict)
def assess_board(
    board_id: int,
    body: Assessment,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """PORT-05, PORT-07, PORT-50 : surcharges de météo et criticité par un gestionnaire."""
    board = db.get(Board, board_id)
    if board is None or board.portfolio_id is None or portfolio_role(db, user, board.portfolio_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Projet introuvable")
    check_portfolio(db, user, board.portfolio_id, PF_MANAGER)
    if board.portfolio_status != LINK_APPROVED:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Seul un projet approuvé peut être évalué")
    changes = body.model_dump(exclude_unset=True)
    for key, value in changes.items():
        if key == "override_comment" and value is None:
            value = ""
        setattr(board, key, value)
    audit(db, user, "assessment", "board", board.id, board.workspace_id,
          portfolio_id=board.portfolio_id, **changes)
    db.commit()
    return portfolio_info(board)


# ─── Portefeuilles ──────────────────────────────────────────────────────────


@router.get("/portfolios", response_model=list[PortfolioSummary])
def my_portfolios(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """PORT-44 : uniquement ceux dont l'utilisateur est membre."""
    rows = db.execute(
        select(Portfolio, PortfolioMember.role)
        .join(PortfolioMember)
        .where(PortfolioMember.user_id == user.id)
        .order_by(Portfolio.name)
    ).all()
    return [PortfolioSummary(id=p.id, name=p.name, description=p.description, service=p.service, role=r) for p, r in rows]


@router.post("/portfolios", response_model=PortfolioSummary, status_code=201)
def create_portfolio(
    body: PortfolioCreate, admin: User = Depends(require_superadmin), db: Session = Depends(get_db)
):
    """PORT-30 : réservé aux administrateurs, qui désignent le premier gestionnaire."""
    manager = db.get(User, body.manager_id)
    if manager is None or not manager.is_active:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Gestionnaire introuvable")
    pf = Portfolio(name=body.name, description=body.description, service=body.service)
    pf.members.append(PortfolioMember(user_id=manager.id, role=PF_MANAGER))
    db.add(pf)
    db.flush()
    audit(db, admin, "create", "portfolio", pf.id, name=pf.name, manager_id=manager.id)
    db.commit()
    return PortfolioSummary(
        id=pf.id, name=pf.name, description=pf.description, service=pf.service,
        role=portfolio_role(db, admin, pf.id) or PF_VIEWER,
    )


@router.get("/admin/portfolios", response_model=list[PortfolioSummary])
def all_portfolios(admin: User = Depends(require_superadmin), db: Session = Depends(get_db)):
    """Liste d'administration (noms seulement, pas le contenu)."""
    return [
        PortfolioSummary(
            id=p.id, name=p.name, description=p.description, service=p.service,
            role=portfolio_role(db, admin, p.id) or PF_VIEWER,
        )
        for p in db.scalars(select(Portfolio).order_by(Portfolio.name))
    ]


@router.delete("/portfolios/{portfolio_id}", status_code=204)
def delete_portfolio(
    portfolio_id: int, admin: User = Depends(require_superadmin), db: Session = Depends(get_db)
):
    pf = db.get(Portfolio, portfolio_id)
    if pf is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Portefeuille introuvable")
    for board in pf.boards:  # PORT-30 : les projets sont détachés
        _clear_portfolio(board)
        audit(db, admin, "portfolio_detached", "board", board.id, board.workspace_id,
              portfolio_id=pf.id, portfolio_name=pf.name)
    audit(db, admin, "delete", "portfolio", pf.id, name=pf.name)
    db.delete(pf)
    db.commit()


def _project_out(board: Board, ws_name: str, managers: dict, can_open: bool, today: date) -> PortfolioProject:
    return PortfolioProject(
        **ProjectFields.model_validate(board).model_dump(),
        **portfolio_info(board),
        id=board.id,
        name=board.name,
        workspace_id=board.workspace_id,
        workspace_name=ws_name,
        manager=managers.get(board.manager_id),
        can_open=can_open,
        **project_indicators(board, today),
    )


@router.get("/portfolios/{portfolio_id}", response_model=PortfolioOut)
def get_portfolio(
    portfolio_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    """PORT-36, PORT-41, PORT-43."""
    role = check_portfolio(db, user, portfolio_id, PF_VIEWER)
    pf = db.get_one(Portfolio, portfolio_id)
    boards = db.scalars(
        select(Board)
        .where(Board.portfolio_id == portfolio_id)
        .options(selectinload(Board.columns), selectinload(Board.items), selectinload(Board.workspace))
        .order_by(Board.name)
    ).all()
    managers = {
        u.id: u
        for u in db.scalars(select(User).where(User.id.in_({b.manager_id for b in boards if b.manager_id})))
    }
    today = date.today()

    def out(b: Board) -> PortfolioProject:
        can_open = workspace_role(db, user, b.workspace_id) is not None
        return _project_out(b, b.workspace.name, managers, can_open, today)

    return PortfolioOut(
        id=pf.id,
        name=pf.name,
        description=pf.description,
        service=pf.service,
        role=role,
        projects=[out(b) for b in boards if b.portfolio_status == LINK_APPROVED],
        pending=[out(b) for b in boards if b.portfolio_status == LINK_PENDING] if role == PF_MANAGER else [],
    )


@router.patch("/portfolios/{portfolio_id}", response_model=PortfolioSummary)
def update_portfolio(
    portfolio_id: int,
    body: PortfolioUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    role = check_portfolio(db, user, portfolio_id, PF_MANAGER)
    pf = db.get_one(Portfolio, portfolio_id)
    changes = body.model_dump(exclude_unset=True, exclude_none=True)
    for key, value in changes.items():
        setattr(pf, key, value)
    audit(db, user, "update", "portfolio", pf.id, **changes)
    db.commit()
    return PortfolioSummary(id=pf.id, name=pf.name, description=pf.description, service=pf.service, role=role)


@router.post("/portfolios/{portfolio_id}/projects/{board_id}/decision", response_model=dict)
def decide_link(
    portfolio_id: int,
    board_id: int,
    body: LinkDecision,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """PORT-33 : approbation ou refus (avec motif) par un gestionnaire."""
    check_portfolio(db, user, portfolio_id, PF_MANAGER)
    board = db.get(Board, board_id)
    if board is None or board.portfolio_id != portfolio_id or board.portfolio_status != LINK_PENDING:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Aucune demande en attente pour ce projet")
    board.portfolio_status = LINK_APPROVED if body.approve else LINK_REJECTED
    board.portfolio_note = "" if body.approve else body.note.strip()
    audit(db, user, "portfolio_decision", "board", board.id, board.workspace_id,
          portfolio_id=portfolio_id, status=board.portfolio_status, note=board.portfolio_note)
    db.commit()
    return portfolio_info(board)


# ─── Membres ────────────────────────────────────────────────────────────────


@router.get("/portfolios/{portfolio_id}/members", response_model=list[PortfolioMemberOut])
def list_pf_members(
    portfolio_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    check_portfolio(db, user, portfolio_id, PF_VIEWER)
    members = db.scalars(
        select(PortfolioMember)
        .where(PortfolioMember.portfolio_id == portfolio_id)
        .options(selectinload(PortfolioMember.user))
    ).all()
    return [
        PortfolioMemberOut(user=UserBrief.model_validate(m.user), role=m.role)
        for m in sorted(members, key=lambda m: m.user.name.lower())
    ]


def _manager_count(db: Session, portfolio_id: int) -> int:
    return db.scalar(
        select(func.count()).where(
            PortfolioMember.portfolio_id == portfolio_id, PortfolioMember.role == PF_MANAGER
        )
    ) or 0


@router.put("/portfolios/{portfolio_id}/members", response_model=PortfolioMemberOut)
def set_pf_member(
    portfolio_id: int,
    body: PortfolioMemberSet,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """PORT-31."""
    check_portfolio(db, user, portfolio_id, PF_MANAGER)
    target = db.get(User, body.user_id)
    if target is None or not target.is_active:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Utilisateur introuvable")
    member = db.scalar(
        select(PortfolioMember).where(
            PortfolioMember.portfolio_id == portfolio_id, PortfolioMember.user_id == target.id
        )
    )
    if member is None:
        db.add(PortfolioMember(portfolio_id=portfolio_id, user_id=target.id, role=body.role))
    else:
        if member.role == PF_MANAGER and body.role != PF_MANAGER and _manager_count(db, portfolio_id) == 1:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Le portefeuille doit garder au moins un gestionnaire")
        member.role = body.role
    audit(db, user, "set_member", "portfolio", portfolio_id, user_id=target.id, role=body.role)
    db.commit()
    return PortfolioMemberOut(user=UserBrief.model_validate(target), role=body.role)


@router.delete("/portfolios/{portfolio_id}/members/{user_id}", status_code=204)
def remove_pf_member(
    portfolio_id: int,
    user_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    check_portfolio(db, user, portfolio_id, PF_MANAGER)
    member = db.scalar(
        select(PortfolioMember).where(
            PortfolioMember.portfolio_id == portfolio_id, PortfolioMember.user_id == user_id
        )
    )
    if member is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Membre introuvable")
    if member.role == PF_MANAGER and _manager_count(db, portfolio_id) == 1:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Le portefeuille doit garder au moins un gestionnaire")
    db.delete(member)
    audit(db, user, "remove_member", "portfolio", portfolio_id, user_id=user_id)
    db.commit()
