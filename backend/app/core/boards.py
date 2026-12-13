"""Création des projets et rangement de leurs éléments, partagés par les routes,
le premier démarrage et les données de démonstration."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.columns import default_settings
from app.core.models import Board, BoardColumn, Group
from app.core.palette import COULEUR_PAR_DEFAUT


def next_position(db: Session, model, **filters) -> float:
    """Position après le dernier objet de `model` qui correspond à `filters`."""
    stmt = select(func.max(model.position))
    for key, value in filters.items():
        stmt = stmt.where(getattr(model, key) == value)
    return (db.scalar(stmt) or 0) + 1


def new_board(db: Session, workspace_id: int, name: str, description: str = "", phase: str | None = None) -> Board:
    """Projet vide (sans colonnes ni groupes), placé en fin d'espace."""
    board = Board(
        workspace_id=workspace_id, name=name, description=description,
        position=next_position(db, Board, workspace_id=workspace_id),
    )
    if phase is not None:
        board.phase = phase
    db.add(board)
    db.flush()
    return board


def create_board_with_defaults(db: Session, workspace_id: int, name: str, description: str = "") -> Board:
    """Nouveau projet avec ses colonnes et son groupe par défaut."""
    board = Board(
        workspace_id=workspace_id, name=name, description=description,
        position=next_position(db, Board, workspace_id=workspace_id),
    )
    board.columns = [
        BoardColumn(title="Statut", type="status", settings=default_settings("status"), position=1),
        BoardColumn(title="Responsable", type="person", settings={}, position=2),
        # DEP-02 : chronologie (début / fin) à la place de l'échéance
        BoardColumn(title="Début → Fin", type="timeline", settings={}, position=3, width=200),
        # CHG-01 : charge en jours-homme
        BoardColumn(title="Charge prévue", type="number", settings={"role": "load_planned", "unit": "j"}, position=4, width=120),
        BoardColumn(title="Charge consommée", type="number", settings={"role": "load_spent", "unit": "j"}, position=5, width=140),
        BoardColumn(title="Dépend de", type="dependency", settings={}, position=6, width=180),  # DEP-20
    ]
    board.groups = [Group(title="Nouveau groupe", color=COULEUR_PAR_DEFAUT, position=1)]
    db.add(board)
    db.flush()
    return board
