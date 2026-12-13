# Project

Outil interne de gestion de projets pour ETI : tableaux façon Monday, vue Kanban,
fiche projet avec météo, et **portefeuilles de projets par service**.

Le développement suit la méthode **SDD** : les spécifications dans [`specs/`](specs/README.md) font foi.

![Portefeuille](docs/captures/2-portefeuille.png)

## Démarrer

```bash
cp .env.example .env      # puis adapter les valeurs
docker compose up --build
```

Ouvrir http://localhost:8000 et se connecter avec `INITIAL_ADMIN_EMAIL` / `INITIAL_ADMIN_PASSWORD`.

Sous Windows, pas à pas : [docs/lancer-en-local-windows.md](docs/lancer-en-local-windows.md).

- `SEED_DEMO=true` crée au premier démarrage, sur une base vide, deux espaces et deux portefeuilles de démonstration complets (DSI et Achats, spec 016).
- Phase exploratoire : après un changement de schéma, `docker compose down -v` repart d'une base vide.
- Derrière un proxy d'entreprise ou un registre interne : voir les options en tête de `backend/Dockerfile`
  (certificat via `--secret id=extra_ca`, images de base via `--build-arg NODE_IMAGE=… PYTHON_IMAGE=…`).

## Développer

```bash
# API (port 8000) — nécessite PostgreSQL, voir DATABASE_URL
cd backend && python -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
.venv/bin/alembic upgrade head && .venv/bin/uvicorn app.main:app --reload

# Interface (port 5173, relaie /api vers le port 8000)
cd frontend && npm install && npm run dev
```

Tests de l'API : `cd backend && .venv/bin/pytest` (base PostgreSQL `app_test`).

## Qualité du code

[MegaLinter](https://megalinter.io) analyse le dépôt (Python, CSS, Markdown, Docker, secrets, vulnérabilités
des dépendances) selon `.mega-linter.yml`, sans rien modifier. Depuis la racine du dépôt (Docker requis) :

```bash
docker run --rm -v "$(pwd):/tmp/lint" ghcr.io/oxsecurity/megalinter-cupcake:v9.0.0
```

Les rapports sont écrits dans `megalinter-reports/` (ignoré par git). Sous PowerShell, remplacer `$(pwd)` par `${PWD}`.

Sur GitHub, chaque pull request n'analyse que les fichiers qu'elle modifie. Pour analyser tout le dépôt :
onglet **Actions**, workflow **MegaLinter**, bouton **Run workflow**.

## Tests

- **Back-end** (API, calculs, droits) : `docker compose run --rm tests`.
- **Interface** (`frontend/e2e`, [Playwright](https://playwright.dev)) : un vrai navigateur pilote l'application
  complète, sur une base jetable remplie avec les données de démonstration. Chaque test porte dans son titre
  l'exigence qu'il vérifie et se lit comme un scénario (« le lecteur voit le projet mais ne peut rien modifier »).

```bash
docker compose run --rm --build e2e
```

Après une modification de l'application, repartir d'une application reconstruite et d'une base neuve :
`docker compose --profile tests rm -sf app-e2e db-e2e`, puis relancer la commande ci-dessus.
Les deux séries de tests tournent aussi sur GitHub à chaque pull request.

## Captures

| | |
|---|---|
| ![Tableau](docs/captures/3-projet-tableau.png) | ![Kanban](docs/captures/4-projet-kanban.png) |
| ![Fiche projet](docs/captures/5-fiche-projet.png) | ![Évaluation](docs/captures/6-evaluation.png) |

## État

| Partie | État |
|---|---|
| API : connexion locale, espaces, droits, tableaux, portefeuilles, météo, export, audit | ✅ |
| Interface React v0 (spec 010) | ✅ |
| Sous-éléments, charge en jours-homme, chronologie, jalons, dépendances, Gantt du projet et fenêtre d'impact (specs 011 à 013) | ✅ |
| Connexion Entra ID | ⏳ spec [001](specs/001-authentification.md) |
| Journal de la plateforme pour les administrateurs (spec 005) | ✅ |

Avant une mise en production : voir [docs/avant-mise-en-production.md](docs/avant-mise-en-production.md).
