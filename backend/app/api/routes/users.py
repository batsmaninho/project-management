"""Comptes utilisateurs : annuaire (tous) et administration (administrateurs)."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.api.deps import audit, get_current_user, require_superadmin
from app.api.schemas import UserBrief, UserCreate, UserOut, UserUpdate
from app.core.database import get_db
from app.core.models import User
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
