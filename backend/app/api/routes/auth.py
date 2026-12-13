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

# AUTH-23 : 10 échecs par 5 minutes et par couple « e-mail + adresse IP ».
# Un attaquant ne bloque que ses propres tentatives ; les collègues derrière le même
# proxy restent indépendants. AUTH-25 : l'adresse vient de X-Forwarded-For seulement
# si le proxy est déclaré dans FORWARDED_ALLOW_IPS (réglage d'uvicorn).
_WINDOW_S, _MAX_ATTEMPTS = 300, 10
_failures: dict[str, deque] = defaultdict(deque)


def _recent_failures(key: str) -> deque:
    now = time.monotonic()
    q = _failures[key]
    while q and now - q[0] > _WINDOW_S:
        q.popleft()
    if not q:
        _failures.pop(key, None)
        return deque()
    return q


def _check_rate_limit(key: str) -> None:
    if len(_recent_failures(key)) >= _MAX_ATTEMPTS:
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS, "Trop de tentatives, réessayez dans quelques minutes"
        )


def _record_failure(key: str) -> bool:
    """Enregistre un échec ; renvoie True si cet échec déclenche le blocage (AUD-04)."""
    _failures[key].append(time.monotonic())
    return len(_failures[key]) == _MAX_ATTEMPTS


@router.get("/config")
def auth_config():
    """Indique à l'interface quel mode de connexion afficher."""
    return {"mode": get_settings().AUTH_MODE}


@router.post("/login", response_model=UserOut)
def login(body: LoginIn, request: Request, response: Response, db: Session = Depends(get_db)):
    settings = get_settings()
    if settings.AUTH_MODE != "local":
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Connexion par mot de passe désactivée")
    email = body.email.lower()
    ip = request.client.host if request.client else "?"
    key = f"{email}|{ip}"
    _check_rate_limit(key)
    user = db.scalar(select(User).where(func.lower(User.email) == email))
    if user is None or not user.is_active or not verify_password(body.password, user.password_hash):
        # AUD-04 : échec (et blocage) enregistrés, sans le mot de passe saisi (AUD-03)
        blocked = _record_failure(key)
        account = user.id if user else None
        audit(db, None, "login_failed", "user", account, email=email, ip=ip)
        if blocked:
            audit(db, None, "login_blocked", "user", account, email=email, ip=ip)
        db.commit()
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "E-mail ou mot de passe incorrect")
    response.set_cookie(
        settings.COOKIE_NAME,
        create_session_token(user.id),
        max_age=settings.SESSION_HOURS * 3600,
        httponly=True,
        secure=bool(settings.COOKIE_SECURE),
        samesite="lax",
    )
    audit(db, user, "login", "user", user.id, ip=ip)  # AUD-05
    db.commit()
    return user


@router.post("/logout")
def logout(response: Response):
    response.delete_cookie(get_settings().COOKIE_NAME)
    return {"ok": True}


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user
