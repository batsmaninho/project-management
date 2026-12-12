# Mise en ligne de démonstration sur Fly.io

Spec : [specs/014-deploiement-fly.md](specs/014-deploiement-fly.md).
C'est un environnement de **démonstration**, avec des données fictives. L'hébergement définitif reste à décider avec la DSI (VIS-13).

Adresse : **https://project-eti.fly.dev**. Le navigateur demande d'abord l'identifiant et le mot de passe **du site**, puis l'application affiche sa propre page de connexion.

## Prérequis (une seule fois)

1. Créer un compte sur https://fly.io (carte bancaire demandée).
2. Installer flyctl : https://fly.io/docs/flyctl/install/
   - Windows : `winget install flyctl`, ou dans PowerShell :
     `iwr https://fly.io/install.ps1 -useb | iex`
3. Se connecter : `flyctl auth login`

Toutes les commandes se lancent **depuis la racine du dépôt** (là où se trouve `fly.toml`).

## Premier déploiement

### 1. Créer l'application

```bash
flyctl apps create project-eti
```

Si le nom est déjà pris, en choisir un autre et le reporter dans `fly.toml` (ligne `app =`).

### 2. Créer la base PostgreSQL et la relier

```bash
flyctl postgres create --name project-eti-db --region cdg
```

Si flyctl propose plusieurs offres, choisir **« Fly Postgres »** (base gérée par nous, la moins chère), et la configuration la plus petite (une seule machine, « Development »). Noter le mot de passe affiché.

```bash
flyctl postgres attach project-eti-db --app project-eti
```

Cette commande crée la base et range automatiquement son adresse dans le secret `DATABASE_URL`. L'application accepte l'adresse en `postgres://…` fournie par Fly.io (FLY-12).

### 3. Ranger les secrets

Ne jamais mettre les secrets dans `fly.toml` ni sur GitHub.

```bash
flyctl secrets set --app project-eti \
  SECRET_KEY=$(openssl rand -hex 32) \
  SITE_USER=demo \
  SITE_PASSWORD='<mot de passe du site, long>' \
  INITIAL_ADMIN_EMAIL=<ton e-mail> \
  INITIAL_ADMIN_PASSWORD='<mot de passe administrateur, long>'
```

- `SITE_USER` / `SITE_PASSWORD` : identifiant et mot de passe demandés par le navigateur avant tout accès (FLY-32). Ils sont à donner aux personnes à qui tu montres le site.
- `INITIAL_ADMIN_*` : ton compte administrateur dans l'application, créé au premier démarrage (FLY-31).

Sous Windows sans `openssl`, générer la clé avec :
`python -c "import secrets; print(secrets.token_hex(32))"`

### 4. Déployer

```bash
flyctl deploy
```

Fly.io construit l'image Docker et la démarre. Au démarrage, les migrations sont appliquées, puis les projets d'exemple sont créés. Compter quelques minutes la première fois.

### 5. Vérifier

```bash
flyctl status          # état de l'application
flyctl logs            # journaux
flyctl open            # ouvre https://project-eti.fly.dev dans le navigateur
```

## Redéploiements

Après chaque fusion sur `main` que tu veux mettre en ligne :

```bash
git pull
flyctl deploy
```

## Commandes utiles

```bash
flyctl logs                               # journaux en continu
flyctl ssh console                        # terminal dans la machine de l'application
flyctl secrets list                       # secrets définis (sans leur valeur)
flyctl secrets set SITE_PASSWORD='…'      # changer le mot de passe du site (redémarre l'application)
flyctl postgres connect -a project-eti-db # console SQL de la base
```

## Sauvegardes

La base « Fly Postgres » est gérée par nous : Fly.io ne garantit pas les sauvegardes (FLY-04). Pour une démonstration avec des données fictives, c'est acceptable. Pour faire une copie à la main :

```bash
flyctl proxy 15432:5432 -a project-eti-db
# dans un autre terminal :
pg_dump "postgresql://postgres:<mot de passe de l'étape 2>@localhost:15432/project_eti" > sauvegarde.sql
```

## En cas de problème

- **L'application ne démarre pas** : `flyctl logs`. Le message « SECRET_KEY doit être définie en production » ou « SITE_USER et SITE_PASSWORD doivent être définis ensemble » indique un secret manquant (étape 3).
- **Le navigateur redemande sans cesse le mot de passe du site** : vérifier `SITE_USER` et `SITE_PASSWORD` avec `flyctl secrets list`, et les redéfinir si besoin.
