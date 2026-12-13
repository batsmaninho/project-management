"""Spec 015 : duplication et modèles de groupes et de projets."""

from sqlalchemy import select

from app.core.models import AuditLog
from tests.test_boards import setup_board


def _cols(board):
    by = {c["type"]: str(c["id"]) for c in board["columns"] if not c["settings"].get("role")}
    for c in board["columns"]:
        if c["settings"].get("role"):
            by[c["settings"]["role"]] = str(c["id"])
    return by


def fill(c, board, users):
    """Groupe 1 : A (avec sous-élément A1), B dépend de A ; groupe 2 : C dépend de A."""
    k = _cols(board)
    bid = board["id"]
    g1 = board["groups"][0]
    g2 = c.post(f"/api/boards/{bid}/groups", json={"title": "Recette", "color": "#3f8f5f"}).json()

    def add(group, name, values=None, parent=None):
        r = c.post(f"/api/boards/{bid}/items", json={
            "group_id": group["id"], "name": name, "values": values or {}, "parent_id": parent,
        })
        assert r.status_code == 201, r.text
        return r.json()

    a = add(g1, "A", {k["status"]: "doing", k["person"]: users["member"].id,
                      k["timeline"]: {"start": "2027-03-01", "end": "2027-03-05"},
                      k["load_planned"]: 3, k["load_spent"]: 1})
    a1 = add(g1, "A1", {k["load_planned"]: 2, k["status"]: "done"}, parent=a["id"])
    b = add(g1, "B", {k["timeline"]: {"start": "2027-03-06", "end": "2027-03-10"}, k["text"]: "note"}
            if "text" in k else {k["timeline"]: {"start": "2027-03-06", "end": "2027-03-10"}})
    assert c.patch(f"/api/items/{b['id']}", json={"values": {k["dependency"]: [a["id"]]}}).status_code == 200
    cc = add(g2, "C")
    assert c.patch(f"/api/items/{cc['id']}", json={"values": {k["dependency"]: [a["id"]]}}).status_code == 200
    c.patch(f"/api/boards/{bid}", json={
        "description": "Desc", "sponsor": "Achats", "priority": "high", "budget": 1000, "spent": 400,
        "start_date": "2027-02-15", "end_date": "2027-04-30", "phase": "execution",
    })
    return {"g1": g1, "g2": g2, "a": a, "a1": a1, "b": b, "c": cc, "k": k}


def _board(c, bid):
    return c.get(f"/api/boards/{bid}").json()


def _by_name(board):
    return {i["name"]: i for i in board["items"]}


# ─── Duplication d'un groupe ───────────────────────────────────────────────


def test_dupliquer_un_groupe_avec_les_valeurs(make_user, login):
    """Spec : DUP-01, DUP-02, DUP-03, DUP-04, DUP-05"""
    c, ws, board, users = setup_board(make_user, login)
    d = fill(c, board, users)
    m = login("member@ex.fr")
    r = m.post(f"/api/groups/{d['g1']['id']}/duplicate", json={"with_values": True})
    assert r.status_code == 201, r.text
    new = r.json()
    assert new["title"] == f"{d['g1']['title']} (copie)" and new["color"] == d["g1"]["color"]
    full = _board(c, board["id"])
    # DUP-02 : juste sous le groupe d'origine
    assert [g["id"] for g in full["groups"]] == [d["g1"]["id"], new["id"], d["g2"]["id"]]
    copies = [i for i in full["items"] if i["group_id"] == new["id"]]
    names = {i["name"]: i for i in copies}
    assert set(names) == {"A", "A1", "B"}
    k = d["k"]
    assert names["A"]["values"] == d["a"]["values"]                      # DUP-03 / DUP-05 : mêmes dates
    assert names["A1"]["parent_id"] == names["A"]["id"]
    assert names["B"]["values"][k["dependency"]] == [names["A"]["id"]]   # DUP-04 : interne
    # DUP-04 : aucun élément hors du groupe ne dépend des copies
    c_item = next(i for i in full["items"] if i["id"] == d["c"]["id"])
    assert c_item["values"][k["dependency"]] == [d["a"]["id"]]


def test_dupliquer_un_groupe_sans_les_valeurs_et_dependance_externe(make_user, login):
    """Spec : DUP-04, DUP-06"""
    c, ws, board, users = setup_board(make_user, login)
    d = fill(c, board, users)
    k = d["k"]
    new = c.post(f"/api/groups/{d['g2']['id']}/duplicate", json={"with_values": False}).json()
    # dépendance vers un élément hors du groupe : conservée
    copy_c = next(i for i in _board(c, board["id"])["items"] if i["group_id"] == new["id"])
    assert copy_c["values"][k["dependency"]] == [d["a"]["id"]]
    new1 = c.post(f"/api/groups/{d['g1']['id']}/duplicate", json={"with_values": False}).json()
    copies = {i["name"]: i for i in _board(c, board["id"])["items"] if i["group_id"] == new1["id"]}
    # DUP-06 : statut, personne et charge consommée vidés ; dates et charge prévue gardées
    assert copies["A"]["values"] == {
        k["timeline"]: {"start": "2027-03-01", "end": "2027-03-05"}, k["load_planned"]: 3,
    }
    assert k["status"] not in copies["A1"]["values"]


def test_lecteur_ne_peut_ni_dupliquer_ni_enregistrer(make_user, login):
    """Spec : MOD-40, DUP-01, DUP-10, MOD-01"""
    c, ws, board, users = setup_board(make_user, login)
    v = login("viewer@ex.fr")
    gid = board["groups"][0]["id"]
    assert v.post(f"/api/groups/{gid}/duplicate", json={}).status_code == 403
    assert v.post(f"/api/groups/{gid}/template", json={"name": "X"}).status_code == 403
    assert v.post(f"/api/boards/{board['id']}/template", json={"name": "X"}).status_code == 403
    assert v.post(f"/api/boards/{board['id']}/duplicate", json={"name": "X", "workspace_id": ws["id"]}).status_code == 403
    assert login("outsider@ex.fr").post(f"/api/groups/{gid}/duplicate", json={}).status_code == 404


# ─── Duplication d'un projet ───────────────────────────────────────────────


def test_dupliquer_un_projet(make_user, login, db):
    """Spec : DUP-10, DUP-11, DUP-12, DUP-13, DUP-14, DUP-30"""
    c, ws, board, users = setup_board(make_user, login)
    d = fill(c, board, users)
    m = login("member@ex.fr")
    r = m.post(f"/api/boards/{board['id']}/duplicate", json={
        "name": "ERP (copie)", "workspace_id": ws["id"], "portfolio_id": board["_portfolio_id"],
    })
    assert r.status_code == 403, r.text  # le membre n'est pas contributeur du portefeuille
    r = m.post(f"/api/boards/{board['id']}/duplicate", json={"name": "ERP (copie)", "workspace_id": ws["id"]})
    assert r.status_code == 201, r.text
    copy = _board(m, r.json()["id"])
    src = _board(c, board["id"])
    assert [(x["title"], x["type"], x["width"]) for x in copy["columns"]] == \
        [(x["title"], x["type"], x["width"]) for x in src["columns"]]
    assert [g["title"] for g in copy["groups"]] == [g["title"] for g in src["groups"]]
    items = _by_name(copy)
    col_map = {str(a["id"]): str(b["id"]) for a, b in zip(src["columns"], copy["columns"], strict=True)}
    k2 = {role: col_map[key] for role, key in d["k"].items()}
    assert items["A"]["values"][k2["person"]] == users["member"].id
    assert items["A"]["values"][k2["load_spent"]] == 1
    assert items["B"]["values"][k2["dependency"]] == [items["A"]["id"]]
    assert items["C"]["values"][k2["dependency"]] == [items["A"]["id"]]
    assert items["A1"]["parent_id"] == items["A"]["id"]
    # DUP-13, DUP-14
    assert (copy["description"], copy["sponsor"], copy["priority"], copy["budget"]) == ("Desc", "Achats", "high", 1000)
    assert (copy["start_date"], copy["end_date"]) == ("2027-02-15", "2027-04-30")
    assert copy["spent"] is None and copy["portfolio_id"] is None and copy["criticality"] is None
    assert copy["manager_id"] == users["member"].id and copy["phase"] == "idea"
    log = db.scalar(select(AuditLog).where(AuditLog.entity == "board", AuditLog.action == "duplicate"))
    assert log.details["source_board_id"] == board["id"]


def test_dupliquer_vers_un_autre_espace_vide_les_personnes(make_user, login):
    """Spec : DUP-11, DUP-15, DUP-06"""
    c, ws, board, users = setup_board(make_user, login)
    fill(c, board, users)
    other = c.post("/api/workspaces", json={"name": "Autre"}).json()
    r = c.post(f"/api/boards/{board['id']}/duplicate", json={
        "name": "Copie", "workspace_id": other["id"], "portfolio_id": board["_portfolio_id"],
    })
    assert r.status_code == 201, r.text
    copy = _board(c, r.json()["id"])
    assert copy["workspace_id"] == other["id"]
    assert copy["portfolio_id"] == board["_portfolio_id"] and copy["portfolio_status"] == "approved"
    person = next(str(x["id"]) for x in copy["columns"] if x["type"] == "person")
    assert person not in _by_name(copy)["A"]["values"]  # le membre n'est pas dans l'autre espace
    # un espace où l'on n'est pas membre est refusé
    r = login("member@ex.fr").post(f"/api/boards/{board['id']}/duplicate", json={"name": "X", "workspace_id": other["id"]})
    assert r.status_code == 404


# ─── Modèles ────────────────────────────────────────────────────────────────


def test_modele_de_projet_et_creation(make_user, login):
    """Spec : MOD-01, MOD-02, MOD-03, MOD-05, MOD-07, MOD-08, MOD-09, MOD-30, MOD-31, MOD-33"""
    c, ws, board, users = setup_board(make_user, login)
    d = fill(c, board, users)
    m = login("member@ex.fr")
    r = m.post(f"/api/boards/{board['id']}/template", json={"name": "Projet ERP type", "description": "Modèle"})
    assert r.status_code == 201, r.text
    t = r.json()
    assert t["kind"] == "project" and t["portfolio_id"] is None and t["status"] is None
    # MOD-03 : personnel, invisible des autres
    assert [x["id"] for x in m.get("/api/templates?kind=project").json()["mine"]] == [t["id"]]
    assert c.get("/api/templates?kind=project").json()["mine"] == []
    # MOD-05 : modifier l'original ne change pas le modèle
    c.patch(f"/api/items/{d['a']['id']}", json={"name": "A renommée"})
    r = m.post(f"/api/workspaces/{ws['id']}/boards", json={
        "name": "Nouveau", "template_id": t["id"], "start_date": "2028-01-10",
    })
    assert r.status_code == 201, r.text
    new = _board(m, r.json()["id"])
    items = _by_name(new)
    assert set(items) == {"A", "A1", "B", "C"}
    k = {}
    for col in new["columns"]:
        k[col["settings"].get("role") or col["type"]] = str(col["id"])
    # MOD-08 : statut, personne, charge consommée vidés ; charge prévue gardée
    assert items["A"]["values"][k["load_planned"]] == 3
    assert not {k["status"], k["person"], k["load_spent"]} & set(items["A"]["values"])
    # MOD-09, MOD-31 : jour 0 = 15/02/2027 (début du projet) → 10/01/2028
    assert items["A"]["values"][k["timeline"]] == {"start": "2028-01-24", "end": "2028-01-28"}
    assert (new["start_date"], new["end_date"]) == ("2028-01-10", "2028-03-24")
    assert items["B"]["values"][k["dependency"]] == [items["A"]["id"]]
    assert items["A1"]["parent_id"] == items["A"]["id"]
    # MOD-07, MOD-33
    assert (new["description"], new["sponsor"], new["priority"], new["budget"]) == ("Desc", "Achats", "high", 1000)
    assert new["manager_id"] == users["member"].id and new["phase"] == "idea" and new["spent"] is None


def test_creation_depuis_un_modele_sans_dates(make_user, login):
    """Spec : MOD-31"""
    c, ws, board, users = setup_board(make_user, login)
    fill(c, board, users)
    t = c.post(f"/api/boards/{board['id']}/template", json={"name": "Type"}).json()
    r = c.post(f"/api/workspaces/{ws['id']}/boards", json={"name": "N", "template_id": t["id"], "keep_dates": False})
    new = _board(c, r.json()["id"])
    tl = next(str(x["id"]) for x in new["columns"] if x["type"] == "timeline")
    dep = next(str(x["id"]) for x in new["columns"] if x["type"] == "dependency")
    items = _by_name(new)
    assert all(tl not in i["values"] for i in new["items"])
    assert new["start_date"] is None and new["end_date"] is None
    assert items["B"]["values"][dep] == [items["A"]["id"]]  # dépendances tout de même créées


def test_modele_de_groupe_dans_un_autre_projet(make_user, login):
    """Spec : MOD-06, MOD-32"""
    c, ws, board, users = setup_board(make_user, login)
    d = fill(c, board, users)
    extra = c.post(f"/api/boards/{board['id']}/columns", json={"title": "Lot", "type": "text"}).json()
    c.patch(f"/api/items/{d['a']['id']}", json={"values": {str(extra["id"]): "Lot 1"}})
    t = c.post(f"/api/groups/{d['g1']['id']}/template", json={"name": "Phase type"}).json()
    assert t["kind"] == "group"
    other = c.post(f"/api/workspaces/{ws['id']}/boards", json={"name": "Autre"}).json()
    r = c.post(f"/api/boards/{other['id']}/groups/from-template", json={"template_id": t["id"], "start_date": "2027-06-01"})
    assert r.status_code == 201, r.text
    full = _board(c, other["id"])
    assert full["groups"][-1]["title"] == d["g1"]["title"]  # ajouté en bas
    lot = [x for x in full["columns"] if x["title"] == "Lot"]
    assert len(lot) == 1  # colonne absente : ajoutée
    assert sum(1 for x in full["columns"] if x["type"] == "timeline") == 1  # colonne existante : reprise
    items = _by_name(full)
    assert items["A"]["values"][str(lot[0]["id"])] == "Lot 1"
    tl = next(str(x["id"]) for x in full["columns"] if x["type"] == "timeline")
    assert items["A"]["values"][tl] == {"start": "2027-06-01", "end": "2027-06-05"}
    assert items["B"]["values"][tl] == {"start": "2027-06-06", "end": "2027-06-10"}
    # un modèle de groupe ne sert pas à créer un projet, et inversement
    assert c.post(f"/api/workspaces/{ws['id']}/boards", json={"name": "X", "template_id": t["id"]}).status_code == 404


def test_proposition_au_portefeuille(make_user, login, db):
    """Spec : MOD-04, MOD-20, MOD-21, MOD-22, MOD-23, MOD-25, MOD-42, MOD-50"""
    c, ws, board, users = setup_board(make_user, login)
    pf = board["_portfolio_id"]
    c.put(f"/api/portfolios/{pf}/members", json={"user_id": users["member"].id, "role": "contributor"})
    c.put(f"/api/portfolios/{pf}/members", json={"user_id": users["viewer"].id, "role": "viewer"})
    m = login("member@ex.fr")
    r = m.post(f"/api/boards/{board['id']}/template", json={"name": "Type", "portfolio_id": pf})
    assert r.status_code == 201, r.text
    personal = r.json()
    mine = m.get("/api/templates/mine").json()
    assert [t["id"] for t in mine["templates"]] == [personal["id"]]
    proposal = mine["proposals"][0]
    assert proposal["status"] == "pending" and proposal["portfolio_id"] == pf
    v = login("viewer@ex.fr")
    assert v.get(f"/api/portfolios/{pf}/templates").json() == []          # en attente : gestionnaires seuls
    assert [t["id"] for t in c.get(f"/api/portfolios/{pf}/templates").json()] == [proposal["id"]]
    # refus avec motif, puis nouvelle proposition (MOD-25)
    assert m.post(f"/api/templates/{proposal['id']}/decision", json={"approve": True}).status_code == 403
    r = c.post(f"/api/templates/{proposal['id']}/decision", json={"approve": False, "note": "Trop spécifique"})
    assert r.json()["status"] == "rejected"
    assert m.get("/api/templates/mine").json()["proposals"][0]["note"] == "Trop spécifique"
    again = m.post(f"/api/templates/{personal['id']}/propose", json={"portfolio_id": pf})
    assert again.status_code == 201, again.text
    assert m.post(f"/api/templates/{personal['id']}/propose", json={"portfolio_id": pf}).status_code == 400
    c.post(f"/api/templates/{again.json()['id']}/decision", json={"approve": True})
    # MOD-22 : visible et utilisable par tous les membres du portefeuille, lecteurs compris
    catalog = v.get("/api/templates?kind=project").json()
    assert catalog["portfolios"][0]["templates"][0]["id"] == again.json()["id"]
    other_ws = v.post("/api/workspaces", json={"name": "Espace de Vera"}).json()
    r = v.post(f"/api/workspaces/{other_ws['id']}/boards", json={"name": "Depuis modèle", "template_id": again.json()["id"]})
    assert r.status_code == 201, r.text  # MOD-40 : lecteur ailleurs, membre ici
    # MOD-23 : l'auteur contributeur ne peut plus le modifier ; un gestionnaire si
    assert m.patch(f"/api/templates/{again.json()['id']}", json={"name": "Autre"}).status_code == 403
    assert c.patch(f"/api/templates/{again.json()['id']}", json={"name": "Officiel"}).json()["name"] == "Officiel"
    assert m.delete(f"/api/templates/{again.json()['id']}").status_code == 403
    # le modèle personnel reste indépendant (MOD-20)
    assert m.get("/api/templates/mine").json()["templates"][0]["name"] == "Type"
    actions = {(log.entity, log.action) for log in db.scalars(select(AuditLog))}
    assert {("template", "create"), ("template", "propose"), ("template", "decision"), ("template", "update")} <= actions


def test_proposition_par_un_gestionnaire_et_droits(make_user, login):
    """Spec : MOD-04, MOD-21, MOD-03"""
    c, ws, board, users = setup_board(make_user, login)
    pf = board["_portfolio_id"]
    t = c.post(f"/api/boards/{board['id']}/template", json={"name": "Type", "portfolio_id": pf}).json()
    proposal = c.get("/api/templates/mine").json()["proposals"][0]
    assert proposal["status"] == "approved"  # gestionnaire : approuvé directement
    # un non-contributeur ne peut pas proposer
    m = login("member@ex.fr")
    r = m.post(f"/api/boards/{board['id']}/template", json={"name": "X", "portfolio_id": pf})
    assert r.status_code == 403
    # le modèle personnel d'un autre est introuvable
    assert m.patch(f"/api/templates/{t['id']}", json={"name": "Pirate"}).status_code == 404
    assert m.post(f"/api/workspaces/{ws['id']}/boards", json={"name": "X", "template_id": t["id"]}).status_code == 404


def test_gestion_des_modeles_personnels(make_user, login):
    """Spec : MOD-41, MOD-24"""
    c, ws, board, users = setup_board(make_user, login)
    t = c.post(f"/api/groups/{board['groups'][0]['id']}/template", json={"name": "G"}).json()
    r = c.patch(f"/api/templates/{t['id']}", json={"name": "Groupe type", "description": "Pour les lots"})
    assert (r.json()["name"], r.json()["description"]) == ("Groupe type", "Pour les lots")
    assert c.delete(f"/api/templates/{t['id']}").status_code == 204
    assert c.get("/api/templates/mine").json()["templates"] == []


def test_supprimer_le_portefeuille_supprime_ses_modeles(make_user, login):
    """Spec : MOD-26"""
    c, ws, board, users = setup_board(make_user, login)
    pf = board["_portfolio_id"]
    c.post(f"/api/boards/{board['id']}/template", json={"name": "Type", "portfolio_id": pf})
    assert login("admin@ex.fr").delete(f"/api/portfolios/{pf}").status_code == 204
    mine = c.get("/api/templates/mine").json()
    assert mine["proposals"] == [] and len(mine["templates"]) == 1
