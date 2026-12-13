"""Initialisation au démarrage : premier administrateur et données de démonstration."""

import logging
from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.core.models import (
    LINK_APPROVED,
    LINK_PENDING,
    PF_CONTRIBUTOR,
    PF_MANAGER,
    ROLE_MEMBER,
    ROLE_OWNER,
    Item,
    Portfolio,
    PortfolioMember,
    User,
    Workspace,
    WorkspaceMember,
)
from app.core.palette import PRUNE, SAUGE
from app.core.security import hash_password
from app.core.settings import get_settings

log = logging.getLogger(__name__)


def ensure_initial_admin(db: Session) -> None:
    s = get_settings()
    if not s.INITIAL_ADMIN_EMAIL or not s.INITIAL_ADMIN_PASSWORD:
        return
    email = s.INITIAL_ADMIN_EMAIL.lower()
    if db.scalar(select(User).where(func.lower(User.email) == email)):
        return
    db.add(
        User(
            email=email,
            name=s.INITIAL_ADMIN_NAME,
            password_hash=hash_password(s.INITIAL_ADMIN_PASSWORD),
            is_superadmin=True,
        )
    )
    db.commit()
    log.info("Administrateur initial créé : %s", email)


def seed_demo(db: Session, today: date | None = None) -> None:
    """Crée les données de démonstration (spec 016) si aucun espace n'existe (DEMO-01).

    `today` : jour du peuplement, d'où partent les dates relatives (DEMO-60).
    """
    from app.demo import completer_dsi, modeles_administrateur, peupler_achats

    from app.api.routes.workspaces import create_board_with_defaults

    if db.scalar(select(func.count()).select_from(Workspace)):
        return
    admin = db.scalar(select(User).where(User.is_superadmin.is_(True)).order_by(User.id))
    if admin is None:
        return
    demo_users = [
        ("Camille Martin", "camille.martin@exemple.fr"),
        ("Hugo Bernard", "hugo.bernard@exemple.fr"),
        ("Léa Dubois", "lea.dubois@exemple.fr"),
    ]
    people = [admin]
    for name, email in demo_users:
        u = db.scalar(select(User).where(User.email == email))
        if u is None:
            # Comptes de démonstration sans mot de passe : ils ne peuvent pas se connecter
            u = User(email=email, name=name, password_hash=None)
            db.add(u)
        people.append(u)
    db.flush()

    ws = Workspace(name="Direction des opérations")
    ws.members = [WorkspaceMember(user_id=admin.id, role=ROLE_OWNER)] + [
        WorkspaceMember(user_id=u.id, role=ROLE_MEMBER) for u in people[1:]
    ]
    db.add(ws)
    db.flush()

    board = create_board_with_defaults(db, ws.id, "Déploiement nouvel ERP", "Projet de migration ERP 2027")
    board.manager_id = people[1].id
    board.sponsor = "Direction financière"
    board.phase, board.health, board.priority = "execution", "amber", "high"
    board.health_comment = "Reprise des données fournisseurs bloquée"
    board.start_date, board.end_date = date(2027, 1, 4), date(2027, 6, 30)
    board.budget, board.spent = 450000, 180000
    board.health_cost, board.health_time = "amber", "red"

    # Portefeuille de démonstration : l'administrateur en est gestionnaire,
    # les autres sont contributeurs (chefs de projet).
    pf = Portfolio(name="Portefeuille DSI", service="DSI", description="Projets portés par la DSI")
    pf.members = [PortfolioMember(user_id=admin.id, role=PF_MANAGER)] + [
        PortfolioMember(user_id=u.id, role=PF_CONTRIBUTOR) for u in people[1:]
    ]
    db.add(pf)
    db.flush()
    board.portfolio_id, board.portfolio_status, board.criticality = pf.id, LINK_APPROVED, 5
    board.override_resources = "red"
    board.override_comment = "Intégrateur en sous-effectif : ressources à risque"
    others: list = []
    for name, manager, sponsor, phase, health, prio, start, end, budget, spent in [
        ("Renouvellement parc PC", people[2], "DSI", "execution", "green", "medium",
         date(2027, 2, 1), date(2027, 9, 30), 220000, 40000),
        ("Portail fournisseurs", people[3], "Direction des achats", "framing", "red", "critical",
         date(2027, 3, 1), date(2027, 12, 15), 150000, 5000),
    ]:
        other = create_board_with_defaults(db, ws.id, name)
        other.manager_id, other.sponsor, other.phase, other.health = manager.id, sponsor, phase, health
        other.priority, other.start_date, other.end_date = prio, start, end
        other.budget, other.spent = budget, spent
        other.portfolio_id = pf.id
        other.portfolio_status = LINK_PENDING if health == "red" else LINK_APPROVED
        other.criticality = 3
        others.append(other)
    status_col, person_col, tl_col, planned_col, spent_col, dep_col = board.columns
    board.groups[0].title = "Cadrage"
    from app.core.models import Group

    g2 = Group(board_id=board.id, title="Paramétrage", color=PRUNE, position=2)
    g3 = Group(board_id=board.id, title="Formation & bascule", color=SAUGE, position=3)
    db.add_all([g2, g3])
    db.flush()
    # (groupe, nom, statut, personne, début, fin, prévu, consommé, dépend de [index], jalon)
    rows = [
        (board.groups[0], "Recueil des besoins métiers", "done", people[1], "2027-01-04", "2027-01-15", 10, 11, [], False),
        (board.groups[0], "Choix de l'intégrateur", "done", people[0], "2027-01-18", "2027-01-31", 6, 5, [0], False),
        (board.groups[0], "Validation budget COMEX", "doing", people[0], "2027-02-10", "2027-02-10", None, None, [1], True),
        (g2, "Paramétrage module achats", "doing", people[2], "2027-02-11", "2027-03-15", 25, 12, [2], False),
        (g2, "Reprise des données fournisseurs", "stuck", people[3], "2027-02-11", "2027-03-01", 15, 14, [2], False),
        (g2, "Interfaces avec la paie", "todo", people[2], "2027-03-16", "2027-04-01", 12, 0, [3], False),
        (g3, "Plan de formation", "todo", people[3], "2027-04-02", "2027-04-15", 8, 0, [5], False),
        (g3, "Recette utilisateurs", "todo", people[1], "2027-04-16", "2027-05-10", 20, 0, [4, 6], False),
        (g3, "Bascule en production", "todo", people[0], "2027-05-11", "2027-05-11", None, None, [7], True),
    ]
    created: list[Item] = []
    for pos, (group, name, st, person, t_start, t_end, t_planned, t_spent, deps, milestone) in enumerate(
        rows, start=1
    ):
        values = {
            str(status_col.id): st,
            str(person_col.id): person.id,
            str(tl_col.id): {"start": t_start, "end": t_end},
        }
        if t_planned is not None:
            values[str(planned_col.id)], values[str(spent_col.id)] = t_planned, t_spent
        if deps:
            values[str(dep_col.id)] = [created[d].id for d in deps]
        item = Item(
            board_id=board.id, group_id=group.id, name=name, position=pos,
            created_by_id=admin.id, values=values, is_milestone=milestone,
        )
        db.add(item)
        db.flush()
        created.append(item)
    # Sous-éléments (spec 011) : leur charge remonte sur la tâche (CHG-10)
    for pos, (name, st, planned, spent) in enumerate([
        ("Fournisseurs actifs", "done", 6, 7),
        ("Fournisseurs inactifs", "stuck", 5, 7),
        ("Contrôle qualité des données", "todo", 4, 0),
    ], start=1):
        db.add(Item(
            board_id=board.id, group_id=g2.id, parent_id=created[4].id, name=name, position=pos,
            created_by_id=admin.id,
            values={str(status_col.id): st, str(planned_col.id): planned, str(spent_col.id): spent},
        ))
    # Spec 016 : tâches des deux autres projets DSI, puis le portefeuille Achats
    completer_dsi(db, admin, people[1], people[2], people[3], *others)
    modeles_administrateur(db, admin, people[1], others[0])  # DEMO-51, DEMO-52
    peupler_achats(db, admin, today or date.today())
    db.commit()
    log.info("Données de démonstration créées")


def run() -> None:
    with SessionLocal() as db:
        ensure_initial_admin(db)
        if get_settings().SEED_DEMO:
            seed_demo(db)
