# 002 — Espaces de travail et droits

Statut : **Implémentée**

Un **espace de travail** regroupe des projets (tableaux) et des membres (ex. « DSI », « Direction des opérations »).

## Rôles dans un espace

| Rôle | Voir | Modifier tableaux et éléments | Gérer les membres, supprimer l'espace, voir l'audit |
|---|---|---|---|
| Lecteur (`viewer`) | ✅ | ❌ | ❌ |
| Membre (`member`) | ✅ | ✅ | ❌ |
| Propriétaire (`owner`) | ✅ | ✅ | ✅ |

## Exigences

- ESP-01 : Tout utilisateur connecté peut créer un espace ; il en devient propriétaire.
- ESP-02 : Un utilisateur ne voit que les espaces dont il est membre.
- ESP-03 : Un non-membre qui tente d'accéder à un espace, un tableau ou un élément reçoit « introuvable » (404), pour ne pas révéler son existence.
- ESP-04 : Le propriétaire ajoute des membres en les cherchant dans l'annuaire, et change leur rôle.
- ESP-05 : Un espace garde toujours au moins un propriétaire.
- ESP-06 : L'annuaire (`/api/users/search`) liste les comptes actifs, comme l'annuaire de l'entreprise.
- ESP-07 : Le rôle d'administrateur de la plateforme ne donne pas accès aux espaces dont on n'est pas membre.
- ESP-08 : Le propriétaire peut **renommer** l'espace (nom non vide). (Décision du 12/12/2026.)
- ESP-09 : Le propriétaire peut **supprimer** l'espace, même s'il contient des projets : l'espace, ses membres et **tous ses projets** (éléments compris) sont supprimés définitivement, et ces projets disparaissent des portefeuilles. La suppression est inscrite au journal d'audit. Un membre ou un lecteur ne peut ni renommer ni supprimer (403). (Décision du 12/12/2026.)

## Questions ouvertes

- Faut-il des droits par tableau (projet confidentiel dans un espace partagé) ?
- Faut-il des invités externes (prestataires) ?
