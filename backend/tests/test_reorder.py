"""Spec 014 : réordonner colonnes et groupes."""

from io import BytesIO

from openpyxl import load_workbook
from sqlalchemy import select

from app.core.models import AuditLog
from tests.test_boards import setup_board


def _move(c, kind, obj_id, position):
    return c.patch(f"/api/{kind}/{obj_id}", json={"position": position})


def test_ordre_des_colonnes_conserve_et_commun(make_user, login):
    """Spec : ORD-02, ORD-14"""
    c, ws, board, users = setup_board(make_user, login)
    cols = board["columns"]
    first, second = cols[0], cols[1]
    item = c.post(
        f"/api/boards/{board['id']}/items",
        json={"group_id": board["groups"][0]["id"], "name": "T", "values": {str(first["id"]): "doing"}},
    ).json()
    # La 1re colonne passe entre la 2e et la 3e (milieu des positions voisines)
    r = _move(c, "columns", first["id"], (cols[1]["position"] + cols[2]["position"]) / 2)
    assert r.status_code == 200, r.text
    # Un autre utilisateur voit le nouvel ordre
    other = login("member@ex.fr").get(f"/api/boards/{board['id']}").json()
    ids = [col["id"] for col in other["columns"]]
    assert ids[:2] == [second["id"], first["id"]]
    # ORD-14 : valeurs, titre et largeur inchangés
    moved = next(col for col in other["columns"] if col["id"] == first["id"])
    assert (moved["title"], moved["width"]) == (first["title"], first["width"])
    assert next(i for i in other["items"] if i["id"] == item["id"])["values"] == {str(first["id"]): "doing"}


def test_ordre_des_groupes_conserve_avec_leurs_elements(make_user, login):
    """Spec : ORD-02, ORD-24"""
    c, ws, board, users = setup_board(make_user, login)
    g1 = board["groups"][0]
    g2 = c.post(f"/api/boards/{board['id']}/groups", json={"title": "Phase 2"}).json()
    g3 = c.post(f"/api/boards/{board['id']}/groups", json={"title": "Phase 3"}).json()
    names = ["A", "B", "C"]
    for name in names:
        c.post(f"/api/boards/{board['id']}/items", json={"group_id": g3["id"], "name": name})
    # Le dernier groupe passe en tête
    assert _move(c, "groups", g3["id"], g1["position"] - 1).status_code == 200
    full = c.get(f"/api/boards/{board['id']}").json()
    assert [g["id"] for g in full["groups"]] == [g3["id"], g1["id"], g2["id"]]
    assert [i["name"] for i in full["items"] if i["group_id"] == g3["id"]] == names


def test_export_suit_le_nouvel_ordre(make_user, login):
    """Spec : ORD-03"""
    c, ws, board, users = setup_board(make_user, login)
    cols = board["columns"]
    g1 = board["groups"][0]
    g2 = c.post(f"/api/boards/{board['id']}/groups", json={"title": "Deuxième"}).json()
    c.post(f"/api/boards/{board['id']}/items", json={"group_id": g1["id"], "name": "Un"})
    c.post(f"/api/boards/{board['id']}/items", json={"group_id": g2["id"], "name": "Deux"})
    _move(c, "columns", cols[-1]["id"], cols[0]["position"] - 1)
    _move(c, "groups", g2["id"], g1["position"] - 1)
    r = c.get(f"/api/boards/{board['id']}/export.xlsx")
    sheet = load_workbook(BytesIO(r.content)).active
    header = [cell.value for cell in sheet[1]]
    assert header[2] == cols[-1]["title"]
    assert [sheet.cell(row, 2).value for row in (2, 3)] == ["Deux", "Un"]


def test_lecteur_ne_peut_pas_reordonner(make_user, login):
    """Spec : ORD-01"""
    c, ws, board, users = setup_board(make_user, login)
    v = login("viewer@ex.fr")
    assert _move(v, "columns", board["columns"][0]["id"], 99).status_code == 403
    assert _move(v, "groups", board["groups"][0]["id"], 99).status_code == 403
    assert login("outsider@ex.fr").patch(
        f"/api/columns/{board['columns'][0]['id']}", json={"position": 99}
    ).status_code == 404


def test_deplacement_trace_dans_l_audit(make_user, login, db):
    """Spec : ORD-08"""
    c, ws, board, users = setup_board(make_user, login)
    col = board["columns"][0]
    group = board["groups"][0]
    m = login("member@ex.fr")
    assert _move(m, "columns", col["id"], 42.5).status_code == 200
    assert _move(m, "groups", group["id"], 7).status_code == 200
    logs = db.scalars(select(AuditLog).where(AuditLog.action == "update")).all()
    found = {(log.entity, log.entity_id, log.user_id): log.details for log in logs}
    assert found[("column", col["id"], users["member"].id)]["position"] == 42.5
    assert found[("group", group["id"], users["member"].id)]["position"] == 7
