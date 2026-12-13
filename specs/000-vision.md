# 000 — Vision et périmètre

Statut : **Validée**

## Pourquoi

Outil de gestion de projets pour une ETI, reprenant l'ergonomie familière des outils de suivi
en tableaux (colonnes typées, groupes), en plus léger, avec ce qui manquait souvent à ces outils
pour la DSI : **une vraie vue portefeuille projets**, sans abonnement supplémentaire.

## Utilisateurs

| Profil | Besoin principal |
|---|---|
| Membre d'équipe | Suivre et mettre à jour ses tâches |
| Chef de projet | Organiser un projet, tenir sa fiche (météo, dates, budget) |
| DSI / direction | Voir l'ensemble des projets d'un coup d'œil (portefeuille) |
| Administrateur | Gérer les comptes |

## Périmètre v0 (exploratoire)

- VIS-01 : Tableaux de suivi : groupes, éléments, colonnes typées (texte, statut, personne, date, nombre).
- VIS-02 : Vues tableau et Kanban.
- VIS-03 : Chaque tableau est un projet, avec une fiche projet.
- VIS-04 : Vue portefeuille transverse.
- VIS-05 : Droits par espace de travail.
- VIS-06 : Export Excel et journal d'audit.

## Hors périmètre v0

- Automatisations (« quand… alors… »).
- Applications mobiles natives (le site doit rester utilisable sur téléphone).
- Intégrations externes (Teams, Outlook…), API publique.
- Temps réel collaboratif (rafraîchissement manuel ou périodique accepté en v0).

## Contraintes

- VIS-10 : Connexion **Microsoft Entra ID** en production ; connexion locale tant que le SSO n'est pas disponible.
- VIS-11 : Base **PostgreSQL**, migrations **Alembic**.
- VIS-12 : Back-end **FastAPI + SQLAlchemy 2** ; interface **React + TypeScript**.
- VIS-13 : Livraison en **image Docker** unique (API + interface) ; hébergement décidé avec la DSI.
- VIS-14 : Données hébergées en France / UE (RGPD).
- VIS-15 : Interface en français.

## Questions ouvertes

- Hébergement cible (serveurs internes, Azure France, OVH, Scaleway) : à voir avec la DSI.
- Volume visé (nombre d'utilisateurs, de projets) pour dimensionner.
