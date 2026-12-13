from datetime import date, timedelta

from tests.test_boards import setup_board


def test_project_fields_and_indicators(make_user, login):
    """Spec : PORT-01, PORT-10, PORT-11, PORT-12"""
    c, ws, board, users = setup_board(make_user, login)
    status_col = next(col for col in board["columns"] if col["type"] == "status")
    date_col = c.post(f"/api/boards/{board['id']}/columns", json={"title": "Livraison", "type": "date"}).json()
    group_id = board["groups"][0]["id"]
    yesterday = (date.today() - timedelta(days=1)).isoformat()
    for name, st, due in [("a", "done", None), ("b", "doing", yesterday), ("c", None, None), ("d", "done", yesterday)]:
        values = {}
        if st:
            values[str(status_col["id"])] = st
        if due:
            values[str(date_col["id"])] = due
        c.post(f"/api/boards/{board['id']}/items", json={"group_id": group_id, "name": name, "values": values})
    r = c.patch(
        f"/api/boards/{board['id']}",
        json={"phase": "execution", "start_date": "2026-01-01", "end_date": yesterday, "budget": 100000},
    )
    assert r.status_code == 200, r.text
    pf = c.get(f"/api/portfolios/{board['_portfolio_id']}").json()
    p = pf["projects"][0]
    assert p["items_total"] == 4 and p["items_done"] == 2 and p["progress"] == 0.5
    assert p["items_overdue"] == 1  # « b » ; « d » est en retard mais terminé
    assert p["late"] is True


def test_fiche_validation(make_user, login):
    """Spec : PORT-02, PORT-03"""
    c, ws, board, users = setup_board(make_user, login)
    url = f"/api/boards/{board['id']}"
    assert board["manager_id"] == users["owner"].id  # PORT-02 : créateur = chef de projet
    assert c.patch(url, json={"manager_id": users["outsider"].id}).status_code == 422
    assert c.patch(url, json={"start_date": "2027-05-01", "end_date": "2027-01-01"}).status_code == 422
    assert c.patch(url, json={"health": "violet"}).status_code == 422
    assert login("viewer@ex.fr").patch(url, json={"health": "red"}).status_code == 403


def test_portfolio_admin_only_and_visibility(make_user, login):
    """Spec : PORT-30, PORT-37, PORT-44"""
    c, ws, board, users = setup_board(make_user, login)
    pid = board["_portfolio_id"]
    body = {"name": "Achats", "manager_id": users["member"].id}
    assert c.post("/api/portfolios", json=body).status_code == 403
    assert [p["name"] for p in c.get("/api/portfolios").json()] == ["DSI"]
    assert login("outsider@ex.fr").get(f"/api/portfolios/{pid}").status_code == 404
    assert login("outsider@ex.fr").get("/api/portfolios").json() == []


def test_creation_requires_contributor_and_approval_flow(make_user, login):
    """Spec : PORT-32, PORT-33, PORT-34, PORT-36, PORT-39, PORT-43, PORT-45"""
    c, ws, board, users = setup_board(make_user, login)
    pid = board["_portfolio_id"]
    member = login("member@ex.fr")
    new = {"name": "Portail", "portfolio_id": pid}
    # pas contributeur du portefeuille : création refusée
    assert member.post(f"/api/workspaces/{ws['id']}/boards", json=new).status_code == 403
    # PORT-32 : sans portefeuille, tout membre peut créer un projet local
    local = member.post(f"/api/workspaces/{ws['id']}/boards", json={"name": "POC"})
    assert local.status_code == 201
    assert member.get(f"/api/boards/{local.json()['id']}").json()["portfolio_id"] is None
    c.put(f"/api/portfolios/{pid}/members", json={"user_id": users["member"].id, "role": "contributor"})
    created = member.post(f"/api/workspaces/{ws['id']}/boards", json=new)
    assert created.status_code == 201
    bid = created.json()["id"]
    proj = member.get(f"/api/boards/{bid}").json()
    assert proj["portfolio_status"] == "pending" and proj["manager_id"] == users["member"].id
    # en attente : absent des projets, visible du gestionnaire seulement
    pf = c.get(f"/api/portfolios/{pid}").json()
    assert [p["id"] for p in pf["pending"]] == [bid]
    assert bid not in [p["id"] for p in pf["projects"]]
    assert member.get(f"/api/portfolios/{pid}").json()["pending"] == []
    # refus (motif facultatif), puis nouvelle demande
    url = f"/api/portfolios/{pid}/projects/{bid}/decision"
    assert member.post(url, json={"approve": False}).status_code == 403
    assert c.post(url, json={"approve": False}).json()["portfolio_status"] == "rejected"
    assert member.post(f"/api/boards/{bid}/portfolio", json={"portfolio_id": pid}).json()["portfolio_status"] == "pending"
    assert c.post(url, json={"approve": True}).json()["portfolio_status"] == "approved"
    # PORT-36 : un lecteur du portefeuille voit la fiche sans accès aux tâches
    c.put(f"/api/portfolios/{pid}/members", json={"user_id": users["outsider"].id, "role": "viewer"})
    outsider = login("outsider@ex.fr")
    projects = outsider.get(f"/api/portfolios/{pid}").json()["projects"]
    assert {p["id"] for p in projects} == {board["id"], bid}
    assert all(p["can_open"] is False for p in projects)
    assert outsider.get(f"/api/boards/{bid}").status_code == 404


def test_only_project_manager_requests_link(make_user, login):
    """Spec : PORT-34, PORT-35, PORT-46, PORT-48"""
    c, ws, board, users = setup_board(make_user, login)
    pid = board["_portfolio_id"]
    pf2 = login("admin@ex.fr").post(
        "/api/portfolios", json={"name": "Achats", "manager_id": users["member"].id}
    ).json()
    c.put(f"/api/portfolios/{pid}/members", json={"user_id": users["member"].id, "role": "contributor"})
    url = f"/api/boards/{board['id']}/portfolio"
    # le membre n'est pas chef de projet
    assert login("member@ex.fr").post(url, json={"portfolio_id": pf2["id"]}).status_code == 403
    # le chef de projet n'est pas contributeur du portefeuille Achats
    assert c.post(url, json={"portfolio_id": pf2["id"]}).status_code == 403
    login("member@ex.fr").put(
        f"/api/portfolios/{pf2['id']}/members", json={"user_id": users["owner"].id, "role": "contributor"}
    )
    r = c.post(url, json={"portfolio_id": pf2["id"]}).json()
    assert r["portfolio_id"] == pf2["id"] and r["portfolio_status"] == "pending"
    # PORT-35 / 46 : il a quitté l'ancien portefeuille
    assert c.get(f"/api/portfolios/{pid}").json()["projects"] == []
    # PORT-48 : retrait, le projet redevient hors portefeuille
    r = c.post(url, json={"portfolio_id": None}).json()
    assert r["portfolio_id"] is None and r["portfolio_status"] is None


def test_weather_override_and_criticality(make_user, login):
    """Spec : PORT-04, PORT-05, PORT-06, PORT-07, PORT-08, PORT-50"""
    c, ws, board, users = setup_board(make_user, login)
    pid = board["_portfolio_id"]
    member = login("member@ex.fr")
    member.patch(f"/api/boards/{board['id']}", json={"health_cost": "amber", "health": "green"})
    url = f"/api/boards/{board['id']}/assessment"
    assert member.patch(url, json={"override_cost": "red"}).status_code == 404  # pas membre du portefeuille
    c.put(f"/api/portfolios/{pid}/members", json={"user_id": users["member"].id, "role": "contributor"})
    assert member.patch(url, json={"override_cost": "red"}).status_code == 403  # pas gestionnaire
    r = c.patch(url, json={"override_cost": "red", "override_comment": "Dérive", "criticality": 4})
    assert r.status_code == 200
    w = member.get(f"/api/boards/{board['id']}").json()
    assert w["weather"]["cost"] == {"project": "amber", "override": "red", "shown": "red"}
    assert w["weather"]["global"]["shown"] == "green" and w["criticality"] == 4
    # PORT-07 : la surcharge reste si le chef de projet change sa météo
    member.patch(f"/api/boards/{board['id']}", json={"health_cost": "green"})
    assert member.get(f"/api/boards/{board['id']}").json()["weather"]["cost"]["shown"] == "red"
    # retrait de la surcharge
    c.patch(url, json={"override_cost": None})
    assert member.get(f"/api/boards/{board['id']}").json()["weather"]["cost"]["shown"] == "green"
    assert c.patch(url, json={"criticality": 6}).status_code == 422


def test_last_manager_protected_and_audit(make_user, login):
    """Spec : PORT-31, PORT-38"""
    c, ws, board, users = setup_board(make_user, login)
    pid = board["_portfolio_id"]
    me = users["owner"].id
    assert c.put(f"/api/portfolios/{pid}/members", json={"user_id": me, "role": "viewer"}).status_code == 400
    assert c.delete(f"/api/portfolios/{pid}/members/{me}").status_code == 400
    c.patch(f"/api/boards/{board['id']}/assessment", json={"criticality": 2})
    audit = c.get(f"/api/workspaces/{ws['id']}/audit").json()
    actions = {a["action"] for a in audit}
    assert {"portfolio_request", "assessment"} <= actions


def test_detach_clears_overrides_and_assessment_needs_approval(make_user, login):
    """Spec : PORT-07, PORT-30, PORT-34, PORT-39, PORT-48"""
    c, ws, board, users = setup_board(make_user, login)
    pid, bid = board["_portfolio_id"], board["id"]
    assess = f"/api/boards/{bid}/assessment"
    assert c.patch(assess, json={"override_resources": "red", "criticality": 5}).status_code == 200
    # PORT-48 : retiré du portefeuille, le projet ne garde pas de surcharge orpheline
    info = c.post(f"/api/boards/{bid}/portfolio", json={"portfolio_id": None}).json()
    assert info["weather"]["resources"]["override"] is None and info["criticality"] is None
    # PORT-39 : un projet en attente ou refusé n'est pas évalué par le portefeuille
    c.put(f"/api/portfolios/{pid}/members", json={"user_id": users["member"].id, "role": "contributor"})
    member = login("member@ex.fr")
    bid2 = member.post(f"/api/workspaces/{ws['id']}/boards", json={"name": "Portail", "portfolio_id": pid}).json()["id"]
    assert c.patch(f"/api/boards/{bid2}/assessment", json={"override_health": "red"}).status_code == 400
    # PORT-34 : un membre ne peut pas se désigner chef de projet à la place du chef de projet
    assert member.patch(f"/api/boards/{bid}", json={"manager_id": users["member"].id}).status_code == 403
    # PORT-30 : suppression du portefeuille → projets détachés, surcharges retirées, audit par projet
    c.post(f"/api/boards/{bid}/portfolio", json={"portfolio_id": pid})
    c.patch(assess, json={"override_time": "orange"})
    assert login("admin@ex.fr").delete(f"/api/portfolios/{pid}").status_code == 204
    proj = c.get(f"/api/boards/{bid}").json()
    assert proj["portfolio_id"] is None and proj["weather"]["time"]["override"] is None
    actions = [e["action"] for e in c.get(f"/api/workspaces/{ws['id']}/audit").json()]
    assert "portfolio_detached" in actions


def test_project_outside_portfolio_attached_later(make_user, login):
    """Spec : PORT-47"""
    c, ws, board, users = setup_board(make_user, login)
    pid = board["_portfolio_id"]
    local = c.post(f"/api/workspaces/{ws['id']}/boards", json={"name": "Projet local"}).json()
    full = c.get(f"/api/boards/{local['id']}").json()
    assert full["portfolio_id"] is None and full["manager_id"] == users["owner"].id
    # plus tard, son chef de projet le rattache (gestionnaire du portefeuille : approuvé directement)
    r = c.post(f"/api/boards/{local['id']}/portfolio", json={"portfolio_id": pid})
    assert r.status_code == 200, r.text
    assert (r.json()["portfolio_id"], r.json()["portfolio_status"]) == (pid, "approved")
    names = [p["name"] for p in c.get(f"/api/portfolios/{pid}").json()["projects"]]
    assert "Projet local" in names
