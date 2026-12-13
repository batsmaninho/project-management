"""Comptes utilisateurs : annuaire (tous) et administration (administrateurs)."""

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session

from app.api.deps import audit, get_current_user, require_superadmin
from app.api.schemas import AuditOut, UserBrief, UserCreate, UserOut, UserUpdate, brief
from app.core.database import get_db
from app.core.models import AuditLog, User
from app.core.security import hash_password

router = APIRouter(tags=["users"])


@router.get("/users/search", response_model=list[UserBrief])
def search_users(
    q: str = "", user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    """Annuaire : comme dans l'annuaire de l'entreprise, tout salarié est visible."""
    stmt = select(User).where(User.is_active.is_(True)).order_by(User.name).limit(20)
    if q.strip():
        pattern = f"%{q.strip().lower()}%"
        stmt = stmt.where(or_(func.lower(User.name).like(pattern), func.lower(User.email).like(pattern)))
    return db.scalars(stmt).all()


@router.get("/admin/users", response_model=list[UserOut])
def list_users(_: User = Depends(require_superadmin), db: Session = Depends(get_db)):
    return db.scalars(select(User).order_by(User.name)).all()


@router.post("/admin/users", response_model=UserOut, status_code=201)
def create_user(
    body: UserCreate, admin: User = Depends(require_superadmin), db: Session = Depends(get_db)
):
    if db.scalar(select(User).where(func.lower(User.email) == body.email.lower())):
        raise HTTPException(status.HTTP_409_CONFLICT, "Cet e-mail existe déjà")
    user = User(
        email=body.email.lower(),
        name=body.name,
        password_hash=hash_password(body.password),
        is_superadmin=body.is_superadmin,
    )
    db.add(user)
    db.flush()
    audit(db, admin, "create", "user", user.id, email=user.email)
    db.commit()
    return user


@router.patch("/admin/users/{user_id}", response_model=UserOut)
def update_user(
    user_id: int,
    body: UserUpdate,
    admin: User = Depends(require_superadmin),
    db: Session = Depends(get_db),
):
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Utilisateur introuvable")
    if user.id == admin.id and (body.is_active is False or body.is_superadmin is False):
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, "Vous ne pouvez pas retirer vos propres droits"
        )
    changes = body.model_dump(exclude_unset=True)
    if "password" in changes:
        user.password_hash = hash_password(changes.pop("password"))
        changes["password"] = "modifié"
    for key in ("name", "is_active", "is_superadmin"):
        if key in changes:
            setattr(user, key, changes[key])
    audit(db, admin, "update", "user", user.id, **changes)
    db.commit()
    return user


# ─── Journal de la plateforme (AUD-06, AUD-07) ──────────────────────────────

_LOGIN_ACTIONS = ("login", "login_failed", "login_blocked")
# AUD-07 : seules ces entrées, toutes hors espace, forment le journal de la plateforme.
# Les entrées d'un espace supprimé (workspace_id remis à NULL) n'y apparaissent donc pas.
_PLATFORM_CATEGORIES = {
    "connexions": and_(AuditLog.entity == "user", AuditLog.action.in_(_LOGIN_ACTIONS)),
    "comptes": and_(AuditLog.entity == "user", AuditLog.action.in_(("create", "update"))),
    "portefeuilles": AuditLog.entity == "portfolio",
    "espaces": and_(AuditLog.entity == "workspace", AuditLog.action == "delete"),
}
AuditCategory = Literal["connexions", "comptes", "portefeuilles", "espaces"]


@router.get("/admin/audit", response_model=list[AuditOut])
def platform_audit(
    category: AuditCategory | None = None,
    before_id: int | None = None,
    limit: int = Query(100, ge=1, le=500),
    _: User = Depends(require_superadmin),
    db: Session = Depends(get_db),
):
    """AUD-06 : journal de la plateforme, du plus récent au plus ancien (pagination par before_id)."""
    scope = _PLATFORM_CATEGORIES[category] if category else or_(*_PLATFORM_CATEGORIES.values())
    stmt = select(AuditLog).where(AuditLog.workspace_id.is_(None), scope)
    if before_id is not None:
        stmt = stmt.where(AuditLog.id < before_id)
    logs = db.scalars(stmt.order_by(AuditLog.id.desc()).limit(limit)).all()
    ids = {log.user_id for log in logs if log.user_id}
    users = {u.id: u for u in db.scalars(select(User).where(User.id.in_(ids)))} if ids else {}
    return [
        AuditOut(
            id=log.id, at=log.at, user=brief(users.get(log.user_id) if log.user_id else None), entity=log.entity,
            entity_id=log.entity_id, action=log.action, details=log.details,
        )
        for log in logs
    ]
