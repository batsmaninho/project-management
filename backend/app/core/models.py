"""Modèle de données.

Organisation :
    Workspace (espace de travail) ─┬─ WorkspaceMember (rôle de chaque utilisateur)
                                   └─ Board (tableau) ─┬─ BoardColumn (colonne typée)
                                                       ├─ Group (groupe d'éléments)
                                                       └─ Item (élément / ligne)

Les valeurs des colonnes d'un élément sont stockées dans Item.values (JSONB),
sous la forme {"<id de colonne>": valeur}.
"""

from datetime import date, datetime, timezone
from typing import Final, Literal

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.core.palette import COULEUR_PAR_DEFAUT


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


# Valeurs permises des colonnes texte à liste fermée (contrôlées à l'entrée par l'API)
WorkspaceRole = Literal["owner", "member", "viewer"]
PortfolioRole = Literal["manager", "contributor", "viewer"]
LinkStatus = Literal["pending", "approved", "rejected"]
TemplateKind = Literal["group", "project"]

# Rôles dans un espace de travail, du plus fort au plus faible
ROLE_OWNER: Final = "owner"  # gère les membres et peut supprimer l'espace
ROLE_MEMBER: Final = "member"  # crée et modifie tableaux, colonnes, éléments
ROLE_VIEWER: Final = "viewer"  # lecture seule
ROLES = (ROLE_OWNER, ROLE_MEMBER, ROLE_VIEWER)

# Rôles dans un portefeuille
PF_MANAGER: Final = "manager"
PF_CONTRIBUTOR: Final = "contributor"
PF_VIEWER: Final = "viewer"

# Rattachement d'un projet à son portefeuille
LINK_PENDING: Final = "pending"
LINK_APPROVED: Final = "approved"
LINK_REJECTED: Final = "rejected"

# Fiche projet
PROJECT_PHASES = ("idea", "framing", "execution", "closing", "done", "on_hold")
PROJECT_HEALTH = ("green", "amber", "red")
PROJECT_PRIORITIES = ("low", "medium", "high", "critical")

# Types de colonnes disponibles
COLUMN_TYPES = ("text", "status", "person", "date", "number")


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(255))
    # Connexion locale (phase exploratoire). Vide pour les comptes SSO.
    password_hash: Mapped[str | None] = mapped_column(String(255))
    # Identifiant Entra ID (claim "oid"), renseigné à la première connexion SSO
    external_id: Mapped[str | None] = mapped_column(String(255), unique=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    # Administrateur de la plateforme (gestion des comptes)
    is_superadmin: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Workspace(Base):
    __tablename__ = "workspaces"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    members: Mapped[list["WorkspaceMember"]] = relationship(
        back_populates="workspace", cascade="all, delete-orphan"
    )
    boards: Mapped[list["Board"]] = relationship(
        back_populates="workspace", cascade="all, delete-orphan", order_by="Board.position"
    )


class WorkspaceMember(Base):
    __tablename__ = "workspace_members"
    __table_args__ = (UniqueConstraint("workspace_id", "user_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    workspace_id: Mapped[int] = mapped_column(ForeignKey("workspaces.id", ondelete="CASCADE"))
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    role: Mapped[WorkspaceRole] = mapped_column(String(20), default=ROLE_MEMBER)

    workspace: Mapped[Workspace] = relationship(back_populates="members")
    user: Mapped[User] = relationship()


class Portfolio(Base):
    """Portefeuille de projets d'un service (spec 004)."""

    __tablename__ = "portfolios"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255))
    description: Mapped[str] = mapped_column(Text, default="")
    service: Mapped[str] = mapped_column(String(255), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    members: Mapped[list["PortfolioMember"]] = relationship(
        back_populates="portfolio", cascade="all, delete-orphan"
    )
    boards: Mapped[list["Board"]] = relationship(back_populates="portfolio")


class PortfolioMember(Base):
    __tablename__ = "portfolio_members"
    __table_args__ = (UniqueConstraint("portfolio_id", "user_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    portfolio_id: Mapped[int] = mapped_column(ForeignKey("portfolios.id", ondelete="CASCADE"))
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    role: Mapped[PortfolioRole] = mapped_column(String(20), default=PF_VIEWER)

    portfolio: Mapped[Portfolio] = relationship(back_populates="members")
    user: Mapped[User] = relationship()


class Board(Base):
    __tablename__ = "boards"

    id: Mapped[int] = mapped_column(primary_key=True)
    workspace_id: Mapped[int] = mapped_column(
        ForeignKey("workspaces.id", ondelete="CASCADE"), index=True
    )
    name: Mapped[str] = mapped_column(String(255))
    description: Mapped[str] = mapped_column(Text, default="")
    position: Mapped[float] = mapped_column(Float, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    # ─── Fiche projet : chaque tableau est un projet du portefeuille ───
    manager_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    phase: Mapped[str] = mapped_column(String(20), default="framing")
    # Météo du chef de projet (PORT-04)
    health: Mapped[str] = mapped_column(String(10), default="green")
    health_cost: Mapped[str] = mapped_column(String(10), default="green")
    health_time: Mapped[str] = mapped_column(String(10), default="green")
    health_resources: Mapped[str] = mapped_column(String(10), default="green")
    priority: Mapped[str] = mapped_column(String(10), default="medium")
    start_date: Mapped[date | None] = mapped_column(Date)
    end_date: Mapped[date | None] = mapped_column(Date)
    budget: Mapped[float | None] = mapped_column(Float)  # budget prévu, en euros
    spent: Mapped[float | None] = mapped_column(Float)  # consommé, en euros
    sponsor: Mapped[str] = mapped_column(String(255), default="")  # direction commanditaire
    health_comment: Mapped[str] = mapped_column(Text, default="")

    # ─── Portefeuille (PORT-32 à PORT-50) ───
    portfolio_id: Mapped[int | None] = mapped_column(
        ForeignKey("portfolios.id", ondelete="SET NULL"), index=True
    )
    portfolio_status: Mapped[LinkStatus | None] = mapped_column(String(10))
    portfolio_note: Mapped[str] = mapped_column(Text, default="")  # motif de refus
    # Surcharges du gestionnaire de portefeuille (PORT-05) : null = pas de surcharge
    override_health: Mapped[str | None] = mapped_column(String(10))
    override_cost: Mapped[str | None] = mapped_column(String(10))
    override_time: Mapped[str | None] = mapped_column(String(10))
    override_resources: Mapped[str | None] = mapped_column(String(10))
    override_comment: Mapped[str] = mapped_column(Text, default="")
    criticality: Mapped[int | None] = mapped_column(Integer)  # 1 à 5 (PORT-50)

    workspace: Mapped[Workspace] = relationship(back_populates="boards")
    portfolio: Mapped["Portfolio | None"] = relationship(back_populates="boards")
    columns: Mapped[list["BoardColumn"]] = relationship(
        back_populates="board", cascade="all, delete-orphan", order_by="BoardColumn.position"
    )
    groups: Mapped[list["Group"]] = relationship(
        back_populates="board", cascade="all, delete-orphan", order_by="Group.position"
    )
    items: Mapped[list["Item"]] = relationship(
        back_populates="board", cascade="all, delete-orphan", order_by="Item.position"
    )


class BoardColumn(Base):
    __tablename__ = "board_columns"

    id: Mapped[int] = mapped_column(primary_key=True)
    board_id: Mapped[int] = mapped_column(ForeignKey("boards.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(255))
    type: Mapped[str] = mapped_column(String(20))
    # Réglages propres au type. Statut : {"labels": [{"id", "label", "color"}]}
    settings: Mapped[dict] = mapped_column(JSONB, default=dict)
    position: Mapped[float] = mapped_column(Float, default=0)
    width: Mapped[int] = mapped_column(Integer, default=160)

    board: Mapped[Board] = relationship(back_populates="columns")


class Group(Base):
    __tablename__ = "groups"

    id: Mapped[int] = mapped_column(primary_key=True)
    board_id: Mapped[int] = mapped_column(ForeignKey("boards.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(255))
    color: Mapped[str] = mapped_column(String(20), default=COULEUR_PAR_DEFAUT)
    position: Mapped[float] = mapped_column(Float, default=0)

    board: Mapped[Board] = relationship(back_populates="groups")


class Item(Base):
    __tablename__ = "items"

    id: Mapped[int] = mapped_column(primary_key=True)
    board_id: Mapped[int] = mapped_column(ForeignKey("boards.id", ondelete="CASCADE"), index=True)
    group_id: Mapped[int] = mapped_column(ForeignKey("groups.id", ondelete="CASCADE"), index=True)
    # Sous-élément (SUB-01) : un seul niveau, la tâche parente a parent_id nul
    parent_id: Mapped[int | None] = mapped_column(
        ForeignKey("items.id", ondelete="CASCADE"), index=True
    )
    is_milestone: Mapped[bool] = mapped_column(Boolean, default=False)  # DEP-10
    name: Mapped[str] = mapped_column(String(500))
    values: Mapped[dict] = mapped_column(JSONB, default=dict)
    position: Mapped[float] = mapped_column(Float, default=0)
    created_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow
    )

    board: Mapped[Board] = relationship(back_populates="items")


class AuditLog(Base):
    """Journal d'audit : qui a fait quoi, quand."""

    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    workspace_id: Mapped[int | None] = mapped_column(
        ForeignKey("workspaces.id", ondelete="SET NULL"), index=True
    )
    entity: Mapped[str] = mapped_column(String(50))
    entity_id: Mapped[int | None] = mapped_column(Integer)
    action: Mapped[str] = mapped_column(String(50))
    details: Mapped[dict] = mapped_column(JSONB, default=dict)


# Modèles de groupes et de projets (spec 015)
TEMPLATE_GROUP: Final = "group"
TEMPLATE_PROJECT: Final = "project"


class Template(Base):
    """Modèle : photographie d'un groupe ou d'un projet (MOD-05).

    Personnel quand portfolio_id est nul (MOD-03) ; sinon copie proposée à un portefeuille,
    à l'état « en attente », « approuvé » ou « refusé » (MOD-20, MOD-21).
    """

    __tablename__ = "templates"

    id: Mapped[int] = mapped_column(primary_key=True)
    kind: Mapped[TemplateKind] = mapped_column(String(10))
    name: Mapped[str] = mapped_column(String(255))
    description: Mapped[str] = mapped_column(Text, default="")
    author_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), index=True
    )
    # MOD-26 : supprimer un portefeuille supprime ses modèles
    portfolio_id: Mapped[int | None] = mapped_column(
        ForeignKey("portfolios.id", ondelete="CASCADE"), index=True
    )
    status: Mapped[LinkStatus | None] = mapped_column(String(10))
    note: Mapped[str] = mapped_column(Text, default="")  # motif de refus
    content: Mapped[dict] = mapped_column(JSONB, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    author: Mapped["User | None"] = relationship()
    portfolio: Mapped["Portfolio | None"] = relationship()
