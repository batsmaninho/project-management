"""Spec 002 : renommer et supprimer un espace (ESP-08, ESP-09)."""

from tests.test_boards import setup_board


def test_owner_renames_workspace(make_user, login):
    """Spec : ESP-08"""
    c, ws, board, users = setup_board(make_user, login)
    r = c.patch(f"/api/workspaces/{ws['id']}", json={"name": "  DSI  "})
    assert r.status_code == 200, r.text
    assert r.json()["name"] == "DSI"
    assert [w["name"] for w in c.get("/api/workspaces").json()] == ["DSI"]
    audit = c.get(f"/api/workspaces/{ws['id']}/audit").json()
    assert any(a["action"] == "update" and a["entity"] == "workspace" for a in audit)


def test_rename_rejects_blank_name(make_user, login):
    """Spec : ESP-08"""
    c, ws, board, users = setup_board(make_user, login)
    for name in ("", "   "):
        assert c.patch(f"/api/workspaces/{ws['id']}", json={"name": name}).status_code == 422
    assert c.get("/api/workspaces").json()[0]["name"] == "Projets"


def test_only_owner_renames_or_deletes(make_user, login):
    """Spec : ESP-08, ESP-09, ESP-03"""
    c, ws, board, users = setup_board(make_user, login)
    for email in ("member@ex.fr", "viewer@ex.fr"):
        other = login(email)
        assert other.patch(f"/api/workspaces/{ws['id']}", json={"name": "X"}).status_code == 403
        assert other.delete(f"/api/workspaces/{ws['id']}").status_code == 403
    outsider = login("outsider@ex.fr")
    assert outsider.patch(f"/api/workspaces/{ws['id']}", json={"name": "X"}).status_code == 404
    assert outsider.delete(f"/api/workspaces/{ws['id']}").status_code == 404
    assert c.get("/api/workspaces").json()[0]["name"] == "Projets"


def test_owner_deletes_workspace_with_projects(make_user, login):
    """Spec : ESP-09"""
    c, ws, board, users = setup_board(make_user, login)
    pid = board["_portfolio_id"]
    group_id = board["groups"][0]["id"]
    c.post(f"/api/boards/{board['id']}/items", json={"name": "Tâche", "group_id": group_id})
    assert board["id"] in [p["id"] for p in c.get(f"/api/portfolios/{pid}").json()["projects"]]

    assert c.delete(f"/api/workspaces/{ws['id']}").status_code == 204

    assert c.get("/api/workspaces").json() == []
    assert login("member@ex.fr").get("/api/workspaces").json() == []
    assert c.get(f"/api/boards/{board['id']}").status_code == 404
    # Le projet disparaît du portefeuille, qui lui reste en place
    pf = c.get(f"/api/portfolios/{pid}")
    assert pf.status_code == 200
    assert pf.json()["projects"] == []


def test_any_user_creates_workspace_and_owns_it(make_user, login):
    """Spec : ESP-01"""
    user = make_user("simple@ex.fr", "Simple")
    c = login("simple@ex.fr")
    r = c.post("/api/workspaces", json={"name": "Mon espace"})
    assert r.status_code == 201, r.text
    ws = r.json()
    assert ws["role"] == "owner"
    members = c.get(f"/api/workspaces/{ws['id']}/members").json()
    assert [(m["user"]["id"], m["role"]) for m in members] == [(user.id, "owner")]


def test_directory_lists_active_accounts(make_user, login, db):
    """Spec : ESP-06"""
    make_user("anne@ex.fr", "Anne")
    gone = make_user("bruno@ex.fr", "Bruno")
    gone.is_active = False
    db.commit()
    c = login("anne@ex.fr")
    names = [u["name"] for u in c.get("/api/users/search").json()]
    assert "Anne" in names and "Bruno" not in names
    assert [u["email"] for u in c.get("/api/users/search", params={"q": "ann"}).json()] == ["anne@ex.fr"]
    from fastapi.testclient import TestClient

    from app.main import app

    assert TestClient(app).get("/api/users/search").status_code == 401
