"""Spec 005 : journal de la plateforme (AUD-04 à AUD-08)."""

from fastapi.testclient import TestClient

from app.main import app
from tests.conftest import PASSWORD
from tests.test_boards import setup_board


def _journal(client, **params):
    r = client.get("/api/admin/audit", params=params)
    assert r.status_code == 200, r.text
    return r.json()


def test_echecs_et_blocage_de_connexion_enregistres(make_user, login):
    """Spec : AUD-04, AUD-03"""
    make_user("admin@ex.fr", superadmin=True)
    victim = make_user("victime@ex.fr")
    attacker = TestClient(app, client=("10.0.0.66", 50000))
    for _ in range(11):  # 10 échecs, puis une tentative bloquée (429)
        attacker.post("/api/auth/login", json={"email": "Victime@ex.fr", "password": "secret-tape-123"})
    attacker.post("/api/auth/login", json={"email": "inconnu@ex.fr", "password": "secret-tape-123"})

    entries = _journal(login("admin@ex.fr"), category="connexions")
    failed = [e for e in entries if e["action"] == "login_failed"]
    blocked = [e for e in entries if e["action"] == "login_blocked"]
    assert len(failed) == 11  # 10 sur la victime + 1 sur un compte inconnu ; la tentative bloquée n'est pas enregistrée
    assert len(blocked) == 1
    assert blocked[0]["entity_id"] == victim.id
    assert blocked[0]["details"] == {"email": "victime@ex.fr", "ip": "10.0.0.66"}
    unknown = [e for e in failed if e["details"]["email"] == "inconnu@ex.fr"]
    assert len(unknown) == 1 and unknown[0]["entity_id"] is None and unknown[0]["user"] is None
    # AUD-03 : le mot de passe saisi n'apparaît nulle part
    assert "secret-tape-123" not in str(entries)


def test_connexion_reussie_avec_adresse_ip(make_user):
    """Spec : AUD-05"""
    admin = make_user("admin@ex.fr", superadmin=True)
    client = TestClient(app, client=("192.168.1.20", 50000))
    assert client.post("/api/auth/login", json={"email": "admin@ex.fr", "password": PASSWORD}).status_code == 200
    entry = _journal(client, category="connexions")[0]
    assert (entry["action"], entry["user"]["id"], entry["details"]) == ("login", admin.id, {"ip": "192.168.1.20"})


def test_journal_plateforme_categories_et_ordre(make_user, login):
    """Spec : AUD-06"""
    c, ws, board, users = setup_board(make_user, login)  # crée un portefeuille, un espace, un projet
    admin = login("admin@ex.fr")
    admin.post("/api/admin/users", json={"email": "new@ex.fr", "name": "Nouveau", "password": PASSWORD})
    c.delete(f"/api/workspaces/{ws['id']}")

    everything = _journal(admin)
    ids = [e["id"] for e in everything]
    assert ids == sorted(ids, reverse=True)  # du plus récent au plus ancien
    kinds = {(e["entity"], e["action"]) for e in everything}
    assert {("user", "login"), ("user", "create"), ("portfolio", "create"), ("workspace", "delete")} <= kinds

    assert {e["action"] for e in _journal(admin, category="connexions")} == {"login"}
    assert {(e["entity"], e["action"]) for e in _journal(admin, category="comptes")} == {("user", "create")}
    assert {e["entity"] for e in _journal(admin, category="portefeuilles")} == {"portfolio"}
    deleted = _journal(admin, category="espaces")
    assert len(deleted) == 1
    assert deleted[0]["details"] == {"name": "Projets", "boards": 1}


def test_journal_plateforme_pagination(make_user, login):
    """Spec : AUD-06"""
    make_user("admin@ex.fr", superadmin=True)
    for _ in range(5):
        login("admin@ex.fr")
    admin = login("admin@ex.fr")
    first = _journal(admin, limit=4)
    assert len(first) == 4
    rest = _journal(admin, limit=4, before_id=first[-1]["id"])
    assert len(rest) == 2 and rest[0]["id"] < first[-1]["id"]  # 6 connexions en tout
    assert admin.get("/api/admin/audit", params={"limit": 501}).status_code == 422
    assert admin.get("/api/admin/audit", params={"category": "projets"}).status_code == 422


def test_journal_plateforme_sans_contenu_des_espaces(make_user, login):
    """Spec : AUD-07, ESP-07"""
    c, ws, board, users = setup_board(make_user, login)
    group_id = board["groups"][0]["id"]
    c.post(f"/api/boards/{board['id']}/items", json={"name": "Plan secret", "group_id": group_id})
    c.post(f"/api/boards/{board['id']}/columns", json={"title": "Colonne secrète", "type": "text"})
    c.put(f"/api/workspaces/{ws['id']}/members", json={"user_id": users["outsider"].id, "role": "viewer"})
    admin = login("admin@ex.fr")

    def no_workspace_content():
        entries = _journal(admin)
        assert {e["entity"] for e in entries} <= {"user", "portfolio", "workspace"}
        assert all(e["action"] == "delete" for e in entries if e["entity"] == "workspace")
        text = str(entries)
        assert "Plan secret" not in text and "Colonne secrète" not in text and "ERP" not in text

    no_workspace_content()
    c.delete(f"/api/workspaces/{ws['id']}")  # les entrées de l'espace perdent leur espace
    no_workspace_content()


def test_journal_plateforme_reserve_aux_administrateurs(make_user, login):
    """Spec : AUD-08"""
    make_user("user@ex.fr")
    assert login("user@ex.fr").get("/api/admin/audit").status_code == 403
    assert TestClient(app).get("/api/admin/audit").status_code == 401
