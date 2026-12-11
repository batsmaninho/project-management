"""Règles des colonnes typées : réglages par défaut et validation des valeurs."""

from datetime import date
from typing import Any

DEFAULT_STATUS_LABELS = [
    {"id": "todo", "label": "À faire", "color": "#c4c4c4"},
    {"id": "doing", "label": "En cours", "color": "#fdab3d"},
    {"id": "stuck", "label": "Bloqué", "color": "#e2445c"},
    {"id": "done", "label": "Terminé", "color": "#00c875", "done": True},
]


def done_label_ids(settings: dict) -> set[str]:
    """Étiquettes de statut qui comptent comme « terminé » pour l'avancement."""
    return {label["id"] for label in settings.get("labels", []) if label.get("done")}


class InvalidValue(ValueError):
    pass


def default_settings(column_type: str) -> dict:
    if column_type == "status":
        return {"labels": [dict(label) for label in DEFAULT_STATUS_LABELS]}
    return {}


def normalize_value(
    column_type: str, settings: dict, value: Any, member_ids: set[int]
) -> Any:
    """Contrôle une valeur pour une colonne et la renvoie sous sa forme stockée."""
    if column_type == "text":
        if not isinstance(value, str) or len(value) > 2000:
            raise InvalidValue("Texte attendu (2 000 caractères maximum)")
        return value
    if column_type == "number":
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise InvalidValue("Nombre attendu")
        return value
    if column_type == "date":
        try:
            return date.fromisoformat(value).isoformat()
        except (TypeError, ValueError):
            raise InvalidValue("Date attendue au format AAAA-MM-JJ") from None
    if column_type == "status":
        ids = {label["id"] for label in settings.get("labels", [])}
        if value not in ids:
            raise InvalidValue("Statut inconnu pour cette colonne")
        return value
    if column_type == "person":
        if isinstance(value, bool) or not isinstance(value, int) or value not in member_ids:
            raise InvalidValue("La personne doit être membre de l'espace")
        return value
    raise InvalidValue("Type de colonne inconnu")
