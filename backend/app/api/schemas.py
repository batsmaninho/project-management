"""Formats d'entrée et de sortie de l'API."""

from datetime import date, datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field

Role = Literal["owner", "member", "viewer"]
Phase = Literal["idea", "framing", "execution", "closing", "done", "on_hold"]
Health = Literal["green", "amber", "red"]
Priority = Literal["low", "medium", "high", "critical"]
ColumnType = Literal["text", "status", "person", "date", "number"]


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


class LoginIn(BaseModel):
    email: EmailStr
    password: str


class UserCreate(BaseModel):
    email: EmailStr
    name: str = Field(min_length=1, max_length=255)
    password: str = Field(min_length=10, max_length=200)
    is_superadmin: bool = False


class UserUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    password: str | None = Field(default=None, min_length=10, max_length=200)
    is_active: bool | None = None
    is_superadmin: bool | None = None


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
    name: str = Field(min_length=1, max_length=255)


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
    name: str
    values: dict[str, Any]
    position: float
    updated_at: datetime


class ProjectFields(ORM):
    manager_id: int | None = None
    phase: Phase = "framing"
    health: Health = "green"
    priority: Priority = "medium"
    start_date: date | None = None
    end_date: date | None = None
    budget: float | None = Field(default=None, ge=0)
    spent: float | None = Field(default=None, ge=0)
    sponsor: str = Field(default="", max_length=255)
    health_comment: str = Field(default="", max_length=2000)


class BoardOut(ProjectFields):
    id: int
    workspace_id: int
    name: str
    description: str
    role: Role
    columns: list[ColumnOut]
    groups: list[GroupOut]
    items: list[ItemOut]
    members: list[UserBrief]


class BoardCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    description: str = ""


class BoardUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = None
    manager_id: int | None = None
    phase: Phase | None = None
    health: Health | None = None
    priority: Priority | None = None
    start_date: date | None = None
    end_date: date | None = None
    budget: float | None = Field(default=None, ge=0)
    spent: float | None = Field(default=None, ge=0)
    sponsor: str | None = Field(default=None, max_length=255)
    health_comment: str | None = Field(default=None, max_length=2000)


class PortfolioProject(ProjectFields):
    id: int
    name: str
    workspace_id: int
    workspace_name: str
    manager: UserBrief | None
    items_total: int
    items_done: int
    items_overdue: int
    progress: float  # 0 à 1
    late: bool  # date de fin dépassée sans être terminé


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
    color: str = Field(default="#579bfc", pattern=r"^#[0-9a-fA-F]{6}$")


class GroupUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=255)
    color: str | None = Field(default=None, pattern=r"^#[0-9a-fA-F]{6}$")
    position: float | None = None


class ItemCreate(BaseModel):
    group_id: int
    name: str = Field(min_length=1, max_length=500)
    values: dict[str, Any] = {}


class ItemUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=500)
    group_id: int | None = None
    position: float | None = None
    # Mise à jour partielle : seules les colonnes fournies changent ; null efface
    values: dict[str, Any] | None = None


class AuditOut(ORM):
    id: int
    at: datetime
    user: UserBrief | None
    entity: str
    entity_id: int | None
    action: str
    details: dict[str, Any]
