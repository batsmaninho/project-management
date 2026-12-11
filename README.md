# Project

Outil interne de gestion de projets pour ETI : tableaux type Monday, vue Kanban
et **vue portefeuille projets**.

Le développement suit la méthode **SDD** : les spécifications dans [`specs/`](specs/README.md) font foi.

## Démarrer en local

```bash
cp .env.example .env      # puis adapter les valeurs
docker compose up --build
```

- API : http://localhost:8000/api/health
- Documentation de l'API (hors production) : http://localhost:8000/api/docs
- Connexion avec `INITIAL_ADMIN_EMAIL` / `INITIAL_ADMIN_PASSWORD`.
- `SEED_DEMO=true` crée un espace et un projet de démonstration au premier démarrage.

## Tests

```bash
cd backend
python -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
.venv/bin/pytest
```

Les tests utilisent une base PostgreSQL `app_test` (variable `DATABASE_URL`).

## État

| Partie | État |
|---|---|
| API (connexion locale, espaces, droits, tableaux, portefeuille, export, audit) | ✅ |
| Interface React | ⏳ spec [010-interface](specs/010-interface.md) en brouillon |
| Connexion Entra ID | ⏳ spec [001](specs/001-authentification.md) |
