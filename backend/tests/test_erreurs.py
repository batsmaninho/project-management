"""Spec 010 : messages d'erreur de validation en français (UI-07)."""

from tests.test_boards import setup_board


def test_mot_de_passe_trop_court_message_francais(make_user, login):
    """Spec : UI-07 — l'administrateur réinitialise un mot de passe avec 9 caractères."""
    make_user("admin@ex.fr", superadmin=True)
    user = make_user("user@ex.fr")
    r = login("admin@ex.fr").patch(f"/api/admin/users/{user.id}", json={"password": "123456789"})
    assert r.status_code == 422
    assert r.json()["detail"] == "Mot de passe : 10 caractères minimum"


def test_plusieurs_champs_refuses_separes_par_virgules(make_user, login):
    """Spec : UI-07 — nom trop long et e-mail mal formé à la création d'un compte."""
    make_user("admin@ex.fr", superadmin=True)
    r = login("admin@ex.fr").post(
        "/api/admin/users", json={"email": "pas-un-email", "name": "N" * 256, "password": "motdepasse-ok"}
    )
    assert r.status_code == 422
    assert r.json()["detail"] == "E-mail : adresse invalide, Nom : 255 caractères maximum"


def test_bornes_et_champ_obligatoire(make_user, login):
    """Spec : UI-07 — criticité hors bornes, nom vide, budget négatif, date mal écrite."""
    c, ws, board, users = setup_board(make_user, login)
    assessment = f"/api/boards/{board['id']}/assessment"
    assert c.patch(assessment, json={"criticality": 6}).json()["detail"] == "Criticité : valeur entre 1 et 5"
    url = f"/api/boards/{board['id']}"
    assert c.patch(url, json={"name": ""}).json()["detail"] == "Nom : obligatoire"
    assert c.patch(url, json={"budget": -5}).json()["detail"] == "Budget prévu : valeur positive ou nulle"
    assert c.patch(url, json={"start_date": "01/03/2027"}).json()["detail"] == "Début : date invalide (AAAA-MM-JJ)"


def test_champ_inconnu_et_message_deja_francais(make_user, login):
    """Spec : UI-07 — un paramètre sans nom français donne « Saisie invalide » ;
    un message propre à l'application, déjà en français, est gardé tel quel."""
    c, ws, board, users = setup_board(make_user, login)
    r = login("admin@ex.fr").get("/api/admin/audit", params={"limit": 501})
    assert r.status_code == 422
    assert r.json()["detail"] == "Saisie invalide"
    r = c.patch(f"/api/workspaces/{ws['id']}", json={"name": "   "})
    assert r.json()["detail"] == "Le nom de l'espace ne peut pas être vide"
