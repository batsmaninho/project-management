"""Connexion. En phase exploratoire : e-mail + mot de passe (AUTH_MODE=local).
Pas d'inscription libre : les comptes sont créés par un administrateur."""

import time
from collections import defaultdict, deque

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import audit, get_current_user
from app.api.schemas import LoginIn, UserOut
from app.core.database import get_db
from app.core.models import User
from app.core.security import create_session_token, verify_password
from app.core.settings import get_settings

router = APIRouter(prefix="/auth", tags=["auth"])

# Limite simple des tentatives de connexion : 10 par 5 minutes et par adresse IP.
_WINDOW_S, _MAX_ATTEMPTS = 300, 10
_attempts: dict[str, deque] = defaultdict(deque)


def _check_rate_limit(request: Request) -> None:
    key = request.client.host if request.client else "?"
    now = time.monotonic()
    q = _attempts[key]
    while q and now - q[0] > _WINDOW_S:
        q.popleft()
    if len(q) >= _MAX_ATTEMPTS:
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS, "Trop de tentatives, réessayez dans quelques minutes"
        )
    q.append(now)


@router.get("/config")
def auth_config():
    """Indique à l'interface quel mode de connexion afficher."""
    return {"mode": get_settings().AUTH_MODE}


@router.post("/login", response_model=UserOut)
def login(body: LoginIn, request: Request, response: Response, db: Session = Depends(get_db)):
    settings = get_settings()
    if settings.AUTH_MODE != "local":
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Connexion par mot de passe désactivée")
    _check_rate_limit(request)
    user = db.scalar(select(User).where(func.lower(User.email) == body.email.lower()))
    if user is None or not user.is_active or not verify_password(body.password, user.password_hash):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "E-mail ou mot de passe incorrect")
    response.set_cookie(
        settings.COOKIE_NAME,
        create_session_token(user.id),
        max_age=settings.SESSION_HOURS * 3600,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite="lax",
    )
    audit(db, user, "login", "user", user.id)
    db.commit()
    return user


@router.post("/logout")
def logout(response: Response):
    response.delete_cookie(get_settings().COOKIE_NAME)
    return {"ok": True}


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user
