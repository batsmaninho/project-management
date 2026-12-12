# 001 — Authentification et comptes

Statut : **Implémentée** (mode local) — mode Entra ID : **Brouillon**

## Modes de connexion

Le mode est choisi par la variable `AUTH_MODE`.

- AUTH-01 : `AUTH_MODE=local` : connexion par e-mail + mot de passe. Mode de la phase exploratoire.
- AUTH-02 : `AUTH_MODE=entra` : connexion Microsoft Entra ID (OpenID Connect). La connexion par mot de passe est alors refusée.
- AUTH-03 : L'interface demande à l'API quel mode afficher (`GET /api/auth/config`).

## Comptes (mode local)

- AUTH-10 : **Pas d'inscription libre.** Seul un administrateur crée des comptes.
- AUTH-11 : Le premier administrateur est créé au démarrage à partir de `INITIAL_ADMIN_EMAIL` / `INITIAL_ADMIN_PASSWORD`, s'il n'existe pas.
- AUTH-12 : Mot de passe : 10 caractères minimum et **72 octets maximum** (limite de bcrypt), stocké haché (bcrypt). Au-delà de 72 octets, la création ou la modification d'un compte est refusée avec un message clair, et une tentative de connexion échoue comme un mauvais mot de passe (AUTH-24). (Précision du 12/12/2026.)
- AUTH-13 : L'e-mail est unique, sans tenir compte des majuscules.
- AUTH-14 : Un administrateur peut renommer, désactiver, réactiver un compte, changer son mot de passe et ses droits d'administration.
- AUTH-15 : Un administrateur ne peut pas retirer ses propres droits ni se désactiver.
- AUTH-16 : Un compte désactivé ne peut plus se connecter et sa session en cours est refusée.

## Session

- AUTH-20 : Après connexion, la session est un jeton signé dans un cookie `HttpOnly`, `SameSite=Lax`, `Secure` en production.
- AUTH-21 : Durée de session : `SESSION_HOURS` (10 h par défaut).
- AUTH-22 : En production, l'application refuse de démarrer si `SECRET_KEY` n'est pas définie.
- AUTH-23 : 10 tentatives de connexion maximum par adresse IP sur 5 minutes ; au-delà : erreur 429.
- AUTH-24 : Message d'erreur identique pour un e-mail inconnu et un mauvais mot de passe.

## Entra ID (à venir)

- AUTH-30 : Flux OpenID Connect « authorization code » avec Entra ID (application déclarée par la DSI).
- AUTH-31 : À la première connexion, le compte est créé automatiquement (nom, e-mail, identifiant `oid`).
- AUTH-32 : Un compte local existant avec le même e-mail est rattaché à l'identité Entra (pas de doublon).
- AUTH-33 : Les comptes désactivés dans Entra ID ne peuvent plus se connecter.

## Questions ouvertes

- Restreindre l'accès à un groupe Entra ID précis ?
- Synchronisation des départs (SCIM) ou désactivation manuelle ?
- Les droits d'administration de l'outil viennent-ils d'un groupe Entra ID ?
