# 013 — Dates de début et de fin, jalons et dépendances

Statut : **Brouillon**

Complète les specs 003 (colonnes), 004 (indicateurs), 011 (sous-éléments) et 012 (charge).

## Début et fin des tâches

- DEP-01 : Nouveau type de colonne **« Chronologie »** : une date de **début** et une date de **fin** (`AAAA-MM-JJ`). Le début doit être antérieur ou égal à la fin. Les deux dates sont renseignées ensemble ou pas du tout.
- DEP-02 : Tout nouveau projet a une colonne « Chronologie » **à la place** de la colonne « Échéance » de TAB-02.
- DEP-03 : Dans les projets existants, la colonne « Échéance » devient une colonne « Chronologie » : début = fin = ancienne échéance.
- DEP-04 : La colonne « Date » simple reste disponible pour d'autres usages (date de livraison, de comité…).
- DEP-05 : Un élément est **en retard** (PORT-11) s'il n'est pas terminé et que sa date de **fin** est dépassée.

## Jalons

- DEP-10 : Un élément peut être marqué **« Jalon »** : il n'a qu'une date (début = fin). Il s'affiche avec un losange ◆.
- DEP-11 : Un jalon n'a pas de sous-éléments ni de charge.

## Dépendances

- DEP-20 : Nouvelle colonne **« Dépend de »**, ajoutée par défaut aux projets (nouveaux et existants) : elle liste les éléments (tâches ou jalons) qui doivent être finis avant que celui-ci commence.
- DEP-21 : Un seul type de lien : **fin → début**. Si X dépend de Y, X ne peut pas commencer avant le **lendemain** de la fin de Y.
- DEP-22 : Dépendances uniquement entre éléments **du même projet**, hors sous-éléments.
- DEP-23 : Une dépendance qui créerait une **boucle** (X dépend de Y qui dépend de X, directement ou non) est refusée.
- DEP-24 : **Report automatique** : quand la fin d'un élément est repoussée (ou qu'une dépendance est ajoutée), chaque élément qui en dépend et commencerait trop tôt est **décalé** juste après, en gardant sa durée ; le décalage se propage en cascade aux suivants.
- DEP-25 : Avancer un élément **ne ramène pas** les suivants plus tôt (ils restent où ils sont).
- DEP-26 : Un élément sans dates n'impose rien à ses suivants ; s'il reçoit des dates, DEP-24 s'applique.
- DEP-27 : Après un report automatique, l'utilisateur voit la liste des éléments décalés (« 3 éléments décalés : … »). Chaque décalage est tracé dans l'audit.
- DEP-28 : Si un report pousse une fin au-delà de la date de fin du projet, la fiche projet l'indique (« Le planning dépasse la fin prévue du projet »). La date de fin du projet n'est pas modifiée automatiquement.
- DEP-29 : Supprimer un élément supprime les dépendances vers lui (sans déplacer les autres).

## Interface

- DEP-40 : Nouvel onglet **« Gantt »** sur le projet : une barre par élément (losange pour les jalons), regroupés par groupe, avec les flèches de dépendance. Déplacer ou étirer une barre modifie les dates et applique DEP-24.
- DEP-41 : Dans la vue tableau, la colonne « Dépend de » se renseigne par une liste de recherche des éléments du projet.

## Choix faits par défaut (à confirmer ou corriger)

- Jours **calendaires** (week-ends compris), pas de jours ouvrés ni de jours fériés.
- Pas de délai ni de chevauchement paramétrable sur un lien (« Y + 2 jours »).
- Pas d'autre type de lien (début → début, fin → fin).
- Report seulement vers l'avant (DEP-25).

## Questions ouvertes

- Faut-il passer en jours ouvrés (et avec quel calendrier de jours fériés) ?
- La charge (012) doit-elle être répartie dans le temps sur la chronologie (plan de charge) ? Hors périmètre ici.
