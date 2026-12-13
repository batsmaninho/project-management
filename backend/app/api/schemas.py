"""Formats d'entrée et de sortie de l'API."""

from datetime import date, datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator
from pydantic_core import PydanticCustomError

from app.core.palette import COULEUR_PAR_DEFAUT
from app.core.security import PASSWORD_TOO_LONG, password_too_long

Role = Literal["owner", "member", "viewer"]
Phase = Literal["idea", "framing", "execution", "closing", "done", "on_hold"]
Health = Literal["green", "amber", "red"]
Priority = Literal["low", "medium", "high", "critical"]
ColumnType = Literal["text", "status", "person", "date", "number", "timeline", "dependency"]


class ORM(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# ─── Utilisateurs ───────────────────────────────────────────────────────────


class UserOut(ORM):
    id: int
    email: str
    name: str
    is_active: bool
    is_superadmin: bool


class UserBrief(ORM):
    id: int
    name: str
    email: str


def brief(user: Any) -> UserBrief | None:
    """Utilisateur (objet de la base) → UserBrief ; None reste None."""
    return None if user is None else UserBrief.model_validate(user)


class LoginIn(BaseModel):
    email: EmailStr
    password: str


def _check_password_bytes(v: str) -> str:
    """AUTH-12 : 72 octets maximum (limite de bcrypt)."""
    if password_too_long(v):
        raise PydanticCustomError("password_too_long", PASSWORD_TOO_LONG)
    return v


class UserCreate(BaseModel):
    email: EmailStr
    name: str = Field(min_length=1, max_length=255)
    password: str = Field(min_length=10, max_length=200)
    is_superadmin: bool = False

    @field_validator("password")
    @classmethod
    def _password_bytes(cls, v: str) -> str:
        return _check_password_bytes(v)


class UserUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    password: str | None = Field(default=None, min_length=10, max_length=200)
    is_active: bool | None = None
    is_superadmin: bool | None = None

    @field_validator("password")
    @classmethod
    def _password_bytes(cls, v: str | None) -> str | None:
        return v if v is None else _check_password_bytes(v)


# ─── Espaces de travail ─────────────────────────────────────────────────────


class BoardBrief(ORM):
    id: int
    name: str


class WorkspaceOut(ORM):
    id: int
    name: str
    role: Role
    boards: list[BoardBrief]


class WorkspaceCreate(BaseModel):
    # ESP-08 : nom non vide (les espaces seuls sont refusés)
    name: str = Field(min_length=1, max_length=255)

    @field_validator("name")
    @classmethod
    def _strip_name(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise PydanticCustomError("blank_name", "Le nom de l'espace ne peut pas être vide")
        return v


class MemberOut(BaseModel):
    user: UserBrief
    role: Role


class MemberSet(BaseModel):
    user_id: int
    role: Role


# ─── Tableaux ───────────────────────────────────────────────────────────────


class ColumnOut(ORM):
    id: int
    title: str
    type: ColumnType
    settings: dict[str, Any]
    position: float
    width: int


class GroupOut(ORM):
    id: int
    title: str
    color: str
    position: float


class ItemOut(ORM):
    id: int
    group_id: int
    parent_id: int | None
    is_milestone: bool
    name: str
    values: dict[str, Any]
    position: float
    updated_at: datetime


class ProjectFields(ORM):
    """Fiche projet, modifiable par les membres de l'espace (PORT-01, PORT-04)."""

    manager_id: int | None = None
    phase: Phase = "framing"
    health: Health = "green"
    health_cost: Health = "green"
    health_time: Health = "green"
    health_resources: Health = "green"
    priority: Priority = "medium"
    start_date: date | None = None
    end_date: date | None = None
    budget: float | None = Field(default=None, ge=0)
    spent: float | None = Field(default=None, ge=0)
    sponsor: str = Field(default="", max_length=255)
    health_comment: str = Field(default="", max_length=2000)


class Weather(BaseModel):
    """Météo affichée d'un axe : avis du chef de projet, surcharge éventuelle (PORT-05 à 08)."""

    project: Health
    override: Health | None
    shown: Health


class PortfolioInfo(ORM):
    """Ce que le portefeuille dit du projet (lecture seule côté projet)."""

    portfolio_id: int | None
    portfolio_name: str | None
    portfolio_status: Literal["pending", "approved", "rejected"] | None
    portfolio_note: str
    criticality: int | None
    override_comment: str
    weather: dict[str, Weather]  # clés : global, cost, time, resources


class BoardOut(ProjectFields, PortfolioInfo):
    id: int
    workspace_id: int
    name: str
    description: str
    role: Role
    columns: list[ColumnOut]
    groups: list[GroupOut]
    items: list[ItemOut]
    members: list[UserBrief]
    load_planned: float  # CHG-20
    load_spent: float
    load_ratio: float | None
    planning_end: str | None  # DEP-28 : dernière date de fin des éléments
    planning_version: str  # DEP-56


class BoardCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    description: str = ""
    portfolio_id: int | None = None  # facultatif (PORT-32)
    # MOD-30, MOD-31 : création depuis un modèle de projet
    template_id: int | None = None
    keep_dates: bool = True
    start_date: date | None = None


class BoardUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = None
    manager_id: int | None = None
    phase: Phase | None = None
    health: Health | None = None
    health_cost: Health | None = None
    health_time: Health | None = None
    health_resources: Health | None = None
    priority: Priority | None = None
    start_date: date | None = None
    end_date: date | None = None
    budget: float | None = Field(default=None, ge=0)
    spent: float | None = Field(default=None, ge=0)
    sponsor: str | None = Field(default=None, max_length=255)
    health_comment: str | None = Field(default=None, max_length=2000)


# ─── Portefeuilles ──────────────────────────────────────────────────────────

PortfolioRole = Literal["manager", "contributor", "viewer"]


class PortfolioCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    description: str = ""
    service: str = Field(default="", max_length=255)
    manager_id: int  # premier gestionnaire (PORT-30)


class PortfolioUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = None
    service: str | None = Field(default=None, max_length=255)


class PortfolioSummary(ORM):
    id: int
    name: str
    description: str
    service: str
    role: PortfolioRole


class PortfolioMemberOut(BaseModel):
    user: UserBrief
    role: PortfolioRole


class PortfolioMemberSet(BaseModel):
    user_id: int
    role: PortfolioRole


class PortfolioProject(ProjectFields, PortfolioInfo):
    id: int
    name: str
    workspace_id: int
    workspace_name: str
    manager: UserBrief | None
    can_open: bool  # l'utilisateur est membre de l'espace du projet (PORT-36)
    items_total: int
    items_done: int
    items_overdue: int
    progress: float  # 0 à 1
    late: bool  # date de fin dépassée sans être terminé
    load_planned: float  # CHG-20, en jours-homme
    load_spent: float
    load_ratio: float | None


class PortfolioOut(PortfolioSummary):
    projects: list[PortfolioProject]  # rattachements approuvés
    pending: list[PortfolioProject]  # demandes en attente (gestionnaires seulement)


class LinkRequest(BaseModel):
    portfolio_id: int | None  # null = retirer du portefeuille (PORT-48)


class LinkDecision(BaseModel):
    approve: bool
    note: str = Field(default="", max_length=1000)


class Assessment(BaseModel):
    """Surcharges et criticité, par un gestionnaire du portefeuille. null retire la surcharge."""

    override_health: Health | None = None
    override_cost: Health | None = None
    override_time: Health | None = None
    override_resources: Health | None = None
    override_comment: str | None = Field(default=None, max_length=2000)
    criticality: int | None = Field(default=None, ge=1, le=5)


class StatusLabel(BaseModel):
    id: str = Field(min_length=1, max_length=50)
    label: str = Field(max_length=100)
    color: str = Field(pattern=r"^#[0-9a-fA-F]{6}$")
    done: bool = False  # compte comme « terminé » dans l'avancement du projet


class ColumnCreate(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    type: ColumnType
    labels: list[StatusLabel] | None = None  # pour les colonnes « statut »


class ColumnUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=255)
    labels: list[StatusLabel] | None = None
    position: float | None = None
    width: int | None = Field(default=None, ge=60, le=600)


class GroupCreate(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    color: str = Field(default=COULEUR_PAR_DEFAUT, pattern=r"^#[0-9a-fA-F]{6}$")


class GroupUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=255)
    color: str | None = Field(default=None, pattern=r"^#[0-9a-fA-F]{6}$")
    position: float | None = None


class ItemCreate(BaseModel):
    group_id: int
    parent_id: int | None = None  # SUB-01 : crée un sous-élément de cette tâche
    is_milestone: bool = False
    name: str = Field(min_length=1, max_length=500)
    values: dict[str, Any] = {}


class ItemUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=500)
    group_id: int | None = None
    position: float | None = None
    # Mise à jour partielle : seules les colonnes fournies changent ; null efface
    values: dict[str, Any] | None = None
    is_milestone: bool | None = None
    # DEP-55, DEP-56 : confirmation des reports automatiques vus dans la fenêtre d'impact
    apply_shifts: bool = False
    planning_version: str | None = None


class AuditOut(ORM):
    id: int
    at: datetime
    user: UserBrief | None
    entity: str
    entity_id: int | None
    action: str
    details: dict[str, Any]


# ─── Duplication et modèles (spec 015) ──────────────────────────────────────


class DuplicateGroupIn(BaseModel):
    with_values: bool = True  # DUP-01, DUP-06


class DuplicateBoardIn(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    workspace_id: int
    portfolio_id: int | None = None
    with_values: bool = True


class TemplateSave(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    description: str = Field(default="", max_length=2000)
    portfolio_id: int | None = None  # MOD-04 : proposer aussi au portefeuille


class TemplateUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = Field(default=None, max_length=2000)


class TemplatePropose(BaseModel):
    portfolio_id: int


class TemplateUse(BaseModel):
    template_id: int
    keep_dates: bool = True  # MOD-31
    start_date: date | None = None  # aujourd'hui par défaut


class TemplateOut(BaseModel):
    id: int
    kind: Literal["group", "project"]
    name: str
    description: str
    author: UserBrief | None
    portfolio_id: int | None
    portfolio_name: str | None
    status: Literal["pending", "approved", "rejected"] | None
    note: str
    created_at: datetime


class PortfolioTemplates(BaseModel):
    id: int
    name: str
    templates: list[TemplateOut]


class TemplateCatalog(BaseModel):
    """MOD-30 : « Mes modèles » puis un intertitre par portefeuille."""

    mine: list[TemplateOut]
    portfolios: list[PortfolioTemplates]


class MyTemplates(BaseModel):
    """MOD-41 : modèles personnels et propositions faites aux portefeuilles."""

    templates: list[TemplateOut]
    proposals: list[TemplateOut]
