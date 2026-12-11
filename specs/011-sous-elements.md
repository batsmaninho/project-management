# 011 — Sous-éléments des tâches

Statut : **Implémentée**

Complète la spec 003 (éléments) et la spec 010 (interface). Décisions du 11/12/2026 :
mêmes colonnes que le tableau, un seul niveau, non comptés dans l'avancement du projet.

## Règles

- SUB-01 : Un membre de l'espace peut ajouter des **sous-éléments** à un élément (tâche), les renommer, les réordonner et les supprimer. Un lecteur les consulte.
- SUB-02 : **Un seul niveau** : un sous-élément ne peut pas avoir lui-même de sous-éléments.
- SUB-03 : Les sous-éléments utilisent **les mêmes colonnes que le tableau**, avec les mêmes règles de valeurs (TAB-31, TAB-32). Supprimer une colonne ou une étiquette s'applique aussi à eux (TAB-13, TAB-14).
- SUB-04 : Un sous-élément suit toujours sa tâche : déplacer la tâche dans un autre groupe déplace ses sous-éléments ; supprimer la tâche (ou son groupe) supprime ses sous-éléments.
- SUB-05 : Un sous-élément ne peut pas être déplacé vers une autre tâche ni devenir une tâche (HORS PÉRIMÈTRE pour l'instant).
- SUB-06 : Les sous-éléments **ne comptent pas** dans les indicateurs du projet (PORT-10, PORT-11) : ceux-ci restent calculés sur les tâches.
- SUB-07 : Création, modification et suppression d'un sous-élément sont tracées dans l'audit, comme pour un élément.

## Interface

- SUB-20 : Dans la vue tableau, une tâche qui a des sous-éléments affiche un compteur « terminés / total » (d'après la première colonne statut) et une flèche pour les déplier.
- SUB-21 : Une fois dépliés, les sous-éléments s'affichent sous la tâche, en retrait, avec les mêmes cellules modifiables, et une ligne « + Ajouter un sous-élément ».
- SUB-22 : La recherche du tableau trouve aussi les sous-éléments (la tâche parente s'affiche dépliée).
- SUB-23 : La vue Kanban n'affiche pas les sous-éléments en cartes ; la carte de la tâche montre le compteur.
- SUB-24 : L'export Excel liste les sous-éléments sous leur tâche, le nom précédé de « ↳ ».

## Questions ouvertes

- Faut-il, plus tard, passer une tâche à « Terminé » automatiquement quand tous ses sous-éléments le sont ? (non prévu ici)
