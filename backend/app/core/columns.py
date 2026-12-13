"""Règles des colonnes typées : réglages par défaut et validation des valeurs."""

from datetime import date
from decimal import Decimal
from typing import Any

from app.core.palette import AMBRE, ARDOISE, BRIQUE, SAUGE

# Rôles particuliers de colonnes (réglage « role ») : colonnes de charge (spec 012)
ROLE_LOAD_PLANNED = "load_planned"
ROLE_LOAD_SPENT = "load_spent"
LOAD_ROLES = (ROLE_LOAD_PLANNED, ROLE_LOAD_SPENT)

DEFAULT_STATUS_LABELS: list[dict[str, Any]] = [
    # UI-82
    {"id": "todo", "label": "À faire", "color": ARDOISE},
    {"id": "doing", "label": "En cours", "color": AMBRE},
    {"id": "stuck", "label": "Bloqué", "color": BRIQUE},
    {"id": "done", "label": "Terminé", "color": SAUGE, "done": True},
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
        if settings.get("role") in LOAD_ROLES:  # CHG-03
            exponent = Decimal(str(value)).as_tuple().exponent  # 'n', 'N', 'F' : NaN ou infini
            if value < 0 or not isinstance(exponent, int) or exponent < -2:
                raise InvalidValue("Charge en jours : nombre positif, deux décimales au plus")
        return value
    if column_type == "timeline":  # DEP-01
        if not isinstance(value, dict):
            raise InvalidValue("Dates de début et de fin attendues")
        try:
            start = date.fromisoformat(str(value["start"]))
            end = date.fromisoformat(str(value["end"]))
        except (KeyError, ValueError):
            raise InvalidValue("Dates de début et de fin attendues au format AAAA-MM-JJ") from None
        if start > end:
            raise InvalidValue("La date de début doit précéder la date de fin")
        return {"start": start.isoformat(), "end": end.isoformat()}
    if column_type == "dependency":  # DEP-20 (contrôles liés au tableau dans les routes)
        if not isinstance(value, list) or any(isinstance(v, bool) or not isinstance(v, int) for v in value):
            raise InvalidValue("Liste d'éléments attendue")
        return sorted(set(value))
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
