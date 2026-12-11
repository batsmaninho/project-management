# CLAUDE.md — Project (outil de gestion de projets pour ETI)

## Méthode : SDD (Spec-Driven Development)

- Les spécifications sont dans `specs/` et **font foi**. Les lire avant toute modification.
- Ne coder que ce qui est dans une spec au statut `Validée` (ou `Implémentée` pour une correction).
- Une spec en `Brouillon` ne se code pas : proposer des modifications de la spec à la place.
- Si une spec est floue ou contradictoire : s'arrêter et poser la question. La réponse va d'abord dans la spec.
- Le propriétaire du projet modifie lui-même les `.md` : relire la spec concernée au début de chaque session, elle a pu changer.
- Chaque test cite l'identifiant de l'exigence qu'il vérifie (ex. `# PORT-10`).
- Après implémentation, passer le statut de la spec à `Implémentée` et mettre à jour `specs/README.md`.

## Stack

- Back-end : FastAPI + SQLAlchemy 2 + Alembic + PostgreSQL (`backend/`)
- Interface : React + TypeScript + Vite (`frontend/`)
- Livraison : image Docker unique, `docker compose` pour le développement

## Commandes

- Tests back-end : `cd backend && pytest`
- Migrations : `cd backend && alembic revision --autogenerate -m "..."` puis `alembic upgrade head`
- Lancer l'API : `cd backend && uvicorn app.main:app --reload`
- Interface en développement : `cd frontend && npm run dev` (vérification des types : `npx tsc -b`)
- Tout lancer : `docker compose up --build`

## Règles

- Toute route vérifie les droits via `app/api/deps.py` (`check_workspace`, `get_board_checked`).
- Toute modification de données écrit une entrée d'audit (`audit(...)`).
- Pas de modification de schéma sans migration Alembic.
- Textes de l'interface et messages d'erreur en français.

## Git et pull requests

- Le propriétaire fusionne lui-même sur GitHub ; il connaît GitLab (merge requests).
- Pour chaque lot de travail poussé, **Claude ouvre lui-même la pull request** vers `main` avec un **titre parlant**, décrivant les changements, jamais le simple nom de la branche. La description donne l'objet, les changements, les exigences concernées (ex. DEP-06) et les vérifications faites.
- Une branche déjà fusionnée ne reçoit plus de commits : repartir d'une nouvelle branche créée depuis `main` à jour, puis ouvrir une nouvelle pull request.
