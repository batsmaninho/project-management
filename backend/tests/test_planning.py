"""Specs 011 (sous-éléments), 012 (charge) et 013 (dates, jalons, dépendances)."""

from tests.test_boards import setup_board


def _cols(board):
    by = {}
    for c in board["columns"]:
        key = c["settings"].get("role") or c["type"]
        by.setdefault(key, c)
    return {k: str(v["id"]) for k, v in by.items()}


def _add(c, board, name, values=None, **extra):
    r = c.post(
        f"/api/boards/{board['id']}/items",
        json={"group_id": board["groups"][0]["id"], "name": name, "values": values or {}, **extra},
    )
    assert r.status_code == 201, r.text
    return r.json()


def _tl(start, end):
    return {"start": start, "end": end}


def test_default_columns(make_user, login):
    """Spec : TAB-02, DEP-02, DEP-06, CHG-01, DEP-20"""
    c, ws, board, users = setup_board(make_user, login)
    assert [(col["title"], col["type"]) for col in board["columns"]] == [
        ("Statut", "status"), ("Responsable", "person"), ("Début → Fin", "timeline"),
        ("Charge prévue", "number"), ("Charge consommée", "number"), ("Dépend de", "dependency"),
    ]


def test_sub_items_rules(make_user, login):
    """Spec : SUB-01, SUB-02, SUB-04, SUB-05, SUB-06, SUB-07"""
    c, ws, board, users = setup_board(make_user, login)
    cols = _cols(board)
    task = _add(c, board, "Tâche", {cols["status"]: "done"})
    sub = _add(c, board, "Sous-tâche", {cols["status"]: "todo"}, parent_id=task["id"])
    assert sub["parent_id"] == task["id"] and sub["group_id"] == task["group_id"]
    # SUB-02 : un seul niveau
    r = c.post(f"/api/boards/{board['id']}/items",
               json={"group_id": task["group_id"], "name": "x", "parent_id": sub["id"]})
    assert r.status_code == 422
    # SUB-01 : un lecteur ne crée pas de sous-élément
    viewer = login("viewer@ex.fr")
    assert viewer.post(f"/api/boards/{board['id']}/items",
                       json={"group_id": task["group_id"], "name": "x", "parent_id": task["id"]}).status_code == 403
    # SUB-04 : la tâche emmène ses sous-éléments
    g2 = c.post(f"/api/boards/{board['id']}/groups", json={"title": "Autre"}).json()
    assert c.patch(f"/api/items/{task['id']}", json={"group_id": g2["id"]}).status_code == 200
    items = {i["id"]: i for i in c.get(f"/api/boards/{board['id']}").json()["items"]}
    assert items[sub["id"]]["group_id"] == g2["id"]
    # SUB-05 : un sous-élément ne change pas de groupe seul
    assert c.patch(f"/api/items/{sub['id']}", json={"group_id": board["groups"][0]["id"]}).status_code == 422
    # SUB-06 : l'avancement ne compte que les tâches (1 tâche terminée sur 1)
    p = c.get(f"/api/portfolios/{board['_portfolio_id']}").json()["projects"][0]
    assert p["items_total"] == 1 and p["progress"] == 1.0
    # SUB-04 : supprimer la tâche supprime ses sous-éléments ; SUB-07 : audit
    assert c.delete(f"/api/items/{task['id']}").status_code == 204
    assert c.get(f"/api/boards/{board['id']}").json()["items"] == []
    actions = [(e["entity"], e["action"]) for e in c.get(f"/api/workspaces/{ws['id']}/audit").json()]
    assert ("item", "create") in actions and ("item", "delete") in actions


def test_load_values_and_totals(make_user, login):
    """Spec : CHG-03, CHG-04, CHG-10, CHG-11, CHG-20, CHG-21"""
    c, ws, board, users = setup_board(make_user, login)
    cols = _cols(board)
    planned, spent = cols["load_planned"], cols["load_spent"]
    # CHG-03 : positif, deux décimales au plus
    assert c.post(f"/api/boards/{board['id']}/items",
                  json={"group_id": board["groups"][0]["id"], "name": "x", "values": {planned: -1}}).status_code == 422
    assert c.post(f"/api/boards/{board['id']}/items",
                  json={"group_id": board["groups"][0]["id"], "name": "x", "values": {planned: 1.234}}).status_code == 422
    # CHG-03 : une charge infinie ou NaN est refusée (et ne provoque pas d'erreur serveur)
    for raw in ("Infinity", "NaN"):
        body = f'{{"group_id": {board["groups"][0]["id"]}, "name": "x", "values": {{"{planned}": {raw}}}}}'
        r = c.post(f"/api/boards/{board['id']}/items", content=body, headers={"Content-Type": "application/json"})
        assert r.status_code == 422, raw
    a = _add(c, board, "A", {planned: 4, spent: 1.5})
    b = _add(c, board, "B", {planned: 10, spent: 2})
    # CHG-10 : la tâche B avec sous-éléments vaut leur somme ; CHG-11 : sa valeur propre est ignorée
    _add(c, board, "B1", {planned: 3, spent: 6}, parent_id=b["id"])
    _add(c, board, "B2", {planned: 2.5}, parent_id=b["id"])
    assert c.patch(f"/api/items/{b['id']}", json={"values": {planned: 1}}).status_code == 422
    full = c.get(f"/api/boards/{board['id']}").json()
    assert full["load_planned"] == 9.5 and full["load_spent"] == 7.5  # 4 + (3 + 2,5) ; 1,5 + 6
    assert full["load_ratio"] == round(7.5 / 9.5, 4)
    # CHG-21 : visibles dans le portefeuille
    p = c.get(f"/api/portfolios/{board['_portfolio_id']}").json()["projects"][0]
    assert p["load_planned"] == 9.5 and p["load_spent"] == 7.5
    # CHG-04 : colonnes de charge non supprimables
    assert c.delete(f"/api/columns/{planned}").status_code == 400
    assert c.patch(f"/api/columns/{planned}", json={"title": "Prévu (j)"}).status_code == 200
    assert a["values"][planned] == 4


def test_timeline_and_milestones(make_user, login):
    """Spec : DEP-01, DEP-05, DEP-10, DEP-11"""
    c, ws, board, users = setup_board(make_user, login)
    cols = _cols(board)
    tl, planned = cols["timeline"], cols["load_planned"]
    bad = {"group_id": board["groups"][0]["id"], "name": "x", "values": {tl: _tl("2027-02-01", "2027-01-01")}}
    assert c.post(f"/api/boards/{board['id']}/items", json=bad).status_code == 422
    t = _add(c, board, "En retard", {tl: _tl("2020-01-01", "2020-01-10"), planned: 2})
    p = c.get(f"/api/portfolios/{board['_portfolio_id']}").json()["projects"][0]
    assert p["items_overdue"] == 1  # DEP-05 : fin dépassée
    # DEP-10 / DEP-11 : passage en jalon → une seule date, plus de charge
    r = c.patch(f"/api/items/{t['id']}", json={"is_milestone": True})
    assert r.status_code == 200
    assert r.json()["values"][tl] == _tl("2020-01-10", "2020-01-10") and planned not in r.json()["values"]
    assert c.patch(f"/api/items/{t['id']}", json={"values": {tl: _tl("2020-01-01", "2020-01-10")}}).status_code == 422
    assert c.patch(f"/api/items/{t['id']}", json={"values": {planned: 1}}).status_code == 422
    r = c.post(f"/api/boards/{board['id']}/items",
               json={"group_id": t["group_id"], "name": "s", "parent_id": t["id"]})
    assert r.status_code == 422


def test_dependencies_and_impact(make_user, login):
    """Spec : DEP-21, DEP-22, DEP-23, DEP-24, DEP-25, DEP-26, DEP-27, DEP-29, DEP-50, DEP-54, DEP-55, DEP-56"""
    c, ws, board, users = setup_board(make_user, login)
    cols = _cols(board)
    tl, dep = cols["timeline"], cols["dependency"]
    c.patch(f"/api/boards/{board['id']}", json={"end_date": "2027-01-26"})
    y = _add(c, board, "Y", {tl: _tl("2027-01-01", "2027-01-10")})
    x = _add(c, board, "X", {tl: _tl("2027-01-11", "2027-01-20"), dep: [y["id"]]})
    j = _add(c, board, "Jalon", {tl: _tl("2027-01-25", "2027-01-25"), dep: [x["id"]]}, is_milestone=True)
    free = _add(c, board, "Sans dates", {dep: [y["id"]]})  # DEP-26
    # DEP-23 : boucle refusée ; DEP-22 : pas de dépendance vers un sous-élément
    assert c.patch(f"/api/items/{y['id']}", json={"values": {dep: [j["id"]]}}).status_code == 422
    sub = _add(c, board, "sub", parent_id=x["id"])
    assert c.patch(f"/api/items/{y['id']}", json={"values": {dep: [sub["id"]]}}).status_code == 422
    # DEP-21 : X ne peut pas commencer avant le lendemain de la fin de Y
    assert c.patch(f"/api/items/{x['id']}", json={"values": {tl: _tl("2027-01-05", "2027-01-20")}}).status_code == 422
    # DEP-50 : repousser Y demande confirmation, avec l'impact
    move = {"values": {tl: _tl("2027-01-01", "2027-01-17")}}
    r = c.patch(f"/api/items/{y['id']}", json=move)
    assert r.status_code == 409
    imp = r.json()["detail"]["impact"]
    assert [(s["name"], s["delta_days"]) for s in imp["shifts"]] == [("Jalon", 3), ("X", 7)]  # jalons d'abord
    assert imp["planning_end_before"] == "2027-01-25" and imp["planning_end_after"] == "2027-01-28"
    assert imp["project_end_date"] == "2027-01-26"  # DEP-54 : dépassement de la fin prévue
    # rien n'a changé tant que ce n'est pas confirmé (DEP-27)
    items = {i["id"]: i for i in c.get(f"/api/boards/{board['id']}").json()["items"]}
    assert items[x["id"]]["values"][tl]["start"] == "2027-01-11"
    # DEP-56 : version périmée → nouvelle fenêtre
    stale = c.patch(f"/api/items/{y['id']}", json={**move, "apply_shifts": True, "planning_version": "périmée"})
    assert stale.status_code == 409
    # DEP-55 : application en une fois, en cascade (DEP-24)
    ok = c.patch(f"/api/items/{y['id']}", json={**move, "apply_shifts": True, "planning_version": imp["planning_version"]})
    assert ok.status_code == 200, ok.text
    items = {i["id"]: i for i in c.get(f"/api/boards/{board['id']}").json()["items"]}
    assert items[x["id"]]["values"][tl] == _tl("2027-01-18", "2027-01-27")
    assert items[j["id"]]["values"][tl] == _tl("2027-01-28", "2027-01-28")
    assert tl not in items[free["id"]]["values"]
    # DEP-25 : avancer Y ne ramène pas X
    assert c.patch(f"/api/items/{y['id']}", json={"values": {tl: _tl("2027-01-01", "2027-01-05")}}).status_code == 200
    # DEP-27 : décalages tracés
    actions = [e["action"] for e in c.get(f"/api/workspaces/{ws['id']}/audit").json()]
    assert actions.count("planning_shift") == 2
    # DEP-29 : supprimer Y retire les dépendances vers lui
    c.delete(f"/api/items/{y['id']}")
    items = {i["id"]: i for i in c.get(f"/api/boards/{board['id']}").json()["items"]}
    assert dep not in items[x["id"]]["values"]


def test_new_dependency_shifts_item_itself(make_user, login):
    """Spec : DEP-24"""
    c, ws, board, users = setup_board(make_user, login)
    cols = _cols(board)
    tl, dep = cols["timeline"], cols["dependency"]
    y = _add(c, board, "Y", {tl: _tl("2027-01-01", "2027-01-10")})
    x = _add(c, board, "X", {tl: _tl("2027-01-05", "2027-01-06")})
    r = c.patch(f"/api/items/{x['id']}", json={"values": {dep: [y["id"]]}})
    assert r.status_code == 409
    imp = r.json()["detail"]["impact"]
    assert imp["new"] == _tl("2027-01-11", "2027-01-12")
    ok = c.patch(f"/api/items/{x['id']}", json={"values": {dep: [y["id"]]}, "apply_shifts": True,
                                                 "planning_version": imp["planning_version"]})
    assert ok.json()["values"][tl] == _tl("2027-01-11", "2027-01-12")


def test_export_with_sub_items(make_user, login):
    """Spec : SUB-24"""
    c, ws, board, users = setup_board(make_user, login)
    cols = _cols(board)
    t = _add(c, board, "Tâche", {cols["timeline"]: _tl("2027-01-01", "2027-01-02")})
    _add(c, board, "Sous", parent_id=t["id"])
    from io import BytesIO

    from openpyxl import load_workbook

    wb = load_workbook(BytesIO(c.get(f"/api/boards/{board['id']}/export.xlsx").content))
    rows = list(wb.active.iter_rows(values_only=True))
    assert rows[1][1] == "Tâche" and rows[1][4] == "01/01/2027 → 02/01/2027"
    assert rows[2][1] == "↳ Sous"


def test_sub_items_share_columns_and_rules(make_user, login):
    """Spec : SUB-03"""
    c, ws, board, users = setup_board(make_user, login)
    status_col = next(col for col in board["columns"] if col["type"] == "status")
    st = str(status_col["id"])
    date_col = c.post(f"/api/boards/{board['id']}/columns", json={"title": "Livraison", "type": "date"}).json()
    dt = str(date_col["id"])
    task = _add(c, board, "Tâche")
    sub = _add(c, board, "Sous-élément", {st: "stuck", dt: "2027-03-01"}, parent_id=task["id"])
    # mêmes règles de valeurs que les tâches (TAB-31, TAB-32)
    assert c.patch(f"/api/items/{sub['id']}", json={"values": {st: "inconnu"}}).status_code == 422
    assert c.patch(f"/api/items/{sub['id']}", json={"values": {dt: "01/03/2027"}}).status_code == 422
    # supprimer une étiquette (TAB-13) ou une colonne (TAB-14) s'applique aussi aux sous-éléments
    labels = [lab for lab in status_col["settings"]["labels"] if lab["id"] != "stuck"]
    assert c.patch(f"/api/columns/{status_col['id']}", json={"labels": labels}).status_code == 200
    assert c.delete(f"/api/columns/{date_col['id']}").status_code == 204
    items = {i["id"]: i for i in c.get(f"/api/boards/{board['id']}").json()["items"]}
    assert items[sub["id"]]["values"] == {}


def test_overspent_load_does_not_change_weather(make_user, login):
    """Spec : CHG-22"""
    c, ws, board, users = setup_board(make_user, login)
    cols = _cols(board)
    _add(c, board, "A", {cols["load_planned"]: 2, cols["load_spent"]: 5})
    full = c.get(f"/api/boards/{board['id']}").json()
    assert full["load_ratio"] == 2.5  # 250 % consommé
    assert (full["health"], full["health_cost"], full["health_time"]) == ("green", "green", "green")
    project = c.get(f"/api/portfolios/{board['_portfolio_id']}").json()["projects"][0]
    assert project["load_ratio"] == 2.5 and project["health"] == "green"


def test_impact_window_content_and_project_end_kept(make_user, login):
    """Spec : DEP-28, DEP-51, DEP-52"""
    c, ws, board, users = setup_board(make_user, login)
    cols = _cols(board)
    tl, dep = cols["timeline"], cols["dependency"]
    c.patch(f"/api/boards/{board['id']}", json={"end_date": "2027-01-26"})
    y = _add(c, board, "Y", {tl: _tl("2027-01-01", "2027-01-10")})
    x = _add(c, board, "X", {tl: _tl("2027-01-11", "2027-01-20"), dep: [y["id"]]})
    _add(c, board, "Jalon", {tl: _tl("2027-01-25", "2027-01-25"), dep: [x["id"]]}, is_milestone=True)
    move = {"values": {tl: _tl("2027-01-01", "2027-01-17")}}
    imp = c.patch(f"/api/items/{y['id']}", json=move).json()["detail"]["impact"]
    # DEP-51 : la modification demandée, avant / après
    assert imp["item_name"] == "Y"
    assert (imp["old"], imp["new"]) == (_tl("2027-01-01", "2027-01-10"), _tl("2027-01-01", "2027-01-17"))
    # DEP-52 : éléments décalés avec anciennes et nouvelles dates et décalage ; jalons en premier
    assert [(s["name"], s["is_milestone"], s["old"], s["new"], s["delta_days"]) for s in imp["shifts"]] == [
        ("Jalon", True, _tl("2027-01-25", "2027-01-25"), _tl("2027-01-28", "2027-01-28"), 3),
        ("X", False, _tl("2027-01-11", "2027-01-20"), _tl("2027-01-18", "2027-01-27"), 7),
    ]
    ok = c.patch(f"/api/items/{y['id']}", json={**move, "apply_shifts": True, "planning_version": imp["planning_version"]})
    assert ok.status_code == 200, ok.text
    # DEP-28 : la fiche voit le dépassement ; la fin prévue du projet n'est pas modifiée
    full = c.get(f"/api/boards/{board['id']}").json()
    assert full["end_date"] == "2027-01-26"
    assert full["planning_end"] == "2027-01-28" > full["end_date"]
