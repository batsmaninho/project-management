"""Données de démonstration complémentaires (spec 016).

Complète l'existant de bootstrap.seed_demo (espace « Direction des opérations », projet ERP)
par les tâches des deux autres projets DSI (DEMO-20, DEMO-21) et par un second portefeuille
complet, « Portefeuille Achats », dans son propre espace (DEMO-30 à DEMO-50).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, timedelta

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core.copying import snapshot
from app.core.models import (
    LINK_APPROVED,
    LINK_PENDING,
    LINK_REJECTED,
    PF_CONTRIBUTOR,
    PF_MANAGER,
    PF_VIEWER,
    ROLE_MEMBER,
    ROLE_OWNER,
    ROLE_VIEWER,
    TEMPLATE_GROUP,
    TEMPLATE_PROJECT,
    Board,
    Group,
    Item,
    Portfolio,
    PortfolioMember,
    Template,
    User,
    Workspace,
    WorkspaceMember,
)
from app.core.palette import AMBRE, INDIGO, PETROLE, PRUNE, SABLE, SAUGE


@dataclass
class Tache:
    """Une tâche de démonstration. `deps` : index des tâches du même projet dont elle dépend."""

    nom: str
    statut: str
    personne: User
    debut: date
    fin: date | None = None  # nulle pour un jalon (même jour que le début)
    charge: tuple[float, float] | None = None  # (prévue, consommée), en jours
    deps: tuple[int, ...] = ()
    jalon: bool = False
    # Sous-éléments : (nom, statut, charge prévue, charge consommée)
    sous: list[tuple[str, str, float, float]] = field(default_factory=list)


def remplir(db: Session, board: Board, auteur: User, groupes: list[tuple[str, str, list[Tache]]]) -> list[Item]:
    """Crée les groupes et les tâches d'un projet. Le premier groupe existant est renommé."""
    cols = {c.type: c for c in board.columns if not c.settings.get("role")}
    cols.update({c.settings["role"]: c for c in board.columns if c.settings.get("role")})
    statut, personne, chrono = (str(cols[k].id) for k in ("status", "person", "timeline"))
    prevue, consommee, dependance = (str(cols[k].id) for k in ("load_planned", "load_spent", "dependency"))

    creees: list[Item] = []
    position = 0
    for rang, (titre, couleur, taches) in enumerate(groupes):
        if rang == 0:
            groupe = board.groups[0]
            groupe.title, groupe.color = titre, couleur
        else:
            groupe = Group(board_id=board.id, title=titre, color=couleur, position=rang + 1)
            db.add(groupe)
            db.flush()
        for t in taches:
            position += 1
            fin = t.fin or t.debut
            values: dict = {
                statut: t.statut,
                personne: t.personne.id,
                chrono: {"start": t.debut.isoformat(), "end": fin.isoformat()},
            }
            if t.charge is not None:
                values[prevue], values[consommee] = t.charge
            if t.deps:
                values[dependance] = [creees[d].id for d in t.deps]
            item = Item(
                board_id=board.id, group_id=groupe.id, name=t.nom, position=position,
                created_by_id=auteur.id, values=values, is_milestone=t.jalon,
            )
            db.add(item)
            db.flush()
            creees.append(item)
            for rang_sous, (nom, st, prevu, consomme) in enumerate(t.sous, start=1):
                db.add(Item(
                    board_id=board.id, group_id=groupe.id, parent_id=item.id, name=nom, position=rang_sous,
                    created_by_id=auteur.id, values={statut: st, prevue: prevu, consommee: consomme},
                ))
    db.flush()
    return creees


def _personne(db: Session, nom: str, email: str) -> User:
    """DEMO-03 : compte sans mot de passe, il ne peut pas se connecter."""
    u = db.scalar(select(User).where(User.email == email))
    if u is None:
        u = User(email=email, name=nom, password_hash=None)
        db.add(u)
        db.flush()
    return u


# ─── Portefeuille DSI : projets existants à compléter (DEMO-20, DEMO-21) ────


def completer_dsi(db: Session, admin: User, camille: User, hugo: User, lea: User, parc_pc: Board, portail: Board) -> None:
    """Les tâches restent dans les dates de leur projet, en 2027 (DEMO-60)."""
    d = date
    remplir(db, parc_pc, admin, [
        ("Inventaire", PETROLE, [
            Tache("Inventaire du parc existant", "done", hugo, d(2027, 2, 1), d(2027, 2, 19), (8, 9)),
            Tache("Choix du modèle de poste", "done", camille, d(2027, 2, 22), d(2027, 3, 5), (4, 4), (0,)),
            Tache("Commande des 600 postes", "done", admin, d(2027, 3, 8), deps=(1,), jalon=True),
        ]),
        ("Déploiement par site", INDIGO, [
            Tache("Déploiement au siège", "doing", hugo, d(2027, 3, 9), d(2027, 4, 30), (20, 12), (2,)),
            Tache("Déploiement à l'usine de Lyon", "todo", lea, d(2027, 5, 3), d(2027, 6, 30), (18, 0), (3,)),
            Tache("Déploiement dans les agences", "todo", hugo, d(2027, 7, 1), d(2027, 8, 31), (15, 0), (4,)),
        ]),
        ("Reprise des anciens postes", AMBRE, [
            Tache("Effacement sécurisé des données", "todo", camille, d(2027, 5, 3), d(2027, 9, 15), (10, 0), (3,)),
            Tache("Recyclage par un prestataire agréé", "todo", lea, d(2027, 9, 16), d(2027, 9, 29), (3, 0), (6,)),
            Tache("Fin du renouvellement", "todo", admin, d(2027, 9, 30), deps=(5, 7), jalon=True),
        ]),
    ])
    remplir(db, portail, admin, [
        ("Cadrage", PETROLE, [
            Tache("Expression des besoins des acheteurs", "done", lea, d(2027, 3, 1), d(2027, 3, 19), (6, 7)),
            Tache("Arbitrage du budget", "stuck", admin, d(2027, 3, 22), d(2027, 4, 9), (2, 1), (0,)),
        ]),
        ("Consultation éditeurs", PRUNE, [
            Tache("Rédaction du cahier des charges", "doing", lea, d(2027, 3, 22), d(2027, 4, 30), (10, 4), (0,)),
            Tache("Consultation de trois éditeurs", "todo", camille, d(2027, 5, 3), d(2027, 6, 11), (8, 0), (2,)),
            Tache("Choix de l'éditeur", "todo", admin, d(2027, 6, 15), deps=(1, 3), jalon=True),
        ]),
    ])


# ─── Portefeuille Achats (DEMO-10, DEMO-30 à DEMO-50) ──────────────────────


def _projet(db: Session, ws: Workspace, pf: Portfolio, nom: str, **fiche) -> Board:
    from app.api.routes.workspaces import create_board_with_defaults

    board = create_board_with_defaults(db, ws.id, nom, fiche.pop("description", ""))
    board.portfolio_id = pf.id
    for cle, valeur in fiche.items():
        setattr(board, cle, valeur)
    return board


def peupler_achats(db: Session, admin: User, today: date) -> None:
    """DEMO-60 : toutes les dates sont relatives au jour du peuplement."""

    def j(n: int) -> date:
        return today + timedelta(days=n)

    nadia = _personne(db, "Nadia Lefèvre", "nadia.lefevre@exemple.fr")
    thomas = _personne(db, "Thomas Garnier", "thomas.garnier@exemple.fr")
    ines = _personne(db, "Inès Moreau", "ines.moreau@exemple.fr")
    julien = _personne(db, "Julien Roux", "julien.roux@exemple.fr")

    ws = Workspace(name="Direction des achats")  # DEMO-30
    ws.members = [
        WorkspaceMember(user_id=admin.id, role=ROLE_OWNER),
        *(WorkspaceMember(user_id=u.id, role=ROLE_MEMBER) for u in (nadia, thomas, ines)),
        WorkspaceMember(user_id=julien.id, role=ROLE_VIEWER),
    ]
    pf = Portfolio(  # DEMO-31
        name="Portefeuille Achats", service="Direction des achats",
        description="Projets portés par la direction des achats",
    )
    pf.members = [
        PortfolioMember(user_id=admin.id, role=PF_MANAGER),
        PortfolioMember(user_id=nadia.id, role=PF_MANAGER),
        PortfolioMember(user_id=thomas.id, role=PF_CONTRIBUTOR),
        PortfolioMember(user_id=ines.id, role=PF_CONTRIBUTOR),
        PortfolioMember(user_id=julien.id, role=PF_VIEWER),
    ]
    db.add_all([ws, pf])
    db.flush()

    approuve = {"portfolio_status": LINK_APPROVED}

    # DEMO-32, DEMO-35 : en réalisation, surcharge « Ressources » en rouge
    contrats = _projet(
        db, ws, pf, "Refonte des contrats cadres", **approuve, criticality=4,
        description="Renégocier les contrats cadres arrivant à échéance",
        manager_id=thomas.id, sponsor="Direction des achats", phase="execution", priority="high",
        health="amber", health_cost="green", health_time="amber", health_resources="amber",
        health_comment="Négociation des contrats IT plus longue que prévu",
        start_date=j(-120), end_date=j(90), budget=180000, spent=95000,
        override_resources="red", override_comment="Juriste partagé avec trois autres projets",
    )
    remplir(db, contrats, admin, [
        ("Inventaire des contrats", PETROLE, [
            Tache("Recenser les contrats cadres existants", "done", thomas, j(-120), j(-100), (10, 11)),
            Tache("Analyser les échéances et les volumes", "done", julien, j(-99), j(-85), (6, 6), (0,)),
        ]),
        ("Renégociation", INDIGO, [
            Tache("Renégocier les contrats IT", "doing", thomas, j(-84), j(10), (20, 16), (1,)),
            Tache("Renégocier les contrats de maintenance", "doing", ines, j(-60), j(20), (15, 8), (1,)),
            Tache("Revue juridique des clauses", "stuck", julien, j(-30), j(-5), (8, 6), (2,), sous=[
                ("Clauses de pénalités", "done", 3, 3),
                ("Clauses de réversibilité", "stuck", 3, 3),
                ("Clauses RGPD", "todo", 2, 0),
            ]),
        ]),
        ("Signature", SAUGE, [
            Tache("Validation par le comité achats", "todo", nadia, j(30), deps=(3, 4), jalon=True),
            Tache("Signature des avenants", "todo", thomas, j(31), j(60), (5, 0), (5,)),
            Tache("Diffusion aux prescripteurs", "todo", ines, j(61), j(75), (3, 0), (6,)),
        ]),
    ])

    # DEMO-42 : à peine commencé (aucune tâche terminée)
    rse = _projet(
        db, ws, pf, "Politique d'achats responsables", **approuve, criticality=3,
        description="Intégrer des critères sociaux et environnementaux aux achats",
        manager_id=ines.id, sponsor="Direction RSE", phase="framing", priority="medium",
        start_date=j(-30), end_date=j(240), budget=60000, spent=6000,
    )
    remplir(db, rse, admin, [
        ("Diagnostic", PETROLE, [
            Tache("Cartographie des risques RSE des fournisseurs", "doing", ines, j(-30), j(15), (12, 5)),
            Tache("Questionnaire RSE aux fournisseurs", "todo", ines, j(16), j(45), (6, 0), (0,)),
            Tache("Ateliers avec les acheteurs", "todo", thomas, j(20), j(50), (4, 0)),
        ]),
        ("Charte", SAUGE, [
            Tache("Rédaction de la charte achats responsables", "todo", ines, j(50), j(90), (8, 0), (1, 2)),
            Tache("Validation de la charte par le COMEX", "todo", nadia, j(100), deps=(3,), jalon=True),
            Tache("Communication aux fournisseurs", "todo", thomas, j(101), j(130), (5, 0), (4,)),
        ]),
    ])

    # DEMO-34 : fin dépassée, tâches en retard, dépassement de budget
    factures = _projet(
        db, ws, pf, "Dématérialisation des factures fournisseurs", **approuve, criticality=5,
        description="Recevoir et valider toutes les factures fournisseurs sans papier",
        manager_id=thomas.id, sponsor="Direction financière", phase="execution", priority="critical",
        health="red", health_cost="red", health_time="red", health_resources="amber",
        health_comment="Retard de l'éditeur sur le connecteur ERP, budget dépassé",
        start_date=j(-200), end_date=j(-10), budget=250000, spent=290000,
    )
    remplir(db, factures, admin, [
        ("Choix de la solution", PETROLE, [
            Tache("Appel d'offres éditeurs", "done", thomas, j(-200), j(-160), (15, 18)),
            Tache("Choix de l'éditeur", "done", nadia, j(-155), deps=(0,), jalon=True),
        ]),
        ("Intégration", PRUNE, [
            Tache("Connecteur avec l'ERP", "stuck", thomas, j(-150), j(-40), (30, 42), (1,), sous=[
                ("Spécifications", "done", 8, 9),
                ("Développement par l'éditeur", "stuck", 18, 33),
                ("Tests d'intégration", "todo", 4, 0),
            ]),
            Tache("Paramétrage du circuit de validation", "done", ines, j(-120), j(-80), (10, 12), (1,)),
        ]),
        ("Déploiement", AMBRE, [
            Tache("Reprise des factures en cours", "doing", thomas, j(-60), j(-20), (8, 6), (2,)),
            Tache("Formation des comptables", "todo", ines, j(-30), j(-15), (6, 0), (3,)),
            Tache("Mise en service", "todo", nadia, j(-10), deps=(4, 5), jalon=True),
        ]),
    ])

    # DEMO-42 : presque terminé (5 tâches sur 6)
    panel = _projet(
        db, ws, pf, "Rationalisation du panel fournisseurs", **approuve, criticality=2,
        description="Réduire le nombre de fournisseurs actifs et consolider les volumes",
        manager_id=ines.id, sponsor="Direction des achats", phase="closing", priority="low",
        start_date=j(-300), end_date=j(20), budget=40000, spent=37000,
    )
    remplir(db, panel, admin, [
        ("Analyse", PETROLE, [
            Tache("Extraction des dépenses par fournisseur", "done", ines, j(-300), j(-280), (5, 5)),
            Tache("Segmentation du panel", "done", ines, j(-279), j(-250), (8, 9), (0,)),
            Tache("Choix des fournisseurs stratégiques", "done", thomas, j(-249), j(-200), (10, 10), (1,)),
        ]),
        ("Consolidation", SAUGE, [
            Tache("Information des fournisseurs retenus", "done", ines, j(-199), j(-150), (6, 7), (2,)),
            Tache("Mise à jour du référentiel fournisseurs", "done", julien, j(-149), j(-30), (12, 11), (3,)),
            Tache("Bilan et clôture", "doing", ines, j(-10), j(20), (3, 1), (4,)),
        ]),
    ])

    # DEMO-32, DEMO-42 : projet terminé, toutes ses tâches terminées
    audit = _projet(
        db, ws, pf, "Audit des fournisseurs critiques", **approuve, criticality=1,
        description="Auditer sur site les fournisseurs dont dépend la production",
        manager_id=ines.id, sponsor="Direction qualité", phase="done", priority="low",
        start_date=j(-400), end_date=j(-60), budget=30000, spent=28500,
    )
    remplir(db, audit, admin, [
        ("Préparation", PETROLE, [
            Tache("Liste des fournisseurs critiques", "done", ines, j(-400), j(-380), (4, 4)),
            Tache("Grille d'audit", "done", julien, j(-379), j(-360), (3, 3), (0,)),
        ]),
        ("Audits sur site", AMBRE, [
            Tache("Audit du fournisseur d'emballages", "done", thomas, j(-330), j(-320), (5, 6), (1,)),
            Tache("Audit du fournisseur de composants", "done", ines, j(-300), j(-290), (5, 5), (1,)),
            Tache("Rapport de synthèse", "done", ines, j(-280), j(-250), (6, 6), (2, 3)),
            Tache("Restitution au comité qualité", "done", nadia, j(-60), deps=(4,), jalon=True),
        ]),
    ])

    # DEMO-43 : idée, demande de rattachement en attente
    centrale = _projet(
        db, ws, pf, "Centrale d'achats groupe", portfolio_status=LINK_PENDING,
        description="Mutualiser les achats des filiales dans une centrale unique",
        manager_id=nadia.id, sponsor="Direction générale", phase="idea", priority="medium",
        start_date=j(90), end_date=j(450), budget=500000, spent=0,
    )
    remplir(db, centrale, admin, [
        ("Étude d'opportunité", PETROLE, [
            Tache("Comparatif des centrales d'achats", "todo", thomas, j(90), j(120), (8, 0)),
            Tache("Estimation des gains", "todo", ines, j(121), j(150), (6, 0)),
            Tache("Note au comité de direction", "todo", nadia, j(151), j(165), (3, 0)),
        ]),
    ])

    # DEMO-36 : rattachement refusé, le projet reste hors portefeuille
    veille = _projet(
        db, ws, pf, "Veille prix matières premières", portfolio_status=LINK_REJECTED,
        portfolio_note="À porter par la Direction industrielle",
        description="Suivre l'évolution des prix de l'acier, du cuivre et des plastiques",
        manager_id=ines.id, sponsor="Direction industrielle", phase="on_hold", priority="low",
        health="amber", health_comment="Suspendu en attendant un arbitrage sur le porteur du projet",
        start_date=j(-90), end_date=j(90), budget=20000, spent=4000,
    )
    remplir(db, veille, admin, [
        ("Mise en place", SABLE, [
            Tache("Choix des indices de prix", "done", ines, j(-90), j(-70), (3, 3)),
            Tache("Abonnement à un service de cotations", "stuck", ines, j(-69), j(-40), (2, 1), (0,)),
            Tache("Tableau de bord mensuel", "todo", thomas, j(-39), j(30), (5, 0), (1,)),
        ]),
    ])

    _modele_appel_d_offres(db, admin, ws, pf, thomas, ines, nadia, today)


def _photographier(
    db: Session, ws: Workspace, auteur: User, groupes: list[tuple[str, str, list[Tache]]],
    projet: bool, fiche: dict | None = None,
) -> dict:
    """Photographie de modèle (MOD-05), prise comme « Enregistrer comme modèle » depuis un projet
    de travail créé pour l'occasion, puis supprimé."""
    from app.api.routes.workspaces import create_board_with_defaults

    brouillon = create_board_with_defaults(db, ws.id, "Modèle en préparation")
    for cle, valeur in (fiche or {}).items():
        setattr(brouillon, cle, valeur)
    remplir(db, brouillon, auteur, groupes)
    db.refresh(brouillon)
    contenu = snapshot(brouillon, list(brouillon.groups), with_project=projet)
    # Suppression directe : la base supprime en cascade groupes, colonnes et tâches
    for objet in [*brouillon.items, *brouillon.groups, *brouillon.columns, brouillon]:
        db.expunge(objet)
    db.execute(delete(Board).where(Board.id == brouillon.id))
    return contenu


def _modele(
    db: Session, kind: str, nom: str, description: str, auteur: User, contenu: dict,
    portefeuille_id: int | None = None, statut: str | None = None,
) -> None:
    """Modèle personnel (MOD-03) et, s'il est proposé, sa copie dans le portefeuille (MOD-20, MOD-21)."""
    db.add(Template(kind=kind, name=nom, description=description, author_id=auteur.id, content=contenu))
    if portefeuille_id is not None:
        db.add(Template(kind=kind, name=nom, description=description, author_id=auteur.id,
                        portfolio_id=portefeuille_id, status=statut, content=contenu))
    db.flush()


def _modele_appel_d_offres(
    db: Session, admin: User, ws: Workspace, pf: Portfolio, thomas: User, ines: User, nadia: User, today: date
) -> None:
    """DEMO-50 : modèle de projet de Thomas Garnier, proposé au portefeuille et approuvé.
    DEMO-53 : modèle de groupe d'Inès Moreau, proposé au portefeuille, en attente."""

    def j(n: int) -> date:
        return today + timedelta(days=n)

    contenu = _photographier(db, ws, admin, [
        ("Expression du besoin", PETROLE, [
            Tache("Rédaction du cahier des charges", "todo", thomas, j(0), j(14), (5, 0)),
            Tache("Validation du besoin", "todo", nadia, j(15), deps=(0,), jalon=True),
        ]),
        ("Consultation", INDIGO, [
            Tache("Publication de l'appel d'offres", "todo", thomas, j(16), j(18), (1, 0), (1,)),
            Tache("Réponses aux questions des candidats", "todo", ines, j(19), j(40), (3, 0), (2,)),
        ]),
        ("Analyse des offres", PRUNE, [
            Tache("Analyse technique", "todo", ines, j(41), j(60), (6, 0), (3,)),
            Tache("Analyse financière", "todo", thomas, j(41), j(60), (4, 0), (3,)),
        ]),
        ("Attribution", SAUGE, [
            Tache("Choix du fournisseur", "todo", nadia, j(65), deps=(4, 5), jalon=True),
            Tache("Notification aux candidats", "todo", thomas, j(66), j(70), (1, 0), (6,)),
        ]),
    ], projet=True, fiche={"sponsor": "Direction des achats", "priority": "medium",
                            "start_date": j(0), "end_date": j(90)})
    _modele(db, TEMPLATE_PROJECT, "Appel d'offres type",
            "Les étapes d'un appel d'offres, de l'expression du besoin à l'attribution",
            thomas, contenu, pf.id, LINK_APPROVED)

    contenu = _photographier(db, ws, admin, [
        ("Questionnaire fournisseur", AMBRE, [
            Tache("Envoi du questionnaire", "todo", ines, j(0), j(2), (1, 0)),
            Tache("Relance des fournisseurs", "todo", ines, j(10), j(12), (1, 0), (0,)),
            Tache("Synthèse des réponses", "todo", ines, j(20), j(25), (3, 0), (1,)),
        ]),
    ], projet=False)
    _modele(db, TEMPLATE_GROUP, "Questionnaire fournisseur",
            "Envoyer un questionnaire aux fournisseurs, relancer, faire la synthèse",
            ines, contenu, pf.id, LINK_PENDING)


def modeles_administrateur(db: Session, admin: User, camille: User, parc_pc: Board) -> None:
    """DEMO-51, DEMO-52 : modèles personnels de l'administrateur, pour que « Mes modèles »
    ne soit pas vide pour le seul compte qui se connecte."""
    d = date
    contenu = _photographier(db, parc_pc.workspace, admin, [
        ("Revue juridique d'un contrat", PRUNE, [
            Tache("Relecture des clauses", "todo", camille, d(2027, 3, 1), d(2027, 3, 10), (4, 0), sous=[
                ("Clauses de responsabilité", "todo", 1, 0),
                ("Clauses de résiliation", "todo", 1, 0),
                ("Clauses de confidentialité", "todo", 1, 0),
            ]),
            Tache("Avis du juriste", "todo", camille, d(2027, 3, 11), d(2027, 3, 17), (2, 0), (0,)),
            Tache("Validation juridique", "todo", admin, d(2027, 3, 18), deps=(1,), jalon=True),
        ]),
    ], projet=False)
    _modele(db, TEMPLATE_GROUP, "Revue juridique d'un contrat",
            "Relire les clauses d'un contrat, recueillir l'avis du juriste, valider", admin, contenu)

    # MOD-05 : photographie du projet « Renouvellement parc PC » ; MOD-21 : proposé par un
    # gestionnaire du portefeuille, il est approuvé directement
    db.refresh(parc_pc)
    contenu = snapshot(parc_pc, list(parc_pc.groups), with_project=True)
    _modele(db, TEMPLATE_PROJECT, "Déploiement de postes de travail",
            "Inventaire, déploiement site par site et reprise des anciens postes",
            admin, contenu, parc_pc.portfolio_id, LINK_APPROVED)
