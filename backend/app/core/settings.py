"""Configuration de l'application, lue depuis les variables d'environnement (ou .env)."""

from functools import lru_cache
from typing import Literal

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_UNSAFE_SECRETS = {"", "change-me", "dev-secret"}


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    APP_ENV: Literal["dev", "test", "production"] = "dev"
    DATABASE_URL: str = "postgresql+psycopg://app:app@localhost:5432/app"

    # Session
    SECRET_KEY: str = "dev-secret"
    SESSION_HOURS: int = 10
    COOKIE_NAME: str = "project_session"
    COOKIE_SECURE: bool | None = None  # par défaut : True hors développement

    # Authentification : "local" (e-mail + mot de passe, en attendant le SSO)
    # ou "entra" (Microsoft Entra ID, à venir)
    AUTH_MODE: Literal["local", "entra"] = "local"

    # Premier administrateur, créé au démarrage s'il n'existe pas encore
    INITIAL_ADMIN_EMAIL: str | None = None
    INITIAL_ADMIN_PASSWORD: str | None = None
    INITIAL_ADMIN_NAME: str = "Administrateur"

    # Remplit la base avec des données de démonstration au démarrage (base vide)
    SEED_DEMO: bool = False

    # Protection du site par identifiant et mot de passe HTTP « Basic »
    # (FLY-32), active seulement si les deux sont définis
    SITE_USER: str | None = None
    SITE_PASSWORD: str | None = None

    @field_validator("DATABASE_URL")
    @classmethod
    def _sqlalchemy_url(cls, v: str) -> str:
        # FLY-12 : Fly.io fournit « postgres://… », SQLAlchemy attend un pilote explicite
        for prefix in ("postgres://", "postgresql://"):
            if v.startswith(prefix):
                return "postgresql+psycopg://" + v[len(prefix):]
        return v

    @model_validator(mode="after")
    def _check_production(self):
        if self.APP_ENV == "production" and self.SECRET_KEY in _UNSAFE_SECRETS:
            raise ValueError(
                "SECRET_KEY doit être définie en production (ex. : openssl rand -hex 32)"
            )
        if self.APP_ENV == "production" and bool(self.SITE_USER) != bool(self.SITE_PASSWORD):
            raise ValueError(
                "SITE_USER et SITE_PASSWORD doivent être définis ensemble (protection du site)"
            )
        if self.COOKIE_SECURE is None:
            self.COOKIE_SECURE = self.APP_ENV == "production"
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
