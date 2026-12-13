# Points à lever avant une mise en production

Ce document liste ce qu'il reste à faire avant d'installer l'application sur un serveur de l'entreprise, avec de vrais utilisateurs et de vraies données. Il reprend l'audit du 12/12/2026.

Tant que l'application tourne sur un poste de test avec des données d'exemple, rien de tout cela n'est urgent.

Chaque point demande une spec validée avant d'être codé (méthode SDD). Une partie dépend de la DSI : quel serveur, quel certificat, où ranger les sauvegardes.

## Déjà corrigé

| Point de l'audit | Correction |
|---|---|
| S1 : formule Excel dans les en-têtes | EXP-03 (PR #10) |
| S2 : mot de passe de plus de 72 octets → erreur 500 | AUTH-12 (PR #10) |
| S3 : export impossible pour un nom de projet avec `/` | EXP-04 (PR #10) |
| N'importe qui peut bloquer le compte d'un collègue | AUTH-23 : comptage par e-mail + adresse IP (PR #11) |
| Journal de la plateforme non consultable, échecs de connexion non enregistrés | AUD-04 à AUD-08, UI-75 |

## Bloquant : à faire avant le pilote

1. **Configuration de production**, séparée de celle de test :
   - fichier `.env.production.example` avec `APP_ENV=production`, `SEED_DEMO=false` et une clé `SECRET_KEY` longue, générée avec `openssl rand -hex 32` ;
   - `docker-compose` de production : mot de passe PostgreSQL fort (aujourd'hui `app` / `app`), `restart: unless-stopped`, rotation des journaux (le contrôle de santé de l'application est déjà dans l'image : `HEALTHCHECK` sur `/api/health`) ;
   - `/api/health` doit aussi vérifier que la base répond.
2. **HTTPS** : un reverse proxy (nginx, Traefik ou IIS ARR) avec un certificat fourni par la DSI. Sans HTTPS, la connexion est impossible en production, car le cookie de session est `Secure`. Il faut aussi :
   - déclarer l'adresse du proxy dans `FORWARDED_ALLOW_IPS` (AUTH-25) ;
   - ajouter les en-têtes de sécurité HTTP : `Content-Security-Policy`, `X-Frame-Options`, `X-Content-Type-Options: nosniff`, `Strict-Transport-Security`.
3. **Sauvegardes** :
   - copie automatique de la base chaque nuit (`pg_dump`), gardée hors du serveur ;
   - procédure de restauration écrite et **testée**.

   Hors développement, ne jamais utiliser `docker compose down -v`, qui efface la base.

## À faire avant d'ouvrir à toute l'entreprise

4. **Connexion Microsoft Entra ID** (VIS-10, AUTH-30 à AUTH-33) : la spec est au stade de brouillon, il faut la compléter et la valider.
5. **Espace sans propriétaire** : si l'unique propriétaire d'un espace part, personne ne peut plus le gérer, car un administrateur n'a pas accès aux espaces (ESP-07). Il faut une procédure de reprise, à ajouter à la spec 002.
6. **Corbeille** : aujourd'hui, toute suppression (projet, espace) est définitive.
7. **Sessions** :
   - une session reste valable après la déconnexion, jusqu'à son expiration (10 h) ;
   - un changement de mot de passe ne ferme pas les sessions ouvertes.
8. **Intégration continue** : lancer automatiquement les tests à chaque pull request (GitHub Actions).
9. **Chef de projet retiré de l'espace** : il reste chef de projet sur ses tableaux.

## RGPD (VIS-14)

10. **Durée de conservation du journal d'audit** : à fixer avec le délégué à la protection des données. Le journal contient des adresses IP et les e-mails saisis lors des échecs de connexion.
11. **Comptes des personnes parties** : aujourd'hui désactivés, jamais supprimés. Il faut décider de leur sort.

## Points mineurs

12. **Limiteur de connexions en mémoire** : il est perdu au redémarrage et n'est pas partagé entre plusieurs processus. Ça suffit avec un seul processus uvicorn, ce qui couvre quelques centaines d'utilisateurs.
13. **Comptes existants devinables** : on peut deviner quels e-mails ont un compte en mesurant le temps de réponse de la connexion.
14. **Clé et mot de passe initiaux non contrôlés** : pas de longueur minimale pour `SECRET_KEY`, et `INITIAL_ADMIN_PASSWORD` n'est pas soumis à AUTH-12.
15. **Champs sans taille maximale** : les descriptions (projet, portefeuille) n'ont pas de taille maximale.
16. **Journaux en texte simple** : passer en JSON pour un outil de centralisation (SIEM), et prévoir un export du journal d'audit.
