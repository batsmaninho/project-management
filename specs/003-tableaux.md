# 003 — Tableaux, colonnes, groupes, éléments

Statut : **Implémentée**

## Structure

Un **tableau** (= un projet) contient des **groupes** (ex. phases), qui contiennent des **éléments** (tâches).
Chaque tableau a ses propres **colonnes typées**.

## Tableaux

- TAB-01 : Un membre de l'espace peut créer, renommer, décrire et supprimer un tableau.
- TAB-02 : Un nouveau tableau est créé avec les colonnes « Statut », « Responsable », « Échéance » et un groupe « Nouveau groupe ». *(Remplacé : « Échéance » devient « Chronologie » (DEP-02) ; ajout des colonnes de charge (CHG-01) et « Dépend de » (DEP-20).)*

## Colonnes

| Type | Valeur stockée | Règle |
|---|---|---|
| `text` | texte | 2 000 caractères max |
| `status` | identifiant d'étiquette | doit exister dans les étiquettes de la colonne |
| `person` | identifiant d'utilisateur | doit être membre de l'espace |
| `date` | `AAAA-MM-JJ` | date valide |
| `number` | nombre | |

- TAB-10 : Un membre peut ajouter, renommer, réordonner, redimensionner et supprimer des colonnes.
- TAB-11 : Étiquettes de statut par défaut : À faire (gris), En cours (orange), Bloqué (rouge), Terminé (vert, compte comme terminé).
- TAB-12 : Les étiquettes d'une colonne statut sont modifiables (libellé, couleur, « compte comme terminé »).
- TAB-13 : Supprimer une étiquette vide la valeur des éléments qui l'utilisaient.
- TAB-14 : Supprimer une colonne efface ses valeurs dans tous les éléments.

## Groupes

- TAB-20 : Un membre peut créer, renommer, recolorer, réordonner et supprimer des groupes.
- TAB-21 : Un tableau garde toujours au moins un groupe. Supprimer un groupe supprime ses éléments.

## Éléments

- TAB-30 : Un membre peut créer, renommer, déplacer (groupe et position) et supprimer un élément.
- TAB-31 : Les valeurs se mettent à jour colonne par colonne ; une valeur vide (`null` ou `""`) efface la cellule.
- TAB-32 : Toute valeur invalide est refusée avec un message indiquant la colonne en cause.

## Questions ouvertes

- Sous-éléments (sous-tâches) : voir [011-sous-elements.md](011-sous-elements.md).
- Autres types de colonnes souhaités (lien, fichier, liste déroulante, chronologie) ?
- Commentaires sur les éléments ?
