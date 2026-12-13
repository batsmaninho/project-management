"""Planning : chronologie, dépendances fin → début et report automatique (spec 013)."""

import hashlib
import json
from datetime import date, timedelta
from typing import Any

from app.core.models import Board, BoardColumn, Item


def timeline_column(board: Board) -> BoardColumn | None:
    """La chronologie de référence du planning est la première colonne « Chronologie »."""
    return next((c for c in board.columns if c.type == "timeline"), None)


def dependency_column(board: Board) -> BoardColumn | None:
    return next((c for c in board.columns if c.type == "dependency"), None)


def _dates(values: dict, tl_key: str | None) -> tuple[date, date] | None:
    v = values.get(tl_key) if tl_key else None
    if not v:
        return None
    return date.fromisoformat(v["start"]), date.fromisoformat(v["end"])


def planning_version(board: Board) -> str:
    """Empreinte des dates et dépendances : détecte une modification concurrente (DEP-56)."""
    tl, dep = timeline_column(board), dependency_column(board)
    data = sorted(
        (i.id, i.values.get(str(tl.id)) if tl else None, i.values.get(str(dep.id)) if dep else None)
        for i in board.items
    )
    return hashlib.sha256(json.dumps(data, sort_keys=True, default=str).encode()).hexdigest()[:16]


def has_cycle(deps: dict[int, list[int]]) -> bool:
    """DEP-23 : une boucle de dépendances est refusée."""
    state: dict[int, int] = {}  # 1 = en cours, 2 = terminé

    def visit(n: int) -> bool:
        if state.get(n) == 1:
            return True
        if state.get(n) == 2:
            return False
        state[n] = 1
        if any(visit(m) for m in deps.get(n, [])):
            return True
        state[n] = 2
        return False

    return any(visit(n) for n in list(deps))


def required_start(item_id: int, values_by_id: dict[int, dict], tl_key: str, dep_key: str) -> date | None:
    """DEP-21 : au plus tôt le lendemain de la fin la plus tardive des prédécesseurs datés."""
    ends = [
        d[1]
        for y in values_by_id.get(item_id, {}).get(dep_key, []) or []
        if (d := _dates(values_by_id.get(y, {}), tl_key))
    ]
    return max(ends) + timedelta(days=1) if ends else None


def propagate(board: Board, values_by_id: dict[int, dict]) -> dict[int, int]:
    """DEP-24, DEP-25, DEP-26 : décale vers l'avant, en cascade, les éléments qui
    commenceraient avant la fin de leurs prédécesseurs. Modifie values_by_id et renvoie
    {id: décalage en jours}."""
    tl, dep = timeline_column(board), dependency_column(board)
    if tl is None or dep is None:
        return {}
    tl_key, dep_key = str(tl.id), str(dep.id)
    tasks = [i.id for i in board.items if i.parent_id is None]
    deps = {t: [y for y in values_by_id.get(t, {}).get(dep_key, []) or [] if y in values_by_id] for t in tasks}
    # Ordre topologique (pas de boucle, DEP-23)
    order: list[int] = []
    seen: set[int] = set()

    def visit(n: int) -> None:
        if n in seen:
            return
        seen.add(n)
        for m in deps.get(n, []):
            visit(m)
        order.append(n)

    for t in tasks:
        visit(t)
    shifts: dict[int, int] = {}
    for x in order:
        own = _dates(values_by_id.get(x, {}), tl_key)
        need = required_start(x, values_by_id, tl_key, dep_key)
        if own is None or need is None or own[0] >= need:
            continue
        delta = need - own[0]
        values_by_id[x] = {
            **values_by_id[x],
            tl_key: {"start": (own[0] + delta).isoformat(), "end": (own[1] + delta).isoformat()},
        }
        shifts[x] = shifts.get(x, 0) + delta.days
    return shifts


def planning_end(board: Board, values_by_id: dict[int, dict]) -> str | None:
    """DEP-54 : fin du planning = dernière date de fin des éléments."""
    tl = timeline_column(board)
    if tl is None:
        return None
    ends = [d[1] for v in values_by_id.values() if (d := _dates(v, str(tl.id)))]
    return max(ends).isoformat() if ends else None


def impact(board: Board, item: Item, before: dict[int, dict], after: dict[int, dict], shifts: dict[int, int]) -> dict:
    """Contenu de la fenêtre « Impact sur le planning » (DEP-50 à DEP-54)."""
    tl = timeline_column(board)
    if tl is None:  # l'appelant ne calcule l'impact que s'il y a une chronologie
        raise ValueError("Impact sur le planning impossible sans colonne « Chronologie »")
    tl_key = str(tl.id)
    by_id = {i.id: i for i in board.items}
    rows: list[dict[str, Any]] = []
    for item_id, delta in shifts.items():
        i = by_id[item_id]
        rows.append({
            "item_id": i.id,
            "name": i.name,
            "is_milestone": i.is_milestone,
            "old": before[i.id].get(tl_key),
            "new": after[i.id].get(tl_key),
            "delta_days": delta,
        })
    rows.sort(key=lambda r: (not r["is_milestone"], r["new"]["start"]))
    return {
        "item_id": item.id,
        "item_name": item.name,
        "old": before[item.id].get(tl_key),
        "new": after[item.id].get(tl_key),
        "shifts": rows,
        "planning_end_before": planning_end(board, before),
        "planning_end_after": planning_end(board, after),
        "project_end_date": board.end_date.isoformat() if board.end_date else None,
        "planning_version": planning_version(board),
    }
