"""Mots de passe (connexion locale) et jetons de session."""

from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

from app.core.settings import get_settings

_ALGORITHM = "HS256"

# AUTH-12 : bcrypt ne traite que les 72 premiers octets ; bcrypt 5 refuse au-delà
MAX_PASSWORD_BYTES = 72
PASSWORD_TOO_LONG = "Le mot de passe ne doit pas dépasser 72 octets (72 caractères sans accents)"


def password_too_long(password: str) -> bool:
    return len(password.encode()) > MAX_PASSWORD_BYTES


def hash_password(password: str) -> str:
    if password_too_long(password):
        raise ValueError(PASSWORD_TOO_LONG)
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, password_hash: str | None) -> bool:
    # Un mot de passe trop long ne peut correspondre à aucun compte (AUTH-24 : même refus)
    if not password_hash or password_too_long(password):
        return False
    return bcrypt.checkpw(password.encode(), password_hash.encode())


def create_session_token(user_id: int) -> str:
    settings = get_settings()
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "iat": now,
        "exp": now + timedelta(hours=settings.SESSION_HOURS),
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=_ALGORITHM)


def read_session_token(token: str) -> int | None:
    try:
        payload = jwt.decode(token, get_settings().SECRET_KEY, algorithms=[_ALGORITHM])
        return int(payload["sub"])
    except (jwt.InvalidTokenError, KeyError, ValueError):
        return None
