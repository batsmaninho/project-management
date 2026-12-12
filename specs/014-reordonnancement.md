# 014 — Réordonner colonnes et groupes par glisser-déposer

Statut : **Implémentée** — demande du propriétaire du 12/12/2026.

Complète TAB-10 et TAB-20 (réordonner colonnes et groupes, déjà permis par l'API
via le champ `position`) et la spec 010 (vue Tableau). Sort de la section « Plus tard »
de la spec 010 le réordonnancement des **colonnes** et des **groupes** ; celui des
**éléments** reste pour plus tard.

## Règles communes

- ORD-01 : Seuls les **membres** de l'espace peuvent réordonner ; pour un lecteur, rien n'est déplaçable (pas de poignée, pas de curseur de déplacement) (UI-23).
- ORD-02 : L'ordre est **celui du tableau, commun à tous** ses utilisateurs, et il est conservé : après rechargement de la page, ou pour un autre utilisateur, le tableau s'affiche dans le nouvel ordre.
- ORD-03 : Le nouvel ordre s'applique partout où l'ordre des colonnes ou des groupes compte : vue Tableau, export Excel, chronologie (Gantt), liste de choix des dépendances (DEP-42).
- ORD-04 : Pendant le glisser, un **indicateur de dépose** montre exactement où l'élément sera inséré (voir ORD-12 et ORD-22). Il se met à jour en continu et n'apparaît pas quand la dépose ne changerait rien (même place).
- ORD-05 : L'élément déplacé reste visible pendant le glisser (copie semi-transparente qui suit le pointeur) ; sa place d'origine est grisée.
- ORD-06 : Lâcher hors d'une zone de dépose valide, ou appuyer sur **Échap**, annule le déplacement : rien ne change.
- ORD-07 : L'affichage change **dès la dépose**, sans attendre le serveur. Si l'enregistrement échoue, l'ancien ordre est rétabli et un message l'indique : « Le déplacement n'a pas pu être enregistré. »
- ORD-08 : Chaque déplacement enregistré écrit une entrée d'audit (modification de la colonne ou du groupe, avec sa nouvelle position).

## Colonnes

- ORD-10 : On déplace une colonne en **saisissant son en-tête** et en le faisant glisser à gauche ou à droite. Un simple clic sur l'en-tête garde son comportement actuel (menu de colonne, UI-35) ; le glisser ne démarre qu'après un petit déplacement du pointeur.
- ORD-11 : La colonne **« Nom »** de l'élément reste toujours la première : elle n'est pas déplaçable et on ne peut rien déposer avant elle. Le bouton « + » d'ajout de colonne (UI-34) reste toujours le dernier.
- ORD-12 : Indicateur de dépose : une **barre verticale colorée** (couleur d'accent de l'interface) sur toute la hauteur de l'en-tête, **entre les deux colonnes** où la colonne sera insérée.
- ORD-13 : Si le pointeur approche du bord gauche ou droit de la zone du tableau pendant le glisser, le tableau **défile horizontalement** pour atteindre les colonnes cachées.
- ORD-14 : Déplacer une colonne déplace ses cellules sur **toutes les lignes**, sous-éléments compris (SUB-03) ; largeur, titre et valeurs sont inchangés.

## Groupes

- ORD-20 : On déplace un groupe en saisissant une **poignée** (⋮⋮) qui apparaît au survol, à gauche du titre du groupe. Cliquer sur le titre garde son comportement actuel (renommer, UI-30).
- ORD-21 : Pendant le glisser, **tous les groupes s'affichent repliés** (titre et nombre d'éléments seulement) pour qu'on les voie tous à l'écran ; à la fin (dépose ou annulation), chaque groupe retrouve son état replié ou déplié d'avant. (Confirmé le 12/12/2026.)
- ORD-22 : Indicateur de dépose : une **ligne horizontale colorée**, épaisse, de la couleur du **groupe déplacé**, **entre les deux groupes** où il sera inséré (ou avant le premier, ou après le dernier).
- ORD-23 : Si le pointeur approche du haut ou du bas de la fenêtre pendant le glisser, la page **défile verticalement**.
- ORD-24 : Un groupe se déplace avec **tous ses éléments et sous-éléments**, dans leur ordre ; la position relative des éléments dans le groupe ne change pas.
- ORD-25 : Le « + Groupe » (UI-30) reste toujours en bas ; on ne peut rien déposer après lui.

## Téléphone, tablette et recherche

- ORD-30 : Sur écran tactile, **pas de glisser-déposer** (il entrerait en conflit avec le défilement). À la place, le menu de colonne (UI-35) propose **« Déplacer à gauche »** et **« Déplacer à droite »**, et le menu « ⋯ » du groupe (UI-37) propose **« Monter »** et **« Descendre »**. Ces entrées existent aussi sur ordinateur (utiles au clavier). Une entrée est grisée quand le déplacement est impossible (colonne déjà en tête après « Nom » ou en dernier, groupe déjà premier ou dernier). (Décision du 12/12/2026.)
- ORD-31 : Tant qu'une **recherche** est en cours (UI-22), les groupes ne sont pas réordonnables : poignée masquée et entrées « Monter » / « Descendre » grisées, pour éviter une dépose entre deux groupes dont l'un est caché. Les colonnes restent réordonnables. (Décision du 12/12/2026.)

## Hors périmètre

- Réordonner les **éléments** (et sous-éléments) par glisser-déposer, ou les glisser d'un groupe à un autre dans la vue Tableau.
- Un ordre des colonnes **propre à chaque utilisateur** (vues personnelles).
- Redimensionner les colonnes à la souris.
- Réordonner les colonnes de la vue Kanban (elles suivent les étiquettes de statut, UI-40).

## Questions ouvertes

Aucune : les trois questions ont reçu une réponse le 12/12/2026 (ORD-21 confirmée, ORD-30, ORD-31).
