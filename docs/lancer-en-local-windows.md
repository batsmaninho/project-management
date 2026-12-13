# Lancer le site sur son PC Windows

Ce guide permet d'ouvrir l'application dans le navigateur de son propre PC, à l'adresse http://localhost:8000.
Le site tourne seulement sur ce PC, et seulement quand on le lance : il n'est pas accessible depuis l'extérieur.

## Prérequis (une seule fois)

1. **Docker Desktop** : le télécharger sur https://www.docker.com/products/docker-desktop/ et l'installer.
   Accepter l'option **WSL 2** si l'installateur la propose, puis redémarrer le PC si demandé.
   Lancer Docker Desktop et attendre que la baleine en bas à gauche indique **« Engine running »**.
2. **Git** : https://git-scm.com/download/win (options par défaut).
3. **Récupérer le projet**, dans PowerShell :

   ```powershell
   cd $HOME\Documents
   git clone https://github.com/batsmaninho/project-management.git
   cd project-management
   ```

4. **Créer le fichier de configuration** `.env` à partir de l'exemple :

   ```powershell
   Copy-Item .env.example .env
   notepad .env
   ```

   Dans le Bloc-notes, modifier au moins ces deux lignes, puis enregistrer :

   ```ini
   INITIAL_ADMIN_EMAIL=ton-adresse@exemple.fr
   INITIAL_ADMIN_PASSWORD=un-mot-de-passe-long
   ```

   Laisser `SEED_DEMO=true` pour avoir deux espaces et deux portefeuilles de démonstration complets au premier démarrage.
   Ils ne sont créés que sur une base vide : pour les recréer, il faut effacer la base (`docker compose down -v`,
   ce qui supprime **toutes** les données), puis relancer.
   Le fichier `.env` reste sur le PC : il n'est jamais envoyé sur GitHub.

## Lancer le site

Docker Desktop doit être démarré. Dans PowerShell, depuis le dossier `project-management` :

```powershell
docker compose up --build -d
```

La première fois, la construction prend quelques minutes. Ensuite, ouvrir **http://localhost:8000** et se connecter avec l'adresse et le mot de passe choisis dans `.env`.

## Arrêter le site

```powershell
docker compose down
```

Les données sont conservées : elles seront là au prochain lancement.

## Mettre à jour après une fusion sur GitHub

```powershell
git pull
docker compose up --build -d
```

Les migrations de la base s'appliquent automatiquement au démarrage.

## Repartir d'une base vide

Utile après un changement de schéma pendant la phase exploratoire. **Efface toutes les données locales** :

```powershell
docker compose down -v
docker compose up --build -d
```

## En cas de problème

- **« Cannot connect to the Docker daemon »** ou erreur `pipe/docker_engine` : Docker Desktop n'est pas démarré. Le lancer et attendre « Engine running ».
- **« port is already allocated »** sur le port 8000 : un autre programme l'utilise. Le fermer, ou remplacer `"127.0.0.1:8000:8000"` par `"127.0.0.1:8080:8000"` dans `docker-compose.yml` et ouvrir http://localhost:8080.
- **Impossible de se connecter** : vérifier l'adresse et le mot de passe dans `.env`. Ils ne servent qu'à créer l'administrateur **au premier démarrage** : pour les changer ensuite, repartir d'une base vide (voir plus haut).
- **Voir ce qui se passe** : `docker compose logs -f app` (Ctrl+C pour quitter).
