"""Duplication et modèles de groupes et de projets (spec 015).

- Duplication (DUP-*) : copie directe des objets, valeurs comprises.
- Modèle (MOD-*) : « photographie » JSON indépendante de l'original (MOD-05), avec des dates
  relatives au plus petit jour (« jour 0 », MOD-09), puis création depuis cette photographie.
"""

import copy
from datetime import date, timedelta
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.columns import ROLE_LOAD_SPENT
from app.core.models import Board, BoardColumn, Group, Item, User


def is_cleared(column: BoardColumn | dict) -> bool:
    """DUP-06, MOD-08 : statut, responsables et charge consommée sont vidés."""
    ctype = column["type"] if isinstance(column, dict) else column.type
    settings = column["settings"] if isinstance(column, dict) else column.settings
    return ctype in ("status", "person") or (settings or {}).get("role") == ROLE_LOAD_SPENT


def _ordered(items: list[Item]) -> list[Item]:
    """Tâches dans l'ordre, chacune suivie de ses sous-éléments."""
    tasks = sorted((i for i in items if i.parent_id is None), key=lambda i: (i.position, i.id))
    ids = {i.id for i in items}
    result = []
    for task in tasks:
        result.append(task)
        result += sorted(
            (i for i in items if i.parent_id == task.id and i.parent_id in ids), key=lambda i: (i.position, i.id)
        )
    return result


# ─── Duplication ────────────────────────────────────────────────────────────


def copy_items(
    db: Session,
    user: User,
    items: list[Item],
    board: Board,
    columns: dict[int, BoardColumn],
    col_map: dict[int, int],
    group_map: dict[int, int],
    *,
    with_values: bool,
    keep_external_deps: bool,
    member_ids: set[int] | None = None,
) -> dict[int, Item]:
    """Copie des éléments (et sous-éléments) vers `board`.

    `columns` : colonnes d'origine par identifiant ; `col_map` / `group_map` : correspondance
    ancien identifiant → nouveau. Les dépendances internes sont reportées sur les copies (DUP-04) ;
    celles vers l'extérieur sont gardées seulement si `keep_external_deps`.
    `member_ids` : si fourni, les personnes hors de cette liste sont vidées (DUP-15).
    """
    copies: dict[int, Item] = {}
    deps: dict[int, tuple[str, list[int]]] = {}
    for old in _ordered(items):
        values: dict[str, Any] = {}
        for key, value in old.values.items():
            column = columns.get(int(key))
            if column is None or column.id not in col_map:
                continue
            if not with_values and is_cleared(column):
                continue
            if column.type == "person" and member_ids is not None and value not in member_ids:
                continue
            if column.type == "dependency":
                deps[old.id] = (str(col_map[column.id]), list(value))
                continue
            values[str(col_map[column.id])] = copy.deepcopy(value)
        new = Item(
            board_id=board.id,
            group_id=group_map[old.group_id],
            parent_id=copies[old.parent_id].id if old.parent_id is not None else None,
            is_milestone=old.is_milestone,
            name=old.name,
            values=values,
            position=old.position,
            created_by_id=user.id,
        )
        db.add(new)
        db.flush()
        copies[old.id] = new
    for old_id, (key, targets) in deps.items():
        mapped = [copies[t].id if t in copies else t for t in targets if t in copies or keep_external_deps]
        if mapped:
            copies[old_id].values = {**copies[old_id].values, key: sorted(set(mapped))}
    return copies


def duplicate_group(db: Session, user: User, board: Board, group: Group, with_values: bool) -> Group:
    """DUP-01 à DUP-06 : copie insérée juste sous le groupe d'origine."""
    following = [g.position for g in board.groups if g.position > group.position]
    position = (group.position + min(following)) / 2 if following else group.position + 1
    new = Group(board_id=board.id, title=f"{group.title} (copie)"[:255], color=group.color, position=position)
    db.add(new)
    db.flush()
    columns = {c.id: c for c in board.columns}
    copy_items(
        db, user, [i for i in board.items if i.group_id == group.id], board, columns,
        {c.id: c.id for c in board.columns}, {group.id: new.id},
        with_values=with_values, keep_external_deps=True,
    )
    return new


def duplicate_board(
    db: Session, user: User, source: Board, target: Board, with_values: bool, member_ids: set[int]
) -> None:
    """DUP-12 à DUP-15 : copie des colonnes, groupes, éléments et d'une partie de la fiche."""
    col_map: dict[int, int] = {}
    for c in source.columns:
        new_col = BoardColumn(
            board_id=target.id, title=c.title, type=c.type, settings=copy.deepcopy(c.settings),
            position=c.position, width=c.width,
        )
        db.add(new_col)
        db.flush()
        col_map[c.id] = new_col.id
    group_map: dict[int, int] = {}
    for g in source.groups:
        new_group = Group(board_id=target.id, title=g.title, color=g.color, position=g.position)
        db.add(new_group)
        db.flush()
        group_map[g.id] = new_group.id
    copy_items(
        db, user, list(source.items), target, {c.id: c for c in source.columns}, col_map, group_map,
        with_values=with_values, keep_external_deps=False, member_ids=member_ids,
    )
    # DUP-13 : fiche projet (sans budget consommé, météo, criticité ni portefeuille)
    for field in ("description", "sponsor", "priority", "start_date", "end_date", "budget"):
        setattr(target, field, getattr(source, field))


# ─── Photographie (modèles) ────────────────────────────────────────────────


def _dates_of(column_type: str, value: Any) -> list[str]:
    if column_type == "date" and isinstance(value, str):
        return [value]
    if column_type == "timeline" and isinstance(value, dict):
        return [value["start"], value["end"]]
    return []


def snapshot(board: Board, groups: list[Group], with_project: bool) -> dict:
    """MOD-05 à MOD-09 : contenu d'un modèle de groupe (un groupe) ou de projet (tous)."""
    group_ids = {g.id for g in groups}
    items = [i for i in board.items if i.group_id in group_ids]
    columns = {c.id: c for c in board.columns}
    dates = [
        d for i in items for k, v in i.values.items()
        if int(k) in columns for d in _dates_of(columns[int(k)].type, v)
    ]
    if with_project:
        dates += [d.isoformat() for d in (board.start_date, board.end_date) if d]
    day0 = date.fromisoformat(min(dates)) if dates else None

    def offset(iso: str) -> int:
        return (date.fromisoformat(iso) - day0).days  # type: ignore[operator]

    item_ids = {i.id for i in items}
    used: set[int] = set()

    def encode(item: Item) -> dict:
        values: dict[str, Any] = {}
        deps: list[str] = []
        for key, value in item.values.items():
            column = columns.get(int(key))
            if column is None or is_cleared(column):  # MOD-08
                continue
            if column.type == "dependency":  # MOD-06 : seules les dépendances internes
                deps = [str(t) for t in value if t in item_ids]
                if deps:
                    used.add(column.id)
                continue
            if column.type == "date":
                value = offset(value)
            elif column.type == "timeline":
                value = {"start": offset(value["start"]), "end": offset(value["end"])}
            values[key] = value
            used.add(column.id)
        return {"key": str(item.id), "name": item.name, "is_milestone": item.is_milestone, "values": values, "deps": deps}

    ordered = _ordered(items)
    content_groups = []
    for g in sorted(groups, key=lambda g: g.position):
        tasks = []
        for item in ordered:
            if item.group_id != g.id:
                continue
            if item.parent_id is None:
                tasks.append({**encode(item), "subs": []})
            else:
                tasks[-1]["subs"].append(encode(item))
        content_groups.append({"title": g.title, "color": g.color, "items": tasks})
    kept = board.columns if with_project else [c for c in board.columns if c.id in used]
    content: dict[str, Any] = {
        "columns": [
            {"key": str(c.id), "title": c.title, "type": c.type, "settings": copy.deepcopy(c.settings), "width": c.width}
            for c in kept
        ],
        "groups": content_groups,
    }
    if with_project:  # MOD-07, MOD-09
        content["project"] = {
            "description": board.description, "sponsor": board.sponsor, "priority": board.priority,
            "budget": board.budget,
            "start": offset(board.start_date.isoformat()) if board.start_date else None,
            "end": offset(board.end_date.isoformat()) if board.end_date else None,
        }
    return content


# ─── Création depuis un modèle ─────────────────────────────────────────────


def _match_column(board: Board, spec: dict) -> BoardColumn | None:
    """MOD-32 : correspondance par titre et type (par rôle pour la charge, par type pour « Dépend de »)."""
    role = (spec.get("settings") or {}).get("role")
    for c in board.columns:
        if role and c.settings.get("role") == role:
            return c
    if spec["type"] == "dependency":
        return next((c for c in board.columns if c.type == "dependency"), None)
    return next((c for c in board.columns if c.type == spec["type"] and c.title == spec["title"]), None)


def _next_position(db: Session, model, **filters) -> float:
    stmt = select(func.max(model.position))
    for key, value in filters.items():
        stmt = stmt.where(getattr(model, key) == value)
    return (db.scalar(stmt) or 0) + 1


def apply_template(
    db: Session, user: User, board: Board, content: dict, *, new_board: bool, keep_dates: bool, start: date | None
) -> list[Group]:
    """Crée les colonnes manquantes, les groupes et les éléments d'un modèle dans `board`.

    MOD-31 : avec les dates, le jour 0 du modèle est placé à `start` ; sans, aucune date n'est créée.
    """
    col_map: dict[str, BoardColumn] = {}
    for spec in content.get("columns", []):
        existing = None if new_board else _match_column(board, spec)
        if existing is None:
            existing = BoardColumn(
                board_id=board.id, title=spec["title"], type=spec["type"],
                settings=copy.deepcopy(spec.get("settings") or {}), width=spec.get("width", 160),
                position=_next_position(db, BoardColumn, board_id=board.id),
            )
            db.add(existing)
            db.flush()
        elif spec["type"] == "status":  # MOD-32 : étiquettes manquantes
            labels = list(existing.settings.get("labels", []))
            known = {lab["id"] for lab in labels} | {lab["label"] for lab in labels}
            extra = [
                lab for lab in (spec.get("settings") or {}).get("labels", [])
                if lab["id"] not in known and lab["label"] not in known
            ]
            if extra:
                existing.settings = {**existing.settings, "labels": labels + copy.deepcopy(extra)}
        col_map[spec["key"]] = existing

    def at(offset: int) -> str:
        if start is None:  # MOD-31 : sans date de départ, aucune date n'est créée
            raise ValueError("Date de départ manquante pour placer les dates du modèle")
        return (start + timedelta(days=offset)).isoformat()

    def decode(values: dict) -> dict:
        result: dict[str, Any] = {}
        for key, value in values.items():
            column = col_map.get(key)
            if column is None:
                continue
            if column.type in ("date", "timeline"):
                if not keep_dates:
                    continue
                value = at(value) if column.type == "date" else {"start": at(value["start"]), "end": at(value["end"])}
            result[str(column.id)] = copy.deepcopy(value)
        return result

    dep_col = next((c for c in col_map.values() if c.type == "dependency"), None)
    created: dict[str, Item] = {}
    deps: list[tuple[Item, list[str]]] = []
    groups: list[Group] = []
    for gspec in content.get("groups", []):
        group = Group(
            board_id=board.id, title=gspec["title"], color=gspec["color"],
            position=_next_position(db, Group, board_id=board.id),
        )
        db.add(group)
        db.flush()
        groups.append(group)
        for position, task in enumerate(gspec.get("items", []), start=1):
            parent = None
            for sub_pos, spec in enumerate([task, *task.get("subs", [])]):
                item = Item(
                    board_id=board.id, group_id=group.id, parent_id=parent.id if parent else None,
                    is_milestone=spec.get("is_milestone", False), name=spec["name"], values=decode(spec.get("values", {})),
                    position=position if parent is None else sub_pos, created_by_id=user.id,
                )
                db.add(item)
                db.flush()
                created[spec["key"]] = item
                if spec.get("deps"):
                    deps.append((item, spec["deps"]))
                parent = parent or item
    if dep_col is not None:
        for item, keys in deps:
            ids = sorted({created[k].id for k in keys if k in created})
            if ids:
                item.values = {**item.values, str(dep_col.id): ids}
    if "project" in content and new_board:
        project = content["project"]
        board.description = project.get("description") or ""
        board.sponsor = project.get("sponsor") or ""
        board.priority = project.get("priority") or "medium"
        board.budget = project.get("budget")
        if keep_dates:
            board.start_date = date.fromisoformat(at(project["start"])) if project.get("start") is not None else None
            board.end_date = date.fromisoformat(at(project["end"])) if project.get("end") is not None else None
    return groups
