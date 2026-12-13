"""Spec 016 : données de démonstration, deux portefeuilles complets.

Le peuplement est lancé avec un « jour du peuplement » fixe, le 13/12/2026, pour que les dates
relatives (DEMO-60) soient vérifiables.
"""

from collections import Counter
from datetime import date, timedelta

import pytest
from sqlalchemy import func, select

from app.bootstrap import seed_demo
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
from app.core.projects import project_indicators

JOUR = date(2026, 12, 13)

NOUVEAUX = {
    "Nadia Lefèvre": "nadia.lefevre@exemple.fr",
    "Thomas Garnier": "thomas.garnier@exemple.fr",
    "Inès Moreau": "ines.moreau@exemple.fr",
    "Julien Roux": "julien.roux@exemple.fr",
}
ACHATS_APPROUVES = [
    "Refonte des contrats cadres",
    "Politique d'achats responsables",
    "Dématérialisation des factures fournisseurs",
    "Rationalisation du panel fournisseurs",
    "Audit des fournisseurs critiques",
]


@pytest.fixture
def demo(db, make_user):
    admin = make_user("admin@exemple.fr", "Administrateur", superadmin=True)
    seed_demo(db, today=JOUR)
    db.expire_all()
    return admin


def _board(db, nom: str) -> Board:
    return db.scalar(select(Board).where(Board.name == nom))


def _user(db, nom: str) -> User:
    return db.scalar(select(User).where(User.name == nom))


def _pf(db, nom: str) -> Portfolio:
    return db.scalar(select(Portfolio).where(Portfolio.name == nom))


def _col(board: Board, kind: str) -> str:
    if kind in ("load_planned", "load_spent"):
        return str(next(c.id for c in board.columns if c.settings.get("role") == kind))
    return str(next(c.id for c in board.columns if c.type == kind))


def _taches(board: Board) -> list[Item]:
    return [i for i in board.items if i.parent_id is None]


def _roles_ws(db, ws: Workspace) -> dict[str, str]:
    rows = db.execute(
        select(User.name, WorkspaceMember.role).join(User, User.id == WorkspaceMember.user_id)
        .where(WorkspaceMember.workspace_id == ws.id)
    ).all()
    return dict(rows)


def _roles_pf(db, pf: Portfolio) -> dict[str, str]:
    rows = db.execute(
        select(User.name, PortfolioMember.role).join(User, User.id == PortfolioMember.user_id)
        .where(PortfolioMember.portfolio_id == pf.id)
    ).all()
    return dict(rows)


def _comptes(db) -> dict[str, int]:
    return {m.__name__: db.scalar(select(func.count()).select_from(m))
            for m in (User, Workspace, Portfolio, Board, Group, Item, Template)}


# ─── Principes ──────────────────────────────────────────────────────────────


def test_un_second_peuplement_ne_cree_rien(db, demo):
    # DEMO-01, DEMO-70 : la base contient déjà des espaces, un nouveau peuplement ne fait rien
    avant = _comptes(db)
    assert avant["Workspace"] == 2 and avant["Portfolio"] == 2
    seed_demo(db, today=JOUR + timedelta(days=30))
    assert _comptes(db) == avant


def test_rien_sans_administrateur(db):
    # DEMO-01 : sans administrateur initial, rien n'est créé
    seed_demo(db, today=JOUR)
    assert db.scalar(select(func.count()).select_from(Workspace)) == 0


def test_l_administrateur_voit_tout(db, demo):
    # DEMO-02 : propriétaire des deux espaces, gestionnaire des deux portefeuilles
    for ws in db.scalars(select(Workspace)).all():
        assert _roles_ws(db, ws)["Administrateur"] == ROLE_OWNER, ws.name
    for pf in db.scalars(select(Portfolio)).all():
        assert _roles_pf(db, pf)["Administrateur"] == PF_MANAGER, pf.name


def test_personnes_de_demonstration(db, demo):
    # DEMO-03, DEMO-10 : 3 personnes existantes + 4 nouvelles, aucune ne peut se connecter
    autres = db.scalars(select(User).where(User.is_superadmin.is_(False))).all()
    assert {u.name: u.email for u in autres} == {
        "Camille Martin": "camille.martin@exemple.fr",
        "Hugo Bernard": "hugo.bernard@exemple.fr",
        "Léa Dubois": "lea.dubois@exemple.fr",
        **NOUVEAUX,
    }
    assert all(u.password_hash is None for u in autres)


def test_l_existant_est_conserve(db, demo):
    # DEMO-04, DEMO-71 : l'ERP et le Portefeuille DSI sont ceux qu'attendent les tests d'interface
    dsi = _pf(db, "Portefeuille DSI")
    statuts = {b.name: b.portfolio_status for b in dsi.boards}
    assert statuts == {
        "Déploiement nouvel ERP": LINK_APPROVED,
        "Renouvellement parc PC": LINK_APPROVED,
        "Portail fournisseurs": LINK_PENDING,
    }
    erp = _board(db, "Déploiement nouvel ERP")
    assert erp.workspace.name == "Direction des opérations"
    assert [g.title for g in erp.groups] == ["Cadrage", "Paramétrage", "Formation & bascule"]
    assert len(_taches(erp)) == 9 and len(erp.items) == 12
    assert (erp.criticality, erp.override_resources, erp.start_date, erp.end_date) == (
        5, "red", date(2027, 1, 4), date(2027, 6, 30))
    pc, portail = _board(db, "Renouvellement parc PC"), _board(db, "Portail fournisseurs")
    assert (pc.criticality, pc.phase, pc.health, pc.start_date) == (3, "execution", "green", date(2027, 2, 1))
    assert (portail.phase, portail.health, portail.manager_id) == ("framing", "red", _user(db, "Léa Dubois").id)


def test_les_donnees_respectent_les_regles(db, demo):
    # DEMO-05 : chef de projet membre de l'espace, début avant fin, dépendances vers des tâches
    # créées avant (donc sans cycle) et du même projet
    for board in db.scalars(select(Board)).all():
        membres = _roles_ws(db, board.workspace)
        assert board.manager_id is not None
        assert db.get(User, board.manager_id).name in membres, board.name
        assert board.start_date < board.end_date, board.name
        chrono, dep, personne = _col(board, "timeline"), _col(board, "dependency"), _col(board, "person")
        ids = {i.id for i in board.items}
        for item in board.items:
            periode = item.values.get(chrono)
            if periode:
                assert periode["start"] <= periode["end"], item.name
            if item.is_milestone:
                assert periode["start"] == periode["end"], item.name
            for cible in item.values.get(dep, []):
                assert cible in ids and cible < item.id, item.name
            if personne in item.values:
                assert db.get(User, item.values[personne]).name in membres, item.name


# ─── Portefeuille DSI ───────────────────────────────────────────────────────


def _resume(board: Board):
    taches = _taches(board)
    dep = _col(board, "dependency")
    return (
        [g.title for g in board.groups],
        len(taches),
        sum(1 for t in taches if t.is_milestone),
        sum(1 for t in taches if t.values.get(dep)),
        Counter(t.values[_col(board, "status")] for t in taches),
    )


def test_renouvellement_parc_pc(db, demo):
    # DEMO-20 : 3 groupes, 9 tâches dont 2 jalons, des dépendances ; toutes en 2027 (DEMO-60)
    pc = _board(db, "Renouvellement parc PC")
    groupes, n, jalons, avec_deps, _ = _resume(pc)
    assert groupes == ["Inventaire", "Déploiement par site", "Reprise des anciens postes"]
    assert (n, jalons) == (9, 2) and avec_deps >= 1
    chrono, personne = _col(pc, "timeline"), _col(pc, "person")
    prevue, consommee = _col(pc, "load_planned"), _col(pc, "load_spent")
    for t in _taches(pc):
        assert personne in t.values, t.name
        assert pc.start_date.isoformat() <= t.values[chrono]["start"], t.name
        assert t.values[chrono]["end"] <= pc.end_date.isoformat(), t.name
        if not t.is_milestone:
            assert prevue in t.values and consommee in t.values, t.name


def test_portail_fournisseurs(db, demo):
    # DEMO-21 : 2 groupes, 5 tâches dont une bloquée, dans les dates du projet (DEMO-60)
    portail = _board(db, "Portail fournisseurs")
    groupes, n, _, _, statuts = _resume(portail)
    assert groupes == ["Cadrage", "Consultation éditeurs"]
    assert n == 5 and statuts["stuck"] == 1
    chrono = _col(portail, "timeline")
    assert all(t.values[chrono]["start"] >= "2027-03-01" for t in _taches(portail))


# ─── Portefeuille Achats ────────────────────────────────────────────────────


def test_espace_direction_des_achats(db, demo):
    # DEMO-30 : propriétaire, membres et lecteur
    ws = db.scalar(select(Workspace).where(Workspace.name == "Direction des achats"))
    assert _roles_ws(db, ws) == {
        "Administrateur": ROLE_OWNER, "Nadia Lefèvre": ROLE_MEMBER, "Thomas Garnier": ROLE_MEMBER,
        "Inès Moreau": ROLE_MEMBER, "Julien Roux": ROLE_VIEWER,
    }
    assert {b.name for b in ws.boards} == {*ACHATS_APPROUVES, "Centrale d'achats groupe",
                                          "Veille prix matières premières"}


def test_portefeuille_achats(db, demo):
    # DEMO-31 : nom, service, description et rôles
    pf = _pf(db, "Portefeuille Achats")
    assert (pf.service, pf.description) == ("Direction des achats", "Projets portés par la direction des achats")
    assert _roles_pf(db, pf) == {
        "Administrateur": PF_MANAGER, "Nadia Lefèvre": PF_MANAGER, "Thomas Garnier": PF_CONTRIBUTOR,
        "Inès Moreau": PF_CONTRIBUTOR, "Julien Roux": PF_VIEWER,
    }


def test_projets_du_portefeuille_achats(db, demo):
    # DEMO-32 : chaque ligne du tableau de la spec
    pf = _pf(db, "Portefeuille Achats")
    fiche = {
        b.name: (db.get(User, b.manager_id).name, b.phase,
                 (b.health, b.health_cost, b.health_time, b.health_resources),
                 b.priority, b.portfolio_status, b.criticality)
        for b in pf.boards
    }
    v, o, r = "green", "amber", "red"
    assert fiche == {
        "Refonte des contrats cadres": ("Thomas Garnier", "execution", (o, v, o, o), "high", LINK_APPROVED, 4),
        "Politique d'achats responsables": ("Inès Moreau", "framing", (v, v, v, v), "medium", LINK_APPROVED, 3),
        "Dématérialisation des factures fournisseurs":
            ("Thomas Garnier", "execution", (r, r, r, o), "critical", LINK_APPROVED, 5),
        "Rationalisation du panel fournisseurs": ("Inès Moreau", "closing", (v, v, v, v), "low", LINK_APPROVED, 2),
        "Audit des fournisseurs critiques": ("Inès Moreau", "done", (v, v, v, v), "low", LINK_APPROVED, 1),
        "Centrale d'achats groupe": ("Nadia Lefèvre", "idea", (v, v, v, v), "medium", LINK_PENDING, None),
        "Veille prix matières premières": ("Inès Moreau", "on_hold", (o, v, v, v), "low", LINK_REJECTED, None),
    }
    # Ensemble : toutes les phases sauf « En pause » (portée par le projet refusé), toutes les
    # couleurs, toutes les priorités, tous les statuts de rattachement
    dans_pf = [b for b in pf.boards if b.portfolio_status != LINK_REJECTED]
    assert {b.phase for b in dans_pf} == {"idea", "framing", "execution", "closing", "done"}
    assert {b.priority for b in dans_pf} == {"low", "medium", "high", "critical"}
    assert {c for b in dans_pf for c in (b.health, b.health_cost, b.health_time, b.health_resources)} == {v, o, r}
    assert {b.portfolio_status for b in pf.boards} == {LINK_APPROVED, LINK_PENDING, LINK_REJECTED}


def test_fiches_projet_achats(db, demo):
    # DEMO-33 : commanditaire, dates, budget, commentaire de météo si elle n'est pas verte
    for b in _pf(db, "Portefeuille Achats").boards:
        assert b.sponsor and b.start_date and b.end_date, b.name
        assert b.budget is not None and b.spent is not None, b.name
        if {b.health, b.health_cost, b.health_time, b.health_resources} != {"green"}:
            assert b.health_comment, b.name


def test_projet_en_retard(db, demo):
    # DEMO-34 : le 13/12/2026, la dématérialisation (fin le 03/12/2026) est en retard,
    # avec au moins deux tâches en retard
    b = _board(db, "Dématérialisation des factures fournisseurs")
    assert b.end_date == date(2026, 12, 3)
    ind = project_indicators(b, JOUR)
    assert ind["late"] is True
    assert ind["items_overdue"] >= 2


def test_surcharge_ressources(db, demo):
    # DEMO-35 : surcharge « Ressources » en rouge, les autres axes non surchargés
    b = _board(db, "Refonte des contrats cadres")
    assert (b.override_health, b.override_cost, b.override_time, b.override_resources) == (None, None, None, "red")
    assert b.override_comment == "Juriste partagé avec trois autres projets"


def test_rattachement_refuse(db, demo):
    # DEMO-36 : refusé avec un motif, absent des projets approuvés et des demandes en attente
    b = _board(db, "Veille prix matières premières")
    assert (b.portfolio_status, b.phase, db.get(User, b.manager_id).name) == (LINK_REJECTED, "on_hold", "Inès Moreau")
    assert b.portfolio_note


def test_contenu_des_projets_approuves(db, demo):
    # DEMO-40 : 2 à 4 groupes de couleurs différentes, 6 à 12 tâches complètes
    for nom in ACHATS_APPROUVES:
        b = _board(db, nom)
        assert 2 <= len(b.groups) <= 4, nom
        assert len({g.color for g in b.groups}) == len(b.groups), nom
        taches = _taches(b)
        assert 6 <= len(taches) <= 12, nom
        cles = [_col(b, k) for k in ("status", "person", "timeline")]
        charge = [_col(b, k) for k in ("load_planned", "load_spent")]
        for t in taches:
            assert all(k in t.values for k in cles), t.name
            if not t.is_milestone:
                assert all(k in t.values for k in charge), t.name


def test_variete_des_taches(db, demo):
    # DEMO-41 : les quatre statuts, au moins 3 jalons, 5 dépendances, 2 tâches avec sous-éléments
    statuts, jalons, dependances, parents = Counter(), 0, 0, set()
    for nom in ACHATS_APPROUVES:
        b = _board(db, nom)
        for t in _taches(b):
            statuts[t.values[_col(b, "status")]] += 1
            jalons += t.is_milestone
            dependances += len(t.values.get(_col(b, "dependency"), []))
        parents |= {i.parent_id for i in b.items if i.parent_id}
    assert set(statuts) == {"todo", "doing", "stuck", "done"}
    assert jalons >= 3 and dependances >= 5 and len(parents) >= 2


def test_avancement_varie(db, demo):
    # DEMO-42 : panel ≥ 80 %, achats responsables ≤ 20 %, audit terminé à 100 %
    def avancement(nom):
        return project_indicators(_board(db, nom), JOUR)["progress"]

    assert avancement("Rationalisation du panel fournisseurs") >= 0.8
    assert avancement("Politique d'achats responsables") <= 0.2
    assert avancement("Audit des fournisseurs critiques") == 1.0


def test_centrale_d_achats(db, demo):
    # DEMO-43 : un seul groupe de 3 tâches « À faire »
    b = _board(db, "Centrale d'achats groupe")
    assert len(b.groups) == 1
    assert [t.values[_col(b, "status")] for t in _taches(b)] == ["todo"] * 3


def test_modele_appel_d_offres(db, demo, login):
    # DEMO-50 : modèle personnel de Thomas Garnier + copie approuvée dans le Portefeuille Achats ;
    # l'administrateur (membre du portefeuille) crée un projet à partir de ce modèle
    modeles = db.scalars(select(Template).where(Template.name == "Appel d'offres type")).all()
    thomas = _user(db, "Thomas Garnier")
    assert all(t.author_id == thomas.id and t.kind == "project" for t in modeles)
    assert sorted((t.portfolio_id is not None, t.status) for t in modeles) == [(False, None), (True, LINK_APPROVED)]
    assert [g["title"] for g in modeles[0].content["groups"]] == [
        "Expression du besoin", "Consultation", "Analyse des offres", "Attribution"]
    # Le projet de travail qui a servi à photographier le modèle n'existe plus
    assert _board(db, "Appel d'offres type") is None

    c = login("admin@exemple.fr")
    catalogue = c.get("/api/templates").json()
    achats = next(p for p in catalogue["portfolios"] if p["name"] == "Portefeuille Achats")
    modele = next(t for t in achats["templates"] if t["name"] == "Appel d'offres type")
    ws = db.scalar(select(Workspace).where(Workspace.name == "Direction des achats"))
    r = c.post(f"/api/workspaces/{ws.id}/boards", json={"name": "AO nettoyage des locaux", "template_id": modele["id"]})
    assert r.status_code == 201, r.text
    db.expire_all()
    nouveau = _board(db, "AO nettoyage des locaux")
    assert [g.title for g in nouveau.groups] == ["Expression du besoin", "Consultation", "Analyse des offres", "Attribution"]
    assert len(_taches(nouveau)) == 8


def test_dates_relatives_au_jour_du_peuplement(db, make_user):
    # DEMO-60 : les projets Achats suivent le jour du peuplement, l'existant reste en 2027
    make_user("admin@exemple.fr", "Administrateur", superadmin=True)
    autre_jour = date(2027, 5, 1)
    seed_demo(db, today=autre_jour)
    db.expire_all()
    factures = _board(db, "Dématérialisation des factures fournisseurs")
    assert (factures.start_date, factures.end_date) == (autre_jour - timedelta(days=200), autre_jour - timedelta(days=10))
    assert _board(db, "Déploiement nouvel ERP").start_date == date(2027, 1, 4)
    # Des tâches passées, en cours et à venir par rapport au jour du peuplement
    contrats = _board(db, "Refonte des contrats cadres")
    chrono, jour = _col(contrats, "timeline"), autre_jour.isoformat()
    periodes = [t.values[chrono] for t in _taches(contrats)]
    assert any(p["end"] < jour for p in periodes)
    assert any(p["start"] <= jour <= p["end"] for p in periodes)
    assert any(p["start"] > jour for p in periodes)


# ─── Modèles de l'administrateur (complément) ───────────────────────────────


def test_modele_de_groupe_de_l_administrateur(db, demo, login):
    # DEMO-51 : « Revue juridique d'un contrat » est dans « Mes modèles » de l'administrateur et
    # dans la liste « + Groupe → Depuis un modèle… » ; l'appliquer à l'ERP ajoute le groupe
    c = login("admin@exemple.fr")
    mes = c.get("/api/templates/mine").json()
    assert [(t["kind"], t["name"]) for t in mes["templates"]] == [
        ("project", "Déploiement de postes de travail"), ("group", "Revue juridique d'un contrat")]
    groupes = c.get("/api/templates", params={"kind": "group"}).json()
    modele = next(t for t in groupes["mine"] if t["name"] == "Revue juridique d'un contrat")
    erp = _board(db, "Déploiement nouvel ERP")
    r = c.post(f"/api/boards/{erp.id}/groups/from-template", json={"template_id": modele["id"]})
    assert r.status_code == 201, r.text
    db.expire_all()
    erp = _board(db, "Déploiement nouvel ERP")
    groupe = next(g for g in erp.groups if g.title == "Revue juridique d'un contrat")
    taches = [i for i in erp.items if i.group_id == groupe.id and i.parent_id is None]
    sous = [i for i in erp.items if i.group_id == groupe.id and i.parent_id is not None]
    assert [t.name for t in taches] == ["Relecture des clauses", "Avis du juriste", "Validation juridique"]
    assert [t.is_milestone for t in taches] == [False, False, True]
    assert len(sous) == 3
    dep = _col(erp, "dependency")
    assert taches[1].values[dep] == [taches[0].id] and taches[2].values[dep] == [taches[1].id]


def test_modele_de_projet_de_l_administrateur(db, demo, login):
    # DEMO-52 : photographie du parc PC, proposée au Portefeuille DSI et approuvée d'office ;
    # visible dans « Mes propositions » et dans la section « Modèles » du Portefeuille DSI
    c = login("admin@exemple.fr")
    dsi = _pf(db, "Portefeuille DSI")
    propositions = c.get("/api/templates/mine").json()["proposals"]
    assert [(t["name"], t["portfolio_name"], t["status"]) for t in propositions] == [
        ("Déploiement de postes de travail", "Portefeuille DSI", "approved")]
    du_portefeuille = c.get(f"/api/portfolios/{dsi.id}/templates").json()
    assert [(t["name"], t["status"]) for t in du_portefeuille] == [("Déploiement de postes de travail", "approved")]
    modele = db.scalar(select(Template).where(Template.portfolio_id == dsi.id))
    assert [g["title"] for g in modele.content["groups"]] == [
        "Inventaire", "Déploiement par site", "Reprise des anciens postes"]
    assert sum(len(g["items"]) for g in modele.content["groups"]) == 9


def test_proposition_en_attente(db, demo, login):
    # DEMO-53 : le gestionnaire voit « Questionnaire fournisseur » en attente sur le Portefeuille
    # Achats, mais il n'est pas proposé à la création tant qu'il n'est pas approuvé
    c = login("admin@exemple.fr")
    achats = _pf(db, "Portefeuille Achats")
    du_portefeuille = c.get(f"/api/portfolios/{achats.id}/templates").json()
    attente = [t for t in du_portefeuille if t["status"] == "pending"]
    assert [(t["kind"], t["name"], t["author"]["name"]) for t in attente] == [
        ("group", "Questionnaire fournisseur", "Inès Moreau")]
    catalogue = c.get("/api/templates", params={"kind": "group"}).json()
    noms = [t["name"] for p in catalogue["portfolios"] for t in p["templates"]]
    assert "Questionnaire fournisseur" not in noms
    # Le modèle personnel d'Inès Moreau existe à côté de la proposition (MOD-20)
    ines = _user(db, "Inès Moreau")
    perso = db.scalars(select(Template).where(Template.author_id == ines.id, Template.portfolio_id.is_(None))).all()
    assert [t.name for t in perso] == ["Questionnaire fournisseur"]
