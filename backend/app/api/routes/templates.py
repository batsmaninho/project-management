"""Duplication et modèles de groupes et de projets (spec 015)."""

from datetime import date

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import (
    audit,
    check_portfolio,
    check_workspace,
    get_board_checked,
    get_current_user,
    portfolio_role,
)
from app.api.schemas import (
    BoardBrief,
    DuplicateBoardIn,
    DuplicateGroupIn,
    GroupOut,
    LinkDecision,
    MyTemplates,
    PortfolioTemplates,
    TemplateCatalog,
    TemplateOut,
    TemplatePropose,
    TemplateSave,
    TemplateUpdate,
    TemplateUse,
    brief,
)
from app.core.copying import apply_template, duplicate_board, duplicate_group, snapshot
from app.core.database import get_db
from app.core.models import (
    LINK_APPROVED,
    LINK_PENDING,
    LINK_REJECTED,
    PF_CONTRIBUTOR,
    PF_MANAGER,
    PF_VIEWER,
    ROLE_MEMBER,
    TEMPLATE_GROUP,
    TEMPLATE_PROJECT,
    Board,
    Group,
    PortfolioMember,
    Template,
    User,
    WorkspaceMember,
)

router = APIRouter(tags=["templates"])


def _out(t: Template) -> TemplateOut:
    return TemplateOut(
        id=t.id, kind=t.kind, name=t.name, description=t.description, author=brief(t.author),
        portfolio_id=t.portfolio_id, portfolio_name=t.portfolio.name if t.portfolio else None,
        status=t.status, note=t.note, created_at=t.created_at,
    )


def _group_checked(db: Session, user: User, group_id: int, min_role: str) -> tuple[Group, Board]:
    group = db.get(Group, group_id)
    if group is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Introuvable")
    try:
        board = get_board_checked(db, user, group.board_id, min_role)
    except HTTPException as exc:
        if exc.status_code == status.HTTP_404_NOT_FOUND:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Introuvable") from None
        raise
    return group, board


def _new_board(db: Session, workspace_id: int, name: str) -> Board:
    position = (db.scalar(select(func.max(Board.position)).where(Board.workspace_id == workspace_id)) or 0) + 1
    board = Board(workspace_id=workspace_id, name=name, position=position, phase="idea")
    db.add(board)
    db.flush()
    return board


def _member_ids(db: Session, workspace_id: int) -> set[int]:
    return set(db.scalars(select(WorkspaceMember.user_id).where(WorkspaceMember.workspace_id == workspace_id)))


# ─── Duplication ────────────────────────────────────────────────────────────


@router.post("/groups/{group_id}/duplicate", response_model=GroupOut, status_code=201)
def duplicate_group_route(
    group_id: int, body: DuplicateGroupIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    """DUP-01 à DUP-06."""
    group, board = _group_checked(db, user, group_id, ROLE_MEMBER)
    new = duplicate_group(db, user, board, group, body.with_values)
    audit(db, user, "duplicate", "group", new.id, board.workspace_id,  # DUP-30
          source_group_id=group.id, title=new.title, with_values=body.with_values)
    db.commit()
    return new


@router.post("/boards/{board_id}/duplicate", response_model=BoardBrief, status_code=201)
def duplicate_board_route(
    board_id: int, body: DuplicateBoardIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    """DUP-10 à DUP-15 : le créateur de la copie en est chef de projet, phase « Idée »."""
    from app.api.routes.portfolios import request_link

    source = get_board_checked(db, user, board_id, ROLE_MEMBER)
    check_workspace(db, user, body.workspace_id, ROLE_MEMBER)
    target = _new_board(db, body.workspace_id, body.name)
    target.manager_id = user.id
    duplicate_board(db, user, source, target, body.with_values, _member_ids(db, body.workspace_id))
    audit(db, user, "duplicate", "board", target.id, target.workspace_id,  # DUP-30
          source_board_id=source.id, name=target.name, with_values=body.with_values)
    if body.portfolio_id is not None:
        request_link(db, user, target, body.portfolio_id)
    db.commit()
    return target


# ─── Enregistrer comme modèle ──────────────────────────────────────────────


def _propose(db: Session, user: User, personal: Template, portfolio_id: int) -> Template:
    """MOD-20, MOD-21 : copie rattachée au portefeuille, approuvée d'office pour un gestionnaire."""
    role = portfolio_role(db, user, portfolio_id)
    if role not in (PF_CONTRIBUTOR, PF_MANAGER):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Il faut être contributeur ou gestionnaire de ce portefeuille")
    copy = Template(
        kind=personal.kind, name=personal.name, description=personal.description, author_id=user.id,
        portfolio_id=portfolio_id, status=LINK_APPROVED if role == PF_MANAGER else LINK_PENDING,
        content=personal.content,
    )
    db.add(copy)
    db.flush()
    db.refresh(copy, ["portfolio", "author"])
    audit(db, user, "propose", "template", copy.id, portfolio_id=portfolio_id,
          source_template_id=personal.id, status=copy.status, name=copy.name)
    return copy


def _save(db: Session, user: User, kind: str, board: Board, groups: list[Group], body: TemplateSave) -> TemplateOut:
    template = Template(
        kind=kind, name=body.name.strip(), description=body.description.strip(), author_id=user.id,
        content=snapshot(board, groups, with_project=kind == TEMPLATE_PROJECT),
    )
    db.add(template)
    db.flush()
    db.refresh(template, ["author", "portfolio"])
    audit(db, user, "create", "template", template.id, board.workspace_id,  # MOD-50
          kind=kind, name=template.name, source_board_id=board.id)
    if body.portfolio_id is not None:
        _propose(db, user, template, body.portfolio_id)
    db.commit()
    return _out(template)


@router.post("/groups/{group_id}/template", response_model=TemplateOut, status_code=201)
def save_group_template(
    group_id: int, body: TemplateSave, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    """MOD-01 à MOD-06."""
    group, board = _group_checked(db, user, group_id, ROLE_MEMBER)
    return _save(db, user, TEMPLATE_GROUP, board, [group], body)


@router.post("/boards/{board_id}/template", response_model=TemplateOut, status_code=201)
def save_board_template(
    board_id: int, body: TemplateSave, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    """MOD-01 à MOD-05, MOD-07."""
    board = get_board_checked(db, user, board_id, ROLE_MEMBER)
    return _save(db, user, TEMPLATE_PROJECT, board, list(board.groups), body)


# ─── Consultation et gestion ───────────────────────────────────────────────


def _portfolio_ids(db: Session, user: User) -> dict[int, str]:
    return dict(db.execute(
        select(PortfolioMember.portfolio_id, PortfolioMember.role).where(PortfolioMember.user_id == user.id)
    ).all())


def usable_template(db: Session, user: User, template_id: int, kind: str) -> Template:
    """MOD-03, MOD-22 : son propre modèle personnel, ou un modèle approuvé d'un de ses portefeuilles."""
    t = db.get(Template, template_id)
    ok = t is not None and t.kind == kind and (
        (t.portfolio_id is None and t.author_id == user.id)
        or (t.status == LINK_APPROVED and t.portfolio_id in _portfolio_ids(db, user))
    )
    if not ok:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Modèle introuvable")
    return t  # type: ignore[return-value]


@router.get("/templates", response_model=TemplateCatalog)
def template_catalog(
    kind: str = TEMPLATE_PROJECT, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    """MOD-30 : modèles utilisables, personnels puis par portefeuille."""
    mine = db.scalars(
        select(Template).where(Template.kind == kind, Template.portfolio_id.is_(None), Template.author_id == user.id)
        .order_by(Template.name)
    ).all()
    pf_ids = _portfolio_ids(db, user)
    shared = db.scalars(
        select(Template).where(
            Template.kind == kind, Template.status == LINK_APPROVED, Template.portfolio_id.in_(pf_ids)
        ).order_by(Template.name)
    ).all() if pf_ids else []
    groups: dict[int, PortfolioTemplates] = {}
    for t in shared:
        pf = t.portfolio
        if pf is None:  # exclu par la requête (portfolio_id dans pf_ids)
            continue
        groups.setdefault(pf.id, PortfolioTemplates(id=pf.id, name=pf.name, templates=[])).templates.append(_out(t))
    return TemplateCatalog(mine=[_out(t) for t in mine], portfolios=sorted(groups.values(), key=lambda p: p.name))


@router.get("/templates/mine", response_model=MyTemplates)
def my_templates(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """MOD-41, MOD-25."""
    own = db.scalars(
        select(Template).where(Template.author_id == user.id).order_by(Template.created_at.desc(), Template.id.desc())
    ).all()
    return MyTemplates(
        templates=[_out(t) for t in own if t.portfolio_id is None],
        proposals=[_out(t) for t in own if t.portfolio_id is not None],
    )


def _manageable(db: Session, user: User, template_id: int) -> Template:
    """MOD-23 : modèle personnel → son auteur ; modèle de portefeuille → un gestionnaire."""
    t = db.get(Template, template_id)
    if t is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Modèle introuvable")
    if t.portfolio_id is None:
        if t.author_id != user.id:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Modèle introuvable")
    else:
        role = portfolio_role(db, user, t.portfolio_id)
        if role is None and t.author_id != user.id:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Modèle introuvable")
        if role != PF_MANAGER:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Seul un gestionnaire du portefeuille peut modifier ce modèle")
    return t


@router.patch("/templates/{template_id}", response_model=TemplateOut)
def update_template(
    template_id: int, body: TemplateUpdate, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    t = _manageable(db, user, template_id)
    changes = body.model_dump(exclude_unset=True, exclude_none=True)
    for key, value in changes.items():
        setattr(t, key, value.strip())
    audit(db, user, "update", "template", t.id, portfolio_id=t.portfolio_id, **changes)
    db.commit()
    return _out(t)


@router.delete("/templates/{template_id}", status_code=204)
def delete_template(template_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    t = _manageable(db, user, template_id)
    audit(db, user, "delete", "template", t.id, portfolio_id=t.portfolio_id, name=t.name)
    db.delete(t)
    db.commit()


@router.post("/templates/{template_id}/propose", response_model=TemplateOut, status_code=201)
def propose_template(
    template_id: int, body: TemplatePropose, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    """MOD-24, MOD-25 : proposer plus tard (ou à nouveau après un refus) un modèle personnel."""
    t = db.get(Template, template_id)
    if t is None or t.portfolio_id is not None or t.author_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Modèle introuvable")
    pending = db.scalar(select(Template.id).where(
        Template.author_id == user.id, Template.portfolio_id == body.portfolio_id,
        Template.status == LINK_PENDING, Template.name == t.name,
    ))
    if pending:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Une proposition de ce modèle est déjà en attente")
    copy = _propose(db, user, t, body.portfolio_id)
    db.commit()
    return _out(copy)


@router.get("/portfolios/{portfolio_id}/templates", response_model=list[TemplateOut])
def portfolio_templates(portfolio_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """MOD-42 : modèles approuvés pour tous ; propositions en attente en plus pour les gestionnaires."""
    role = check_portfolio(db, user, portfolio_id, PF_VIEWER)
    shown = [LINK_APPROVED, LINK_PENDING] if role == PF_MANAGER else [LINK_APPROVED]
    rows = db.scalars(
        select(Template).where(Template.portfolio_id == portfolio_id, Template.status.in_(shown))
        .order_by(Template.status.desc(), Template.name)
    ).all()
    return [_out(t) for t in rows]


@router.post("/templates/{template_id}/decision", response_model=TemplateOut)
def decide_template(
    template_id: int, body: LinkDecision, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    """MOD-21 : approbation ou refus (motif facultatif) par un gestionnaire."""
    t = db.get(Template, template_id)
    if t is None or t.portfolio_id is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Modèle introuvable")
    check_portfolio(db, user, t.portfolio_id, PF_MANAGER)
    if t.status != LINK_PENDING:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Cette proposition a déjà été traitée")
    t.status = LINK_APPROVED if body.approve else LINK_REJECTED
    t.note = "" if body.approve else body.note.strip()
    audit(db, user, "decision", "template", t.id, portfolio_id=t.portfolio_id, status=t.status, note=t.note)
    db.commit()
    return _out(t)


# ─── Utilisation ────────────────────────────────────────────────────────────


def create_board_from_template(
    db: Session, user: User, workspace_id: int, name: str, use: TemplateUse
) -> Board:
    """MOD-30, MOD-31, MOD-33."""
    t = usable_template(db, user, use.template_id, TEMPLATE_PROJECT)
    board = _new_board(db, workspace_id, name)
    board.manager_id = user.id
    apply_template(db, user, board, t.content, new_board=True, keep_dates=use.keep_dates,
                   start=use.start_date or date.today())
    audit(db, user, "create", "board", board.id, workspace_id, name=board.name,
          template_id=t.id, keep_dates=use.keep_dates)
    return board


@router.post("/boards/{board_id}/groups/from-template", response_model=list[GroupOut], status_code=201)
def group_from_template(
    board_id: int, body: TemplateUse, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    """MOD-32 : « + Groupe » → « Depuis un modèle… »."""
    board = get_board_checked(db, user, board_id, ROLE_MEMBER)
    t = usable_template(db, user, body.template_id, TEMPLATE_GROUP)
    groups = apply_template(db, user, board, t.content, new_board=False, keep_dates=body.keep_dates,
                            start=body.start_date or date.today())
    for g in groups:
        audit(db, user, "create", "group", g.id, board.workspace_id, title=g.title, template_id=t.id)
    db.commit()
    return groups
