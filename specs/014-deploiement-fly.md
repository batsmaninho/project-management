# 014 — Mise en ligne de démonstration sur Fly.io

Statut : **Brouillon**

Objectif : pouvoir ouvrir l'application dans un navigateur, à une adresse publique, pour la montrer et la tester, en suivant la même méthode que pour Clario.
Ce n'est **pas** l'hébergement cible : celui-ci reste à décider avec la DSI (VIS-13).

## Hébergement

- FLY-01 : L'application est déployée sur **Fly.io**, région **Paris (`cdg`)**, pour que les données restent en France (VIS-14).
- FLY-02 : On déploie **l'image Docker existante** (`backend/Dockerfile`) sans la modifier. Les migrations Alembic sont appliquées à chaque démarrage, comme aujourd'hui.
- FLY-03 : Un fichier `fly.toml` à la racine du dépôt décrit l'application : nom, région, port 8000, HTTPS obligatoire, vérification de santé sur `/api/health`, une machine toujours allumée.
- FLY-04 : La base est une **base PostgreSQL hébergée sur Fly.io**, dans la même région, reliée à l'application.

## Configuration et secrets

- FLY-10 : `fly.toml` contient seulement les réglages non secrets : `APP_ENV=production`, `AUTH_MODE=local`.
- FLY-11 : Les secrets sont rangés dans Fly.io (`flyctl secrets set`), **jamais dans le dépôt** : `SECRET_KEY`, `DATABASE_URL`, `INITIAL_ADMIN_EMAIL`, `INITIAL_ADMIN_PASSWORD`.
- FLY-12 : L'application démarre même si l'adresse de base de données fournie par Fly.io commence par `postgres://` : elle la convertit pour SQLAlchemy (`postgresql+psycopg://`).

## Déploiement

- FLY-20 : Le déploiement se fait **à la main**, depuis le poste du propriétaire, avec `flyctl deploy`, comme pour Clario. Pas de déploiement automatique depuis GitHub.
- FLY-21 : Un guide `DEPLOY.md` à la racine du dépôt décrit, en français : les prérequis (compte Fly.io, flyctl), le premier déploiement pas à pas (application, base, secrets, déploiement, vérification), les redéploiements et les commandes utiles.

## Accès

- FLY-30 : Le site est accessible à toute personne qui a l'adresse ; seule la connexion de l'application protège les données (spec 001).
- FLY-31 : Le premier administrateur est créé au démarrage à partir des secrets `INITIAL_ADMIN_*`.

## Hors périmètre

- Hébergement de production chez le client (VIS-13).
- Déploiement automatique depuis GitHub, environnements multiples (recette / production).
- Nom de domaine personnalisé.

## Questions ouvertes

1. **Base PostgreSQL** : Fly.io propose une base gérée par Fly (« Managed Postgres », sauvegardes et maintenance assurées, plus chère) ou une base que l'on gère soi-même (« Fly Postgres », moins chère, sauvegardes à notre charge). Pour une démonstration, la seconde suffit. Laquelle ?
2. **Données de démonstration** : faut-il activer `SEED_DEMO` pour que le site contienne des projets d'exemple dès le premier démarrage ?
3. **Nom de l'application** (et donc de l'adresse `https://<nom>.fly.dev`) : proposition `project-eti`.
4. **Fly.io est une société américaine**, même si les données sont stockées à Paris. Pour une démonstration avec des données fictives, est-ce acceptable au regard de VIS-14 ?
