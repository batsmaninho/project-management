from datetime import date, timedelta

from tests.test_boards import setup_board


def test_project_fields_and_portfolio(make_user, login):
    """Spec : PORT-01, PORT-10, PORT-11, PORT-12, PORT-21"""
    c, ws, board, users = setup_board(make_user, login)
    status_col = next(col for col in board["columns"] if col["type"] == "status")
    date_col = next(col for col in board["columns"] if col["type"] == "date")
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
        json={
            "manager_id": users["member"].id,
            "health": "amber",
            "phase": "execution",
            "start_date": "2026-01-01",
            "end_date": yesterday,
            "budget": 100000,
            "spent": 25000,
        },
    )
    assert r.status_code == 200, r.text
    assert r.json()["health"] == "amber"

    projects = c.get("/api/portfolio").json()
    assert len(projects) == 1
    p = projects[0]
    assert p["items_total"] == 4 and p["items_done"] == 2 and p["progress"] == 0.5
    assert p["items_overdue"] == 1  # « b » ; « d » est en retard mais terminé
    assert p["late"] is True
    assert p["manager"]["id"] == users["member"].id
    assert p["workspace_name"] == "Projets"


def test_portfolio_validation_and_isolation(make_user, login):
    """Spec : PORT-02, PORT-03, PORT-22"""
    c, ws, board, users = setup_board(make_user, login)
    url = f"/api/boards/{board['id']}"
    assert c.patch(url, json={"manager_id": users["outsider"].id}).status_code == 422
    assert c.patch(url, json={"start_date": "2027-05-01", "end_date": "2027-01-01"}).status_code == 422
    assert c.patch(url, json={"health": "violet"}).status_code == 422
    assert login("viewer@ex.fr").patch(url, json={"health": "red"}).status_code == 403
    assert login("outsider@ex.fr").get("/api/portfolio").json() == []
    assert len(login("viewer@ex.fr").get("/api/portfolio").json()) == 1
