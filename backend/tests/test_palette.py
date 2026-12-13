"""Spec 010, identité visuelle : couleurs par défaut (UI-81) et conversion des couleurs existantes (UI-86)."""

import importlib.util
from pathlib import Path

from app.core.models import BoardColumn, Group, Template
from tests.test_boards import setup_board

MIGRATION = Path(__file__).resolve().parent.parent / "alembic" / "versions" / "0005_nouvelle_palette.py"


def _migration():
    spec = importlib.util.spec_from_file_location("migration_0005", MIGRATION)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_couleur_par_defaut_des_groupes(make_user, login):
    """Spec : UI-81"""
    c, ws, board, users = setup_board(make_user, login)
    # Le premier groupe d'un nouveau projet, et un groupe créé sans couleur choisie : pétrole
    assert board["groups"][0]["color"] == "#1d6f8a"
    g = c.post(f"/api/boards/{board['id']}/groups", json={"title": "Recette"})
    assert g.status_code == 201, g.text
    assert g.json()["color"] == "#1d6f8a"


def test_migration_convertit_les_anciennes_couleurs(make_user, login, db):
    """Spec : UI-86"""
    c, ws, board, users = setup_board(make_user, login)
    bid = board["id"]
    # Un deuxième et un troisième groupe ; les couleurs sont ensuite posées comme avant la migration
    for titre in ("Paramétrage", "Perso"):
        assert c.post(f"/api/boards/{bid}/groups", json={"title": titre}).status_code == 201
    groupes = sorted(db.query(Group).filter(Group.board_id == bid).all(), key=lambda g: g.id)
    groupes[0].color = "#579bfc"  # ancien bleu par défaut
    groupes[1].color = "#A25DDC"  # ancien violet, écrit en majuscules
    groupes[2].color = "#123456"  # couleur choisie à la main : inchangée
    statut = next(col for col in db.query(BoardColumn).filter(BoardColumn.board_id == bid) if col.type == "status")
    statut.settings = {"labels": [
        {"id": "todo", "label": "À faire", "color": "#c4c4c4"},
        {"id": "doing", "label": "En cours", "color": "#FDAB3D"},  # en majuscules
        {"id": "stuck", "label": "Bloqué", "color": "#e2445c"},
        {"id": "done", "label": "Terminé", "color": "#00c875", "done": True},
        {"id": "x", "label": "Validé client", "color": "#037f4c"},
        {"id": "y", "label": "Urgent", "color": "#ff7575"},
        {"id": "z", "label": "Info", "color": "#66ccff"},
        {"id": "w", "label": "Perso", "color": "#abcdef"},
    ]}
    modele = Template(kind="group", name="Recette type", content={
        "columns": [{"key": "1", "title": "Statut", "type": "status",
                     "settings": {"labels": [{"id": "done", "label": "Terminé", "color": "#00c875", "done": True}]}}],
        "groups": [{"title": "Recette", "color": "#579bfc", "items": []},
                   {"title": "Autre", "color": "#123456", "items": []}],
    })
    db.add(modele)
    db.commit()

    _migration().convertir(db.connection())
    db.commit()
    db.expire_all()

    groupes = sorted(db.query(Group).filter(Group.board_id == bid).all(), key=lambda g: g.id)
    assert [g.color for g in groupes] == ["#1d6f8a", "#8e4a8c", "#123456"]  # pétrole, prune, inchangée
    statut = db.get(BoardColumn, statut.id)
    assert [(e["label"], e["color"]) for e in statut.settings["labels"]] == [
        ("À faire", "#64748b"),  # ardoise
        ("En cours", "#d97706"),  # ambre
        ("Bloqué", "#c2410c"),  # brique
        ("Terminé", "#3f8f5f"),  # sauge
        ("Validé client", "#3f8f5f"),  # vert foncé → sauge
        ("Urgent", "#c2410c"),  # rouge clair → brique
        ("Info", "#4f5bd5"),  # bleu clair → indigo
        ("Perso", "#abcdef"),  # hors de l'ancienne palette : inchangée
    ]
    assert statut.settings["labels"][3]["done"] is True  # le reste de l'étiquette est conservé
    modele = db.get(Template, modele.id)
    assert [g["color"] for g in modele.content["groups"]] == ["#1d6f8a", "#123456"]
    assert modele.content["columns"][0]["settings"]["labels"][0]["color"] == "#3f8f5f"
    # Le contenu de l'API reflète la conversion
    full = c.get(f"/api/boards/{bid}").json()
    assert [g["color"] for g in full["groups"]] == ["#1d6f8a", "#8e4a8c", "#123456"]
