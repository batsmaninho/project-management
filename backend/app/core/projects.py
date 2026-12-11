"""Règles métier des projets : météo affichée et indicateurs calculés (spec 004)."""

from datetime import date

from app.core.columns import done_label_ids
from app.core.models import Board

# axe -> (champ du chef de projet, champ de surcharge du portefeuille)
WEATHER_AXES = {
    "global": ("health", "override_health"),
    "cost": ("health_cost", "override_cost"),
    "time": ("health_time", "override_time"),
    "resources": ("health_resources", "override_resources"),
}


def weather(board: Board) -> dict:
    """PORT-08 : la surcharge du gestionnaire l'emporte sur l'avis du chef de projet."""
    result = {}
    for axis, (own, override) in WEATHER_AXES.items():
        project_value = getattr(board, own)
        override_value = getattr(board, override)
        result[axis] = {
            "project": project_value,
            "override": override_value,
            "shown": override_value or project_value,
        }
    return result


def portfolio_info(board: Board) -> dict:
    return {
        "portfolio_id": board.portfolio_id,
        "portfolio_name": board.portfolio.name if board.portfolio else None,
        "portfolio_status": board.portfolio_status,
        "portfolio_note": board.portfolio_note,
        "criticality": board.criticality,
        "override_comment": board.override_comment,
        "weather": weather(board),
    }


def project_indicators(board: Board, today: date) -> dict:
    """PORT-10 à PORT-12."""
    status_col = next((c for c in board.columns if c.type == "status"), None)
    date_cols = [str(c.id) for c in board.columns if c.type == "date"]
    done_ids = done_label_ids(status_col.settings) if status_col else set()
    key = str(status_col.id) if status_col else None
    total = len(board.items)
    done = overdue = 0
    for item in board.items:
        is_done = key is not None and item.values.get(key) in done_ids
        done += is_done
        if not is_done and any(
            (v := item.values.get(k)) and v < today.isoformat() for k in date_cols
        ):
            overdue += 1
    finished = board.phase == "done"
    return {
        "items_total": total,
        "items_done": done,
        "items_overdue": overdue,
        "progress": 1.0 if finished and total == 0 else (done / total if total else 0.0),
        "late": bool(board.end_date and board.end_date < today and not finished),
    }
