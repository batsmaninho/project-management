from fastapi.testclient import TestClient

from app.main import app
from tests.conftest import PASSWORD


def test_login_me_logout(make_user, login):
    """Spec : AUTH-01, AUTH-20"""
    make_user("alice@ex.fr")
    client = login("alice@ex.fr")
    assert client.get("/api/auth/me").json()["email"] == "alice@ex.fr"
    client.post("/api/auth/logout")
    assert client.get("/api/auth/me").status_code == 401


def test_wrong_password_and_inactive(make_user, db):
    """Spec : AUTH-16, AUTH-24"""
    user = make_user("bob@ex.fr")
    client = TestClient(app)
    r = client.post("/api/auth/login", json={"email": "bob@ex.fr", "password": "faux-mot-de-passe"})
    assert r.status_code == 401
    user.is_active = False
    db.commit()
    r = client.post("/api/auth/login", json={"email": "bob@ex.fr", "password": PASSWORD})
    assert r.status_code == 401


def test_rate_limit():
    """Spec : AUTH-23"""
    client = TestClient(app)
    codes = [
        client.post("/api/auth/login", json={"email": "x@ex.fr", "password": "nope"}).status_code
        for _ in range(11)
    ]
    assert codes[:10] == [401] * 10 and codes[10] == 429


def test_no_self_signup_and_admin_only_user_creation(make_user, login):
    """Spec : AUTH-10, AUTH-13"""
    make_user("admin@ex.fr", superadmin=True)
    make_user("user@ex.fr")
    body = {"email": "new@ex.fr", "name": "Nouveau", "password": PASSWORD}
    assert TestClient(app).post("/api/admin/users", json=body).status_code == 401
    assert login("user@ex.fr").post("/api/admin/users", json=body).status_code == 403
    admin = login("admin@ex.fr")
    assert admin.post("/api/admin/users", json=body).status_code == 201
    assert admin.post("/api/admin/users", json=body).status_code == 409
    login_new = TestClient(app).post(
        "/api/auth/login", json={"email": "new@ex.fr", "password": PASSWORD}
    )
    assert login_new.status_code == 200


def test_admin_cannot_remove_own_rights(make_user, login):
    """Spec : AUTH-15"""
    admin_user = make_user("admin@ex.fr", superadmin=True)
    admin = login("admin@ex.fr")
    r = admin.patch(f"/api/admin/users/{admin_user.id}", json={"is_superadmin": False})
    assert r.status_code == 400


def test_rate_limit_counts_failures_per_account(make_user):
    """Spec : AUTH-23 (même adresse IP, autre compte : pas bloqué)"""
    make_user("ok@ex.fr", "Ok")
    client = TestClient(app)
    for _ in range(12):  # les connexions réussies ne sont pas limitées
        assert client.post("/api/auth/login", json={"email": "ok@ex.fr", "password": PASSWORD}).status_code == 200
    for _ in range(10):
        client.post("/api/auth/login", json={"email": "x@ex.fr", "password": "nope"})
    # un autre compte, même adresse IP, n'est pas bloqué
    assert client.post("/api/auth/login", json={"email": "ok@ex.fr", "password": PASSWORD}).status_code == 200


def test_rate_limit_per_email_and_ip(make_user):
    """Spec : AUTH-23 : un attaquant ne bloque pas le titulaire du compte connecté depuis ailleurs"""
    make_user("victime@ex.fr", "Victime")
    attacker = TestClient(app, client=("10.0.0.66", 50000))
    owner = TestClient(app, client=("10.0.0.7", 50000))
    for _ in range(10):
        assert attacker.post("/api/auth/login", json={"email": "victime@ex.fr", "password": "mauvais-mdp"}).status_code == 401
    # L'attaquant est bloqué, même avec le bon mot de passe…
    assert attacker.post("/api/auth/login", json={"email": "victime@ex.fr", "password": PASSWORD}).status_code == 429
    # … mais le titulaire, depuis son poste, se connecte normalement
    assert owner.post("/api/auth/login", json={"email": "victime@ex.fr", "password": PASSWORD}).status_code == 200
    # La majuscule ne contourne pas la limite
    assert attacker.post("/api/auth/login", json={"email": "VICTIME@ex.fr", "password": "x"}).status_code == 429


def test_rate_limit_ip_from_declared_proxy_only(make_user, monkeypatch):
    """Spec : AUTH-25 : X-Forwarded-For n'est cru que s'il vient d'un proxy déclaré"""
    import uvicorn.middleware.proxy_headers as ph

    make_user("user@ex.fr", "User")
    proxied = ph.ProxyHeadersMiddleware(app, trusted_hosts="10.9.9.9")
    proxy = TestClient(proxied, client=("10.9.9.9", 443))
    for _ in range(10):
        proxy.post("/api/auth/login", json={"email": "user@ex.fr", "password": "x"},
                   headers={"X-Forwarded-For": "192.168.1.50"})
    blocked = proxy.post("/api/auth/login", json={"email": "user@ex.fr", "password": PASSWORD},
                         headers={"X-Forwarded-For": "192.168.1.50"})
    other = proxy.post("/api/auth/login", json={"email": "user@ex.fr", "password": PASSWORD},
                       headers={"X-Forwarded-For": "192.168.1.51"})
    assert (blocked.status_code, other.status_code) == (429, 200)
    # Un client non déclaré ne peut pas changer d'adresse en forgeant l'en-tête
    direct = TestClient(proxied, client=("10.0.0.66", 50000))
    for i in range(10):
        direct.post("/api/auth/login", json={"email": "user@ex.fr", "password": "x"},
                    headers={"X-Forwarded-For": f"172.16.0.{i}"})
    assert direct.post("/api/auth/login", json={"email": "user@ex.fr", "password": PASSWORD},
                       headers={"X-Forwarded-For": "172.16.0.99"}).status_code == 429


def test_auth_config_mode():
    """Spec : AUTH-03"""
    r = TestClient(app).get("/api/auth/config")
    assert r.status_code == 200 and r.json() == {"mode": "local"}


def test_initial_admin_created_once(db, monkeypatch):
    """Spec : AUTH-11"""
    from sqlalchemy import func, select

    from app.bootstrap import ensure_initial_admin
    from app.core.models import User
    from app.core.settings import get_settings

    monkeypatch.setenv("INITIAL_ADMIN_EMAIL", "Chef@Ex.fr")
    monkeypatch.setenv("INITIAL_ADMIN_PASSWORD", PASSWORD)
    get_settings.cache_clear()
    try:
        ensure_initial_admin(db)
        ensure_initial_admin(db)  # au redémarrage : pas de doublon
    finally:
        monkeypatch.undo()
        get_settings.cache_clear()
    admins = db.scalars(select(User).where(func.lower(User.email) == "chef@ex.fr")).all()
    assert len(admins) == 1 and admins[0].is_superadmin
    r = TestClient(app).post("/api/auth/login", json={"email": "chef@ex.fr", "password": PASSWORD})
    assert r.status_code == 200


def test_admin_manages_accounts(make_user, login):
    """Spec : AUTH-14"""
    make_user("admin@ex.fr", superadmin=True)
    target = make_user("agent@ex.fr", "Agent")
    admin = login("admin@ex.fr")
    url = f"/api/admin/users/{target.id}"
    assert admin.patch(url, json={"name": "Agent Dupont"}).json()["name"] == "Agent Dupont"
    # désactiver : la connexion est refusée ; réactiver : elle revient
    assert admin.patch(url, json={"is_active": False}).json()["is_active"] is False
    creds = {"email": "agent@ex.fr", "password": PASSWORD}
    assert TestClient(app).post("/api/auth/login", json=creds).status_code == 401
    assert admin.patch(url, json={"is_active": True}).json()["is_active"] is True
    assert TestClient(app).post("/api/auth/login", json=creds).status_code == 200
    # nouveau mot de passe : l'ancien ne fonctionne plus
    assert admin.patch(url, json={"password": "nouveau-mot-de-passe"}).status_code == 200
    assert TestClient(app).post("/api/auth/login", json=creds).status_code == 401
    new_creds = {"email": "agent@ex.fr", "password": "nouveau-mot-de-passe"}
    assert TestClient(app).post("/api/auth/login", json=new_creds).status_code == 200
    # droits d'administration
    assert admin.patch(url, json={"is_superadmin": True}).json()["is_superadmin"] is True
    assert login_as(new_creds).get("/api/admin/users").status_code == 200
    assert admin.patch(url, json={"is_superadmin": False}).json()["is_superadmin"] is False
    assert login_as(new_creds).get("/api/admin/users").status_code == 403


def login_as(creds: dict) -> TestClient:
    client = TestClient(app)
    assert client.post("/api/auth/login", json=creds).status_code == 200
    return client


def test_session_duration(make_user):
    """Spec : AUTH-21"""
    from app.core.settings import Settings, get_settings

    assert Settings.model_fields["SESSION_HOURS"].default == 10
    make_user("alice@ex.fr")
    r = TestClient(app).post("/api/auth/login", json={"email": "alice@ex.fr", "password": PASSWORD})
    assert f"Max-Age={get_settings().SESSION_HOURS * 3600}" in r.headers["set-cookie"]


def test_production_requires_secret_key():
    """Spec : AUTH-22"""
    import pytest
    from pydantic import ValidationError

    from app.core.settings import Settings

    for unsafe in ("", "change-me", "dev-secret"):
        with pytest.raises(ValidationError, match="SECRET_KEY"):
            Settings(_env_file=None, APP_ENV="production", SECRET_KEY=unsafe)
    ok = Settings(_env_file=None, APP_ENV="production", SECRET_KEY="une-vraie-cle-de-production-longue")
    assert ok.COOKIE_SECURE is True
