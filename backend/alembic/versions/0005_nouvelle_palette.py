"""nouvelle palette : couleurs existantes converties (UI-86)

Remplace, dans les groupes, les étiquettes de statut et les modèles, chaque couleur de l'ancienne
palette par son équivalent dans la nouvelle. Une couleur hors de l'ancienne palette n'est pas modifiée.

Revision ID: 0005
Revises: 0004
"""
from typing import Any, Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0005"
down_revision: Union[str, Sequence[str], None] = "0004"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# Valeurs figées ici (et non importées de app.core.palette) : une migration ne doit pas changer
# de sens si la palette évolue plus tard.
PETROLE, INDIGO, PRUNE, SAUGE = "#1d6f8a", "#4f5bd5", "#8e4a8c", "#3f8f5f"
AMBRE, BRIQUE, ARDOISE = "#d97706", "#c2410c", "#64748b"

CORRESPONDANCE = {
    "#579bfc": PETROLE,
    "#a25ddc": PRUNE,
    "#00c875": SAUGE,
    "#037f4c": SAUGE,
    "#fdab3d": AMBRE,
    "#e2445c": BRIQUE,
    "#ff7575": BRIQUE,
    "#c4c4c4": ARDOISE,
    "#66ccff": INDIGO,
}


def nouvelle_couleur(couleur: Any) -> Any:
    """Équivalent d'une couleur de l'ancienne palette ; toute autre valeur est rendue telle quelle."""
    if isinstance(couleur, str):
        return CORRESPONDANCE.get(couleur.strip().lower(), couleur)
    return couleur


def convertir_reglages(reglages: Any) -> Any:
    """Réglages d'une colonne : couleurs des étiquettes de statut."""
    if not isinstance(reglages, dict) or not isinstance(reglages.get("labels"), list):
        return reglages
    etiquettes = [
        {**e, "color": nouvelle_couleur(e.get("color"))} if isinstance(e, dict) and "color" in e else e
        for e in reglages["labels"]
    ]
    return {**reglages, "labels": etiquettes}


def convertir_modele(contenu: Any) -> Any:
    """Contenu d'un modèle : couleurs des groupes et des étiquettes de ses colonnes."""
    if not isinstance(contenu, dict):
        return contenu
    resultat = dict(contenu)
    if isinstance(contenu.get("groups"), list):
        resultat["groups"] = [
            {**g, "color": nouvelle_couleur(g.get("color"))} if isinstance(g, dict) and "color" in g else g
            for g in contenu["groups"]
        ]
    if isinstance(contenu.get("columns"), list):
        resultat["columns"] = [
            {**c, "settings": convertir_reglages(c.get("settings"))} if isinstance(c, dict) else c
            for c in contenu["columns"]
        ]
    return resultat


def convertir(conn: sa.Connection) -> None:
    groupes = sa.table("groups", sa.column("id", sa.Integer), sa.column("color", sa.String))
    colonnes = sa.table("board_columns", sa.column("id", sa.Integer), sa.column("settings", postgresql.JSONB))
    modeles = sa.table("templates", sa.column("id", sa.Integer), sa.column("content", postgresql.JSONB))

    for ancienne, nouvelle in CORRESPONDANCE.items():
        conn.execute(
            groupes.update().where(sa.func.lower(groupes.c.color) == ancienne).values(color=nouvelle)
        )
    for id_, reglages in conn.execute(sa.select(colonnes.c.id, colonnes.c.settings)).all():
        converti = convertir_reglages(reglages)
        if converti != reglages:
            conn.execute(colonnes.update().where(colonnes.c.id == id_).values(settings=converti))
    for id_, contenu in conn.execute(sa.select(modeles.c.id, modeles.c.content)).all():
        converti = convertir_modele(contenu)
        if converti != contenu:
            conn.execute(modeles.update().where(modeles.c.id == id_).values(content=converti))


def upgrade() -> None:
    convertir(op.get_bind())


def downgrade() -> None:
    # Sans retour : plusieurs anciennes couleurs ont le même équivalent (ex. deux verts → sauge).
    pass
