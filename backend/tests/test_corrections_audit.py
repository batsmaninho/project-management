"""Corrections de l'audit du 12/12/2026 : S1 (EXP-03), S2 (AUTH-12), S3 (EXP-04)."""

from io import BytesIO

from fastapi.testclient import TestClient
from openpyxl import load_workbook

from app.core.security import PASSWORD_TOO_LONG
from app.main import app
from tests.conftest import PASSWORD
from tests.test_boards import setup_board

LONG_ASCII = "a" * 73          # 73 octets
LONG_ACCENTS = "é" * 40        # 40 caractères, 80 octets
MAX_OK = "b" * 72              # exactement 72 octets


def _export(c, board_id):
    r = c.get(f"/api/boards/{board_id}/export.xlsx")
    assert r.status_code == 200, r.text
    return load_workbook(BytesIO(r.content)).active


def test_export_neutralise_formules_dans_les_entetes(make_user, login):
    """Spec : EXP-03 (audit S1)"""
    c, ws, board, users = setup_board(make_user, login)
    for title in ('=HYPERLINK("http://x","clic")', "+1", "-1", "@SUM(A1)"):
        assert c.post(f"/api/boards/{board['id']}/columns", json={"title": title, "type": "text"}).status_code == 201
    sheet = _export(c, board["id"])
    header = [cell.value for cell in sheet[1]]
    assert "'=HYPERLINK(\"http://x\",\"clic\")" in header
    assert {"'+1", "'-1", "'@SUM(A1)"} <= set(header)
    assert all(cell.data_type != "f" for cell in sheet[1])


def test_export_nom_de_projet_avec_caracteres_interdits(make_user, login):
    """Spec : EXP-04 (audit S3)"""
    c, ws, board, users = setup_board(make_user, login)
    cases = {
        "Projet A/B": "Projet A-B",
        "Q1 : [prio] *urgent* ? \\": "Q1 - -prio- -urgent- - -",
        "Un nom de projet beaucoup trop long pour un onglet": "Un nom de projet beaucoup trop",
        "'Cité'": "Cité",
        "///": "---",
    }
    for name, title in cases.items():
        assert c.patch(f"/api/boards/{board['id']}", json={"name": name}).status_code == 200
        assert _export(c, board["id"]).title == title[:31]


def test_mot_de_passe_trop_long_refuse_a_la_creation(make_user, login):
    """Spec : AUTH-12 (audit S2)"""
    make_user("admin@ex.fr", superadmin=True)
    admin = login("admin@ex.fr")
    for i, pwd in enumerate((LONG_ASCII, LONG_ACCENTS)):
        r = admin.post("/api/admin/users", json={"email": f"u{i}@ex.fr", "name": "U", "password": pwd})
        assert r.status_code == 422, r.text
        assert r.json()["detail"][0]["msg"] == PASSWORD_TOO_LONG
    r = admin.post("/api/admin/users", json={"email": "ok@ex.fr", "name": "Ok", "password": MAX_OK})
    assert r.status_code == 201, r.text
    assert TestClient(app).post("/api/auth/login", json={"email": "ok@ex.fr", "password": MAX_OK}).status_code == 200


def test_mot_de_passe_trop_long_refuse_a_la_modification(make_user, login):
    """Spec : AUTH-12 (audit S2)"""
    make_user("admin@ex.fr", superadmin=True)
    user = make_user("user@ex.fr")
    r = login("admin@ex.fr").patch(f"/api/admin/users/{user.id}", json={"password": LONG_ACCENTS})
    assert r.status_code == 422
    assert "72 octets" in r.text


def test_connexion_avec_mot_de_passe_trop_long(make_user):
    """Spec : AUTH-12, AUTH-24 (audit S2) : même refus qu'un mauvais mot de passe, pas d'erreur 500"""
    make_user("user@ex.fr")
    client = TestClient(app)
    wrong = client.post("/api/auth/login", json={"email": "user@ex.fr", "password": "mauvais-mdp-x"})
    too_long = client.post("/api/auth/login", json={"email": "user@ex.fr", "password": LONG_ASCII})
    assert wrong.status_code == too_long.status_code == 401
    assert wrong.json() == too_long.json()
    ok = client.post("/api/auth/login", json={"email": "user@ex.fr", "password": PASSWORD})
    assert ok.status_code == 200
