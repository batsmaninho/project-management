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


def test_board_lifecycle_by_member(make_user, login):
    """Spec : TAB-01"""
    c, ws, board, users = setup_board(make_user, login)
    m = login("member@ex.fr")
    r = m.post(f"/api/workspaces/{ws['id']}/boards", json={"name": "Paie"})
    assert r.status_code == 201, r.text
    url = f"/api/boards/{r.json()['id']}"
    r = m.patch(url, json={"name": "Paie 2027", "description": "Refonte de la paie"})
    assert r.status_code == 200, r.text
    assert (r.json()["name"], r.json()["description"]) == ("Paie 2027", "Refonte de la paie")
    assert login("viewer@ex.fr").delete(url).status_code == 403
    assert m.delete(url).status_code == 204
    assert m.get(url).status_code == 404


def test_columns_add_rename_reorder_resize_delete(make_user, login):
    """Spec : TAB-10, TAB-14"""
    c, ws, board, users = setup_board(make_user, login)
    m = login("member@ex.fr")
    col = m.post(f"/api/boards/{board['id']}/columns", json={"title": "Livraison", "type": "date"})
    assert col.status_code == 201, col.text
    col = col.json()
    url = f"/api/columns/{col['id']}"
    r = m.patch(url, json={"title": "Date de livraison", "position": 0.5, "width": 240}).json()
    assert (r["title"], r["position"], r["width"]) == ("Date de livraison", 0.5, 240)
    full = m.get(f"/api/boards/{board['id']}").json()
    assert full["columns"][0]["id"] == col["id"]  # réordonnée en tête
    assert m.patch(url, json={"width": 10}).status_code == 422
    assert login("viewer@ex.fr").patch(url, json={"title": "x"}).status_code == 403
    # TAB-14 : supprimer la colonne efface ses valeurs
    key = str(col["id"])
    item = m.post(
        f"/api/boards/{board['id']}/items",
        json={"group_id": board["groups"][0]["id"], "name": "x", "values": {key: "2027-03-01"}},
    ).json()
    assert item["values"] == {key: "2027-03-01"}
    assert m.delete(url).status_code == 204
    full = m.get(f"/api/boards/{board['id']}").json()
    assert all(c_["id"] != col["id"] for c_ in full["columns"])
    assert key not in next(i for i in full["items"] if i["id"] == item["id"])["values"]


def test_status_labels_default_and_editable(make_user, login):
    """Spec : TAB-11, TAB-12, UI-82"""
    c, ws, board, users = setup_board(make_user, login)
    status_col = next(col for col in board["columns"] if col["type"] == "status")
    labels = status_col["settings"]["labels"]
    assert [(lab["label"], lab["color"], bool(lab.get("done"))) for lab in labels] == [
        ("À faire", "#64748b", False),  # ardoise
        ("En cours", "#d97706", False),  # ambre
        ("Bloqué", "#c2410c", False),  # brique
        ("Terminé", "#3f8f5f", True),  # sauge
    ]
    # TAB-12 : libellé, couleur et « compte comme terminé » modifiables
    edited = [dict(lab) for lab in labels]
    edited[1] = {**edited[1], "label": "En recette", "color": "#123456", "done": True}
    r = login("member@ex.fr").patch(f"/api/columns/{status_col['id']}", json={"labels": edited})
    assert r.status_code == 200, r.text
    assert r.json()["settings"]["labels"][1] == {"id": "doing", "label": "En recette", "color": "#123456", "done": True}
    # l'étiquette modifiée compte désormais comme terminée dans l'avancement
    c.post(
        f"/api/boards/{board['id']}/items",
        json={"group_id": board["groups"][0]["id"], "name": "x", "values": {str(status_col["id"]): "doing"}},
    )
    project = c.get(f"/api/portfolios/{board['_portfolio_id']}").json()["projects"][0]
    assert project["items_done"] == 1


def test_groups_lifecycle(make_user, login):
    """Spec : TAB-20, TAB-21"""
    c, ws, board, users = setup_board(make_user, login)
    m = login("member@ex.fr")
    first = board["groups"][0]
    g = m.post(f"/api/boards/{board['id']}/groups", json={"title": "Recette", "color": "#3f8f5f"})
    assert g.status_code == 201, g.text
    g = g.json()
    r = m.patch(f"/api/groups/{g['id']}", json={"title": "Recette métier", "color": "#c2410c", "position": 0}).json()
    assert (r["title"], r["color"], r["position"]) == ("Recette métier", "#c2410c", 0)
    full = m.get(f"/api/boards/{board['id']}").json()
    assert [grp["id"] for grp in full["groups"]] == [g["id"], first["id"]]  # réordonné
    # TAB-21 : supprimer un groupe supprime ses éléments ; le dernier groupe reste
    item = m.post(f"/api/boards/{board['id']}/items", json={"group_id": g["id"], "name": "dans Recette"}).json()
    assert m.delete(f"/api/groups/{g['id']}").status_code == 204
    full = m.get(f"/api/boards/{board['id']}").json()
    assert all(i["id"] != item["id"] for i in full["items"])
    assert m.delete(f"/api/groups/{first['id']}").status_code == 400
    assert len(m.get(f"/api/boards/{board['id']}").json()["groups"]) == 1


def test_items_lifecycle(make_user, login):
    """Spec : TAB-30"""
    c, ws, board, users = setup_board(make_user, login)
    m = login("member@ex.fr")
    g1 = board["groups"][0]["id"]
    g2 = m.post(f"/api/boards/{board['id']}/groups", json={"title": "Autre"}).json()["id"]
    a = m.post(f"/api/boards/{board['id']}/items", json={"group_id": g1, "name": "A"}).json()
    b = m.post(f"/api/boards/{board['id']}/items", json={"group_id": g1, "name": "B"}).json()
    r = m.patch(f"/api/items/{a['id']}", json={"name": "A renommé"})
    assert r.status_code == 200 and r.json()["name"] == "A renommé"
    # déplacer : changer de groupe, puis de position
    moved = m.patch(f"/api/items/{b['id']}", json={"group_id": g2}).json()
    assert moved["group_id"] == g2
    m.patch(f"/api/items/{b['id']}", json={"group_id": g1, "position": a["position"] - 1})
    items = sorted(
        (i for i in m.get(f"/api/boards/{board['id']}").json()["items"] if i["group_id"] == g1),
        key=lambda i: i["position"],
    )
    assert [i["id"] for i in items] == [b["id"], a["id"]]
    assert login("viewer@ex.fr").delete(f"/api/items/{a['id']}").status_code == 403
    assert m.delete(f"/api/items/{a['id']}").status_code == 204
    assert all(i["id"] != a["id"] for i in m.get(f"/api/boards/{board['id']}").json()["items"])


def test_export_readable_values(make_user, login):
    """Spec : EXP-02"""
    c, ws, board, users = setup_board(make_user, login)
    cols = {col["type"]: col for col in board["columns"]}
    c.post(
        f"/api/boards/{board['id']}/items",
        json={
            "group_id": board["groups"][0]["id"],
            "name": "Tâche",
            "values": {str(cols["status"]["id"]): "doing", str(cols["person"]["id"]): users["member"].id},
        },
    )
    sheet = load_workbook(io.BytesIO(c.get(f"/api/boards/{board['id']}/export.xlsx").content)).active
    header = [cell.value for cell in sheet[1]]
    row = dict(zip(header, [cell.value for cell in sheet[2]], strict=True))
    assert row["Statut"] == "En cours"  # libellé, pas l'identifiant « doing »
    assert row["Responsable"] == "Marc"  # nom, pas l'identifiant
