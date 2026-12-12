"""Règles métier des projets : météo affichée et indicateurs calculés (spec 004)."""

from datetime import date

from app.core.columns import LOAD_ROLES, ROLE_LOAD_PLANNED, ROLE_LOAD_SPENT, done_label_ids
from app.core.models import Board, Item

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


def load_column_ids(board: Board) -> dict[str, str]:
    """{rôle de charge: identifiant de colonne} (CHG-01)."""
    return {
        c.settings["role"]: str(c.id)
        for c in board.columns
        if c.type == "number" and c.settings.get("role") in LOAD_ROLES
    }


def task_load(item: Item, children: list[Item], key: str) -> float:
    """CHG-10, CHG-11 : une tâche avec sous-éléments vaut la somme de leurs charges."""
    if children:
        return sum(float(c.values.get(key) or 0) for c in children)
    return float(item.values.get(key) or 0)


def load_totals(board: Board) -> dict:
    """CHG-20 : charge prévue, consommée et % consommé du projet."""
    cols = load_column_ids(board)
    children: dict[int, list[Item]] = {}
    for i in board.items:
        if i.parent_id is not None:
            children.setdefault(i.parent_id, []).append(i)
    tasks = [i for i in board.items if i.parent_id is None and not i.is_milestone]
    totals: dict[str, float | None] = {}
    for role, field in ((ROLE_LOAD_PLANNED, "load_planned"), (ROLE_LOAD_SPENT, "load_spent")):
        key = cols.get(role)
        totals[field] = round(sum(task_load(t, children.get(t.id, []), key) for t in tasks), 2) if key else 0.0
    planned, spent = totals["load_planned"], totals["load_spent"]
    totals["load_ratio"] = round(spent / planned, 4) if planned and spent is not None else None
    return totals


def project_indicators(board: Board, today: date) -> dict:
    """PORT-10 à PORT-12, SUB-06 (tâches seulement), DEP-05 (fin de chronologie), CHG-20."""
    status_col = next((c for c in board.columns if c.type == "status"), None)
    date_cols = [str(c.id) for c in board.columns if c.type == "date"]
    timeline_cols = [str(c.id) for c in board.columns if c.type == "timeline"]
    done_ids = done_label_ids(status_col.settings) if status_col else set()
    key = str(status_col.id) if status_col else None
    tasks = [i for i in board.items if i.parent_id is None]
    total = len(tasks)
    done = overdue = 0
    for item in tasks:
        is_done = key is not None and item.values.get(key) in done_ids
        done += is_done
        dates = [item.values.get(k) for k in date_cols]
        dates += [(item.values.get(k) or {}).get("end") for k in timeline_cols]
        if not is_done and any(v and v < today.isoformat() for v in dates):
            overdue += 1
    finished = board.phase == "done"
    return {
        "items_total": total,
        "items_done": done,
        "items_overdue": overdue,
        "progress": 1.0 if finished and total == 0 else (done / total if total else 0.0),
        "late": bool(board.end_date and board.end_date < today and not finished),
        **load_totals(board),
    }
