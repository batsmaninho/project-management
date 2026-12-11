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
    """Spec : AUTH-23"""
    make_user("ok@ex.fr", "Ok")
    client = TestClient(app)
    for _ in range(12):  # les connexions réussies ne sont pas limitées
        assert client.post("/api/auth/login", json={"email": "ok@ex.fr", "password": PASSWORD}).status_code == 200
    for _ in range(10):
        client.post("/api/auth/login", json={"email": "x@ex.fr", "password": "nope"})
    # un autre compte, même adresse IP, n'est pas bloqué
    assert client.post("/api/auth/login", json={"email": "ok@ex.fr", "password": PASSWORD}).status_code == 200
