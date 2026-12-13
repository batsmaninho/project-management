# CLAUDE.md — Project (outil de gestion de projets pour ETI)

## Méthode : SDD (Spec-Driven Development)

- Les spécifications sont dans `specs/` et **font foi**. Les lire avant toute modification.
- Ne coder que ce qui est dans une spec au statut `Validée` (ou `Implémentée` pour une correction).
- Une spec en `Brouillon` ne se code pas : proposer des modifications de la spec à la place.
- Si une spec est floue ou contradictoire : s'arrêter et poser la question. La réponse va d'abord dans la spec.
- Le propriétaire du projet modifie lui-même les `.md` : relire la spec concernée au début de chaque session, elle a pu changer.
- Chaque test cite l'identifiant de l'exigence qu'il vérifie (ex. `# PORT-10`).
- Après implémentation, passer le statut de la spec à `Implémentée` et mettre à jour `specs/README.md`.

## Tests : traçabilité et preuve

Le propriétaire ne relit pas le code : il valide les specs, puis teste dans l'interface après fusion. Les tests sont donc le seul filet contre les régressions, et il doit pouvoir les juger **en lisant du français**.

- **Traçabilité** : `python scripts/tracabilite.py` doit passer avant toute PR. Toute exigence d'une spec doit être citée dans un test, sauf la vision (VIS-*), le hors-périmètre, et les lacunes connues de `specs/exigences-sans-test.txt`.
- Cette liste ne fait que raccourcir : une exigence qui reçoit un test en est retirée. Y ajouter une exigence demande une raison écrite et l'accord du propriétaire.
- **Section « Ce que vérifient les tests »** dans la description de chaque PR qui ajoute ou modifie des tests sur un **sujet sensible** : droits d'accès, connexion et sécurité, export, calculs (planning, avancement, météo, charge), suppressions et duplications. Pour chaque exigence :
  - le scénario du test en français, avec des valeurs précises (qui fait quoi, résultat attendu) ;
  - ce que la spec dit et que le test **ne vérifie pas**, dit franchement ;
  - la **preuve par la casse** : casser volontairement le code de l'exigence, constater que le test échoue, puis remettre le code. Indiquer le résultat.
- Les PR qui ne touchent que l'affichage n'ont pas cette section : elles sont vérifiées dans le navigateur, avec une capture, avant d'ouvrir la PR.

## Stack

- Back-end : FastAPI + SQLAlchemy 2 + Alembic + PostgreSQL (`backend/`)
- Interface : React + TypeScript + Vite (`frontend/`)
- Livraison : image Docker unique, `docker compose` pour le développement

## Commandes

- Tests back-end : `docker compose run --rm tests` (base de test séparée, en mémoire ; la base de démonstration n'est pas touchée). Après un changement de `requirements*.txt` : `docker compose build tests`. Arrêter la base de test : `docker compose rm -sf db-test`. Sans Docker : `cd backend && pytest`, avec un PostgreSQL `app_test` sur `localhost:5432`.
- Traçabilité spec ↔ tests : `python scripts/tracabilite.py` (`--detail` liste les exigences sans test)
- Migrations : `cd backend && alembic revision --autogenerate -m "..."` puis `alembic upgrade head`
- Lancer l'API : `cd backend && uvicorn app.main:app --reload`
- Tests d'interface (Playwright, `frontend/e2e`) : `docker compose run --rm --build e2e` (application complète sur une base jetable, données de démonstration). Après un changement de l'application : `docker compose --profile tests rm -sf app-e2e db-e2e`, puis relancer. Une seule spec : ajouter `npx playwright test <fichier>` à la commande.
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
