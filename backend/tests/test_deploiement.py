"""Spec 014 : mise en ligne de démonstration sur Fly.io."""

import base64

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.core.settings import Settings, get_settings
from app.main import create_app


def _basic(user: str, password: str) -> dict[str, str]:
    token = base64.b64encode(f"{user}:{password}".encode()).decode()
    return {"Authorization": f"Basic {token}"}


@pytest.fixture
def protected_client(monkeypatch):
    monkeypatch.setenv("SITE_USER", "demo")
    monkeypatch.setenv("SITE_PASSWORD", "mot-de-passe-site")
    get_settings.cache_clear()
    try:
        yield TestClient(create_app())
    finally:
        get_settings.cache_clear()


# FLY-12
@pytest.mark.parametrize(
    "url",
    ["postgres://u:p@h:5432/db", "postgresql://u:p@h:5432/db", "postgresql+psycopg://u:p@h:5432/db"],
)
def test_adresse_de_base_fly_convertie(url):
    assert Settings(DATABASE_URL=url).DATABASE_URL == "postgresql+psycopg://u:p@h:5432/db"


# FLY-32
def test_sans_mot_de_passe_de_site_acces_refuse(protected_client):
    for path in ("/", "/api/auth/me", "/projets/1"):
        r = protected_client.get(path)
        assert r.status_code == 401, path
        assert r.headers["WWW-Authenticate"].startswith("Basic ")


# FLY-32
def test_mauvais_mot_de_passe_de_site_refuse(protected_client):
    assert protected_client.get("/api/auth/me", headers=_basic("demo", "faux")).status_code == 401
    assert protected_client.get("/api/auth/me", headers=_basic("autre", "mot-de-passe-site")).status_code == 401
    assert protected_client.get("/api/auth/me", headers={"Authorization": "Basic !!!"}).status_code == 401
    assert protected_client.get("/api/auth/me", headers={"Authorization": "Bearer x"}).status_code == 401


# FLY-32
def test_bon_mot_de_passe_de_site_laisse_passer(protected_client, make_user):
    make_user("alice@exemple.fr")
    headers = _basic("demo", "mot-de-passe-site")
    # La requête atteint l'application : la connexion de l'application reste exigée (spec 001)
    assert protected_client.get("/api/auth/me", headers=headers).status_code == 401
    r = protected_client.post(
        "/api/auth/login",
        json={"email": "alice@exemple.fr", "password": "motdepasse-solide"},
        headers=headers,
    )
    assert r.status_code == 200, r.text
    assert protected_client.get("/api/auth/me", headers=headers).status_code == 200


# FLY-32
def test_verification_de_sante_sans_mot_de_passe(protected_client):
    r = protected_client.get("/api/health")
    assert r.status_code == 200
    assert r.json() == {"ok": True}


# FLY-32
def test_sans_protection_configuree_rien_ne_change(monkeypatch):
    monkeypatch.delenv("SITE_USER", raising=False)
    monkeypatch.delenv("SITE_PASSWORD", raising=False)
    get_settings.cache_clear()
    try:
        client = TestClient(create_app())
        assert client.get("/api/auth/me").status_code == 401
        assert "WWW-Authenticate" not in client.get("/api/auth/me").headers
    finally:
        get_settings.cache_clear()


# FLY-33
@pytest.mark.parametrize("given", [{"SITE_USER": "demo"}, {"SITE_PASSWORD": "secret"}])
def test_production_refuse_protection_incomplete(given):
    with pytest.raises(ValidationError, match="SITE_USER et SITE_PASSWORD"):
        Settings(APP_ENV="production", SECRET_KEY="une-vraie-cle-secrete-de-production", **given)


# FLY-33
def test_production_accepte_protection_complete():
    s = Settings(
        APP_ENV="production",
        SECRET_KEY="une-vraie-cle-secrete-de-production",
        SITE_USER="demo",
        SITE_PASSWORD="secret",
    )
    assert s.SITE_USER == "demo"
