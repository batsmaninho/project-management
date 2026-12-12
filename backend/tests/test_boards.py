import io

from openpyxl import load_workbook


def setup_board(make_user, login):
    owner = make_user("owner@ex.fr", "Olivia")
    member = make_user("member@ex.fr", "Marc")
    viewer = make_user("viewer@ex.fr", "Vera")
    outsider = make_user("outsider@ex.fr", "Oscar")
    make_user("admin@ex.fr", "Admin", superadmin=True)
    pf = login("admin@ex.fr").post(
        "/api/portfolios", json={"name": "DSI", "manager_id": owner.id}
    ).json()
    c = login("owner@ex.fr")
    ws = c.post("/api/workspaces", json={"name": "Projets"}).json()
    c.put(f"/api/workspaces/{ws['id']}/members", json={"user_id": member.id, "role": "member"})
    c.put(f"/api/workspaces/{ws['id']}/members", json={"user_id": viewer.id, "role": "viewer"})
    board = c.post(
        f"/api/workspaces/{ws['id']}/boards", json={"name": "ERP", "portfolio_id": pf["id"]}
    ).json()
    full = c.get(f"/api/boards/{board['id']}").json()
    full["_portfolio_id"] = pf["id"]
    return c, ws, full, {"owner": owner, "member": member, "viewer": viewer, "outsider": outsider}


def test_board_defaults_and_item_values(make_user, login):
    """Spec : TAB-02, TAB-31"""
    c, ws, board, users = setup_board(make_user, login)
    # DEP-04 : la colonne « Date » simple reste disponible
    c.post(f"/api/boards/{board['id']}/columns", json={"title": "Livraison", "type": "date"})
    board = c.get(f"/api/boards/{board['id']}").json()
    cols = {col["type"]: col for col in board["columns"]}
    assert {"status", "person", "date", "timeline", "dependency"} <= set(cols)
    group_id = board["groups"][0]["id"]
    m = login("member@ex.fr")
    item = m.post(
        f"/api/boards/{board['id']}/items",
        json={
            "group_id": group_id,
            "name": "Tâche",
            "values": {
                str(cols["status"]["id"]): "doing",
                str(cols["person"]["id"]): users["member"].id,
                str(cols["date"]["id"]): "2027-03-01",
            },
        },
    )
    assert item.status_code == 201, item.text
    item = item.json()
    # mise à jour partielle : seule la date change, null efface la personne
    r = m.patch(
        f"/api/items/{item['id']}",
        json={"values": {str(cols["date"]["id"]): "2027-04-02", str(cols["person"]["id"]): None}},
    )
    values = r.json()["values"]
    assert values == {str(cols["status"]["id"]): "doing", str(cols["date"]["id"]): "2027-04-02"}


def test_invalid_values_rejected(make_user, login):
    """Spec : TAB-32"""
    c, ws, board, users = setup_board(make_user, login)
    cols = {col["type"]: col for col in board["columns"]}
    group_id = board["groups"][0]["id"]
    url = f"/api/boards/{board['id']}/items"
    bad = [
        {str(cols["status"]["id"]): "inconnu"},
        {str(cols["person"]["id"]): users["outsider"].id},  # pas membre de l'espace
        {str(cols["timeline"]["id"]): "31/12/2027"},
        {str(cols["timeline"]["id"]): {"start": "2027-12-31"}},
        {str(cols["dependency"]["id"]): [999999]},
        {"999999": "x"},
    ]
    for values in bad:
        r = c.post(url, json={"group_id": group_id, "name": "x", "values": values})
        assert r.status_code == 422, values


def test_permissions(make_user, login):
    """Spec : ESP-02, ESP-03, ESP-04, rôles"""
    c, ws, board, users = setup_board(make_user, login)
    group_id = board["groups"][0]["id"]
    new_item = {"group_id": group_id, "name": "x"}
    viewer = login("viewer@ex.fr")
    assert viewer.get(f"/api/boards/{board['id']}").status_code == 200
    assert viewer.post(f"/api/boards/{board['id']}/items", json=new_item).status_code == 403
    outsider = login("outsider@ex.fr")
    assert outsider.get(f"/api/boards/{board['id']}").status_code == 404
    assert outsider.get("/api/workspaces").json() == []
    item = c.post(f"/api/boards/{board['id']}/items", json=new_item).json()
    assert outsider.patch(f"/api/items/{item['id']}", json={"name": "piraté"}).status_code == 404
    assert outsider.get(f"/api/boards/{board['id']}/export.xlsx").status_code == 404
    member = login("member@ex.fr")
    r = member.put(f"/api/workspaces/{ws['id']}/members", json={"user_id": users["outsider"].id, "role": "member"})
    assert r.status_code == 403


def test_last_owner_protected(make_user, login):
    """Spec : ESP-05"""
    c, ws, board, users = setup_board(make_user, login)
    r = c.put(f"/api/workspaces/{ws['id']}/members", json={"user_id": users["owner"].id, "role": "member"})
    assert r.status_code == 400
    assert c.delete(f"/api/workspaces/{ws['id']}/members/{users['owner'].id}").status_code == 400


def test_delete_status_label_and_column_cleans_values(make_user, login):
    """Spec : TAB-13"""
    c, ws, board, users = setup_board(make_user, login)
    status_col = next(col for col in board["columns"] if col["type"] == "status")
    key = str(status_col["id"])
    item = c.post(
        f"/api/boards/{board['id']}/items",
        json={"group_id": board["groups"][0]["id"], "name": "x", "values": {key: "stuck"}},
    ).json()
    labels = [lab for lab in status_col["settings"]["labels"] if lab["id"] != "stuck"]
    assert c.patch(f"/api/columns/{status_col['id']}", json={"labels": labels}).status_code == 200
    full = c.get(f"/api/boards/{board['id']}").json()
    assert key not in next(i for i in full["items"] if i["id"] == item["id"])["values"]


def test_export_and_audit(make_user, login):
    """Spec : EXP-01, EXP-03, AUD-01, AUD-02"""
    c, ws, board, users = setup_board(make_user, login)
    c.post(
        f"/api/boards/{board['id']}/items",
        json={"group_id": board["groups"][0]["id"], "name": "=CMD()"},
    )
    r = c.get(f"/api/boards/{board['id']}/export.xlsx")
    assert r.status_code == 200
    sheet = load_workbook(io.BytesIO(r.content)).active
    assert sheet.cell(1, 2).value == "Élément"
    assert sheet.cell(2, 2).value == "'=CMD()"  # formule neutralisée
    audit = c.get(f"/api/workspaces/{ws['id']}/audit").json()
    actions = {(a["entity"], a["action"]) for a in audit}
    assert ("item", "create") in actions and ("board", "create") in actions
    assert login("member@ex.fr").get(f"/api/workspaces/{ws['id']}/audit").status_code == 403
