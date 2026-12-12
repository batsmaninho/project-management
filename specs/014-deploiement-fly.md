# 014 — Mise en ligne de démonstration sur Fly.io

Statut : **Implémentée** (validée par le propriétaire le 12/12/2026)

Objectif : pouvoir ouvrir l'application dans un navigateur, à une adresse publique, pour la montrer et la tester, en suivant la même méthode que pour Clario.
Ce n'est **pas** l'hébergement cible : celui-ci reste à décider avec la DSI (VIS-13).

## Hébergement

- FLY-01 : L'application est déployée sur **Fly.io**, région **Paris (`cdg`)**, pour que les données restent en France (VIS-14).
- FLY-02 : On déploie **l'image Docker existante** (`backend/Dockerfile`) sans la modifier. Les migrations Alembic sont appliquées à chaque démarrage, comme aujourd'hui.
- FLY-03 : Un fichier `fly.toml` à la racine du dépôt décrit l'application : nom, région, port 8000, HTTPS obligatoire, vérification de santé sur `/api/health`, une machine toujours allumée.
- FLY-04 : La base est une **base PostgreSQL « Fly Postgres »** (gérée par nous, sauvegardes à notre charge), dans la même région, reliée à l'application avec `flyctl postgres attach`.
- FLY-05 : Nom de l'application : **`project-eti`**, soit l'adresse `https://project-eti.fly.dev`.

## Configuration et secrets

- FLY-10 : `fly.toml` contient seulement les réglages non secrets : `APP_ENV=production`, `AUTH_MODE=local`, `SEED_DEMO=true` (projets d'exemple créés au premier démarrage, base vide).
- FLY-11 : Les secrets sont rangés dans Fly.io (`flyctl secrets set`), **jamais dans le dépôt** : `SECRET_KEY`, `DATABASE_URL`, `INITIAL_ADMIN_EMAIL`, `INITIAL_ADMIN_PASSWORD`, `SITE_USER`, `SITE_PASSWORD` (FLY-32).
- FLY-12 : L'application démarre même si l'adresse de base de données fournie par Fly.io commence par `postgres://` : elle la convertit pour SQLAlchemy (`postgresql+psycopg://`).

## Déploiement

- FLY-20 : Le déploiement se fait **à la main**, depuis le poste du propriétaire, avec `flyctl deploy`, comme pour Clario. Pas de déploiement automatique depuis GitHub.
- FLY-21 : Un guide `DEPLOY.md` à la racine du dépôt décrit, en français : les prérequis (compte Fly.io, flyctl), le premier déploiement pas à pas (application, base, secrets, déploiement, vérification), les redéploiements et les commandes utiles.

## Accès

- FLY-30 : L'adresse est publique, mais **pas d'accès extérieur sans mot de passe** : avant même la page de connexion de l'application (spec 001), le navigateur demande un identifiant et un mot de passe de site (FLY-32).
- FLY-31 : Le premier administrateur est créé au démarrage à partir des secrets `INITIAL_ADMIN_*`.
- FLY-32 : **Protection du site** : si `SITE_USER` et `SITE_PASSWORD` sont définis, toute requête doit porter cet identifiant et ce mot de passe (authentification HTTP « Basic »). Sinon, réponse 401 et le navigateur affiche sa fenêtre de saisie. Seule exception : `/api/health`, pour la vérification de santé de Fly.io. Si ces variables ne sont pas définies (développement, tests), rien ne change.
- FLY-33 : En production (`APP_ENV=production`), l'application refuse de démarrer si un seul des deux est défini.
- FLY-34 : La comparaison de l'identifiant et du mot de passe se fait en temps constant.

## Hors périmètre

- Hébergement de production chez le client (VIS-13).
- Déploiement automatique depuis GitHub, environnements multiples (recette / production).
- Nom de domaine personnalisé.

## Décisions (12/12/2026)

1. Base PostgreSQL gérée par nous (« Fly Postgres ») : FLY-04.
2. Données de démonstration activées : FLY-10.
3. Nom de l'application `project-eti` : FLY-05.
4. Fly.io (société américaine, données à Paris) acceptable pour une démonstration avec des données fictives : aucune donnée réelle n'y est saisie.
5. Pas d'accès extérieur sans mot de passe : FLY-30, FLY-32 à FLY-34.
