"""UI-07 : messages d'erreur de validation en français.

FastAPI répond par défaut aux saisies invalides avec les messages anglais de pydantic.
Ce gestionnaire les remplace par « Champ : règle », séparés par des virgules."""

from typing import Any, get_args

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic_core.core_schema import ErrorType

# Noms des champs tels qu'ils apparaissent dans l'interface
CHAMPS = {
    "name": "Nom",
    "title": "Titre",
    "label": "Libellé",
    "email": "E-mail",
    "password": "Mot de passe",
    "description": "Description",
    "note": "Note",
    "sponsor": "Commanditaire",
    "service": "Service",
    "budget": "Budget prévu",
    "spent": "Budget consommé",
    "criticality": "Criticité",
    "width": "Largeur",
    "color": "Couleur",
    "health": "Météo",
    "health_cost": "Météo coût",
    "health_time": "Météo délai",
    "health_resources": "Météo ressources",
    "health_comment": "Commentaire météo",
    "override_comment": "Commentaire météo",
    "phase": "Phase",
    "priority": "Priorité",
    "role": "Rôle",
    "start_date": "Début",
    "end_date": "Fin prévue",
    "manager_id": "Chef de projet",
    "portfolio_id": "Portefeuille",
    "workspace_id": "Espace",
}

# Champs bornés des deux côtés : « valeur entre min et max »
BORNES = {"criticality": (1, 5), "width": (60, 600)}

_PYDANTIC = set(get_args(ErrorType))


def _nombre(valeur: Any) -> str:
    return str(int(valeur)) if isinstance(valeur, float) and valeur.is_integer() else str(valeur)


def _regle(champ: str, type_: str, ctx: dict) -> str:
    if type_ == "missing" or (type_ == "string_too_short" and ctx.get("min_length") == 1):
        return "obligatoire"
    if type_ == "string_too_short":
        return f"{ctx['min_length']} caractères minimum"
    if type_ == "string_too_long":
        return f"{ctx['max_length']} caractères maximum"
    if type_ in ("greater_than_equal", "less_than_equal", "greater_than", "less_than"):
        if champ in BORNES:
            bas, haut = BORNES[champ]
            return f"valeur entre {bas} et {haut}"
        if type_ == "greater_than_equal":
            return "valeur positive ou nulle" if ctx.get("ge") == 0 else f"{_nombre(ctx['ge'])} minimum"
        if type_ == "less_than_equal":
            return f"{_nombre(ctx['le'])} maximum"
        return "valeur hors limites"
    if champ == "email":
        return "adresse invalide"
    if type_.startswith(("int_", "float_", "decimal_")):
        return "nombre attendu"
    if type_.startswith(("date", "datetime")):
        return "date invalide (AAAA-MM-JJ)"
    if type_ in ("literal_error", "enum"):
        return "valeur non autorisée"
    if type_ == "string_pattern_mismatch":
        return "format invalide"
    return "valeur invalide"


def message(erreur: dict) -> str:
    """Traduit une erreur pydantic. Les erreurs propres à l'application sont déjà en français."""
    if erreur["type"] not in _PYDANTIC:
        return erreur["msg"]
    champs = [part for part in erreur.get("loc", ()) if isinstance(part, str)]
    champ = champs[-1] if champs else ""
    if champ not in CHAMPS:
        return "Saisie invalide"
    return f"{CHAMPS[champ]} : {_regle(champ, erreur['type'], erreur.get('ctx') or {})}"


def messages(erreurs: list[dict]) -> str:
    vus: list[str] = []
    for erreur in erreurs:
        texte = message(erreur)
        if texte not in vus:
            vus.append(texte)
    return ", ".join(vus)


async def _validation(_: Request, exc: RequestValidationError) -> JSONResponse:
    return JSONResponse(status_code=422, content={"detail": messages(list(exc.errors()))})


def installer(app: FastAPI) -> None:
    app.add_exception_handler(RequestValidationError, _validation)  # type: ignore[arg-type]
