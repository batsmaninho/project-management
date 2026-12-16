# 010 — Interface utilisateur v0

Statut : **Validée** (v0, UI-39 à coder ; le reste est implémenté) — validée le 11/12/2026, le propriétaire a délégué la proposition
(« en exploratoire »). Elle sera affinée à l'usage.
Section « Identité visuelle » : **Implémentée** le 13/12/2026.
Complément « messages d'erreur en français » (UI-07) : **Implémentée** le 13/12/2026 (état des lieux du 13/12/2026).

Ergonomie familière des outils de suivi en tableaux (groupes, colonnes typées), en plus léger.
Identité visuelle propre à l'outil, sans reprendre celle d'un produit existant. Nom de l'outil : « project-management » (13/12/2026).

## Structure générale

- UI-01 : Barre latérale gauche : nom de l'outil, **Portefeuilles** (liste), **Espaces** avec leurs projets, « + Espace », « + Projet » dans chaque espace, **Administration** (administrateurs), utilisateur connecté et déconnexion.
- UI-02 : Sur téléphone, la barre latérale devient un menu repliable.
- UI-03 : Interface en français, dates au format JJ/MM/AAAA.
- UI-04 : Après connexion : premier portefeuille de l'utilisateur, sinon premier projet, sinon une page d'accueil qui invite à créer un espace.
- UI-05 : Sur téléphone, le menu ouvert se referme en touchant l'écran à côté, ou dès qu'une fenêtre s'ouvre depuis le menu. (Décision du 12/12/2026.)
- UI-06 : Sur téléphone, toute fenêtre tient dans la largeur et la hauteur de l'écran ; son en-tête avec le bouton de fermeture « ✕ » reste toujours visible. Un contenu plus large que l'écran (tableau, chronologie) défile latéralement à l'intérieur de la fenêtre au lieu d'être coupé. (Décision du 12/12/2026.)
- UI-07 : Tout message d'erreur affiché est en français, y compris quand le serveur refuse une saisie invalide. Le message nomme le champ et la règle non respectée, par exemple « Mot de passe : 10 caractères minimum », « Nom : 255 caractères maximum », « E-mail : adresse invalide », « Criticité : valeur entre 1 et 5 ». Si plusieurs champs sont refusés, les messages sont séparés par des virgules. Un champ sans nom français connu donne « Saisie invalide ». (13/12/2026.)

## Connexion

- UI-10 : Page de connexion e-mail + mot de passe (mode local) ; bouton « Se connecter avec Microsoft » en mode Entra (quand il existera).
- UI-11 : Pas de lien d'inscription.

## Création d'un projet

- UI-15 : Fenêtre « Nouveau projet » : nom, et portefeuille **facultatif** (liste des portefeuilles dont on est contributeur ou gestionnaire, plus « Aucun — projet local »).

## Page projet

- UI-20 : En-tête : nom du projet (modifiable en cliquant), pastilles de météo affichée (Globale, Coût, Délai, Ressources ; repère quand elle est surchargée par le portefeuille), portefeuille et état du rattachement, chef de projet, barre d'avancement.
- UI-21 : Onglets : **Tableau**, **Kanban**, **Fiche projet**.
- UI-22 : Barre d'outils : « + Nouvel élément », recherche par nom, export Excel.
- UI-23 : Les lecteurs voient tout mais ne peuvent rien modifier (champs non éditables, boutons masqués).

### Vue Tableau

- UI-30 : Groupes les uns sous les autres, repliables, renommables ; « + Groupe » en bas. La couleur du groupe apparaît par une **pastille devant le titre** (titre en texte normal, non coloré) et par un **liseré fin (3 px) à gauche de chaque ligne** du groupe, pour montrer l'appartenance des éléments. (13/12/2026.)
- UI-31 : Chaque ligne : nom de l'élément puis une cellule par colonne ; nombre d'éléments affiché à côté du titre du groupe.
- UI-32 : Modification directe dans la cellule : texte, menu d'étiquettes colorées (statut, affiché en **badge** : fond pâle, point et texte dans la couleur de l'étiquette, texte plus foncé pour rester lisible), choix d'un membre avec pastille d'initiales (personne), sélecteur de date (en rouge si dépassée et non terminé), nombre. (13/12/2026.)
- UI-33 : Ligne « + Ajouter un élément » en bas de chaque groupe.
- UI-34 : Bouton « + » en fin d'en-tête pour ajouter une colonne (titre et type).
- UI-35 : Menu de colonne : renommer, modifier les étiquettes (statut : libellé, couleur, « terminé »), supprimer.
- UI-36 : Menu d'élément : supprimer, déplacer vers un autre groupe.
- UI-37 : Menu « ⋯ » du groupe : **couleur du groupe** (pastilles, la couleur actuelle est cochée) et, séparé en rouge, **« Supprimer le groupe »** (avec confirmation). Le titre du groupe et son menu **restent visibles quand le tableau défile horizontalement**. (Décision du 12/12/2026.)
- UI-38 : Un menu ou une fenêtre flottante (dépendances, statut, groupe…) qui manquerait de place en bas de l'écran ou du tableau **s'ouvre au-dessus** de son élément ; sinon sa hauteur est limitée à la place disponible. Ses boutons (« Valider », « Annuler ») restent **toujours visibles** sans faire défiler la page. (Retour de test du 12/12/2026.)
- UI-39 : **Avancement du groupe** à côté du titre, après le nombre d'éléments (UI-31) : « 3 éléments · 1 terminé · 2 en retard ». Les règles sont celles du projet : « terminé » d'après la première colonne statut (PORT-10), « en retard » = non terminé avec une date dépassée, dans une colonne date ou en fin de chronologie (PORT-11, DEP-05). Seuls les éléments du groupe comptent, pas leurs sous-éléments (SUB-06). « en retard » s'affiche **en rouge** et seulement s'il y en a au moins un. Pendant une recherche, les nombres portent sur les éléments affichés. (Demande du propriétaire du 16/12/2026.)

### Vue Kanban

- UI-40 : Une colonne par étiquette de la première colonne statut, plus « Sans statut ».
- UI-41 : Glisser une carte d'une colonne à l'autre change son statut.
- UI-42 : Une carte affiche : nom, groupe, responsable, échéance (en rouge si dépassée).

### Fiche projet

- UI-50 : Formulaire des champs de la spec 004 : description, chef de projet, commanditaire, phase, priorité, dates, budget prévu et consommé.
- UI-51 : Bloc **Météo** : pour chaque axe, l'avis du chef de projet (modifiable) et, s'il existe, l'avis du portefeuille avec son commentaire.
- UI-52 : Bloc **Portefeuille** : état du rattachement (aucun, en attente, approuvé, refusé + motif s'il existe). Le chef de projet peut rattacher, changer ou retirer.
- UI-53 : Rappel des indicateurs calculés (avancement, éléments en retard, projet en retard) et de la criticité.

## Portefeuilles

- UI-60 : Page d'un portefeuille : en haut, indicateurs (projets, en retard, en rouge, budget prévu / consommé).
- UI-61 : Tableau des projets : projet, espace, chef de projet, phase, criticité, météo affichée sur 4 axes, dates, avancement, budget. Tri par colonne ; filtres phase et météo.
- UI-62 : Frise chronologique (Gantt simplifié) des projets datés, couleur de la météo globale affichée.
- UI-63 : Gestionnaire : bloc « Demandes en attente » avec boutons Approuver / Refuser (motif facultatif).
- UI-64 : Gestionnaire : un clic sur la météo ou la criticité d'un projet ouvre l'évaluation (surcharge par axe, commentaire, criticité).
- UI-65 : Un clic sur le nom d'un projet ouvre sa page si l'utilisateur y a accès ; sinon il n'est pas cliquable.
- UI-66 : Gestionnaire : fenêtre « Membres » du portefeuille (ajout par l'annuaire, rôle, retrait).

## Espaces et administration

- UI-70 : Fenêtre « Membres » d'un espace : liste, ajout par recherche dans l'annuaire, choix du rôle, retrait (propriétaires).
- UI-71 : Page « Journal » de l'espace (propriétaires).
- UI-74 : Menu « ⋯ » de l'espace, pour les propriétaires : **« Renommer »** (fenêtre avec le nom actuel prérempli) et **« Supprimer l'espace »** (ESP-08, ESP-09).
- UI-73 : La suppression d'un espace s'ouvre sur une fenêtre qui indique le nombre de projets supprimés avec lui, et demande de **retaper le nom exact de l'espace** : le bouton « Supprimer définitivement » reste inactif tant que le nom ne correspond pas. Après suppression, retour à l'accueil (UI-04). (Décision du 12/12/2026.)
- UI-72 : Page Administration : comptes (création, désactivation, réinitialisation du mot de passe, droits d'administration) et portefeuilles (création avec premier gestionnaire, suppression).
- UI-75 : Page **« Journal de la plateforme »** (AUD-06), ouverte depuis un bouton de la page Administration : tableau Date, Qui, Action, Objet, Détail ; filtre par catégorie ; bouton « Entrées plus anciennes » ; les échecs et blocages de connexion sont mis en évidence en rouge. (12/12/2026.)

> UI-74 s'appelait par erreur UI-72 (doublon avec la page Administration), corrigé le 12/12/2026.

## Identité visuelle (13/12/2026)

Apparence propre à l'outil, qui garde la logique vert / orange / rouge.

- UI-80 : Toutes les couleurs de l'interface sont définies à **un seul endroit** (une palette) ; aucun code couleur ailleurs dans l'interface.
- UI-81 : Palette des groupes et des étiquettes, 8 couleurs : pétrole `#1d6f8a`, indigo `#4f5bd5`, prune `#8e4a8c`, sauge `#3f8f5f`, ambre `#d97706`, brique `#c2410c`, ardoise `#64748b`, sable `#b08a4a`. Le menu « ⋯ » du groupe propose ces 8 couleurs dans cet ordre. Un groupe ajouté par « + Groupe » prend la couleur suivante de la palette ; le pétrole est la couleur d'un groupe créé sans couleur choisie et d'une nouvelle étiquette.
- UI-82 : Étiquettes par défaut d'une colonne statut : À faire (ardoise), En cours (ambre), Bloqué (brique), Terminé (sauge, « terminé »).
- UI-83 : Météo et indicateurs : vert = sauge `#3f8f5f`, orange = ambre `#d97706`, rouge = brique `#c2410c`.
- UI-84 : La pastille d'initiales d'une personne a une couleur de la palette UI-81 **calculée à partir de son nom** : la même personne a la même couleur partout.
- UI-85 : Couleur principale de l'interface (boutons, liens, sélection) : pétrole `#1d6f8a`. Texte : `#1f2937`, texte secondaire : `#6b7280`.
- UI-86 : Une migration remplace, dans les données existantes (groupes, étiquettes, modèles), chaque couleur de l'ancienne palette par son équivalent : `#579bfc` → pétrole, `#a25ddc` → prune, `#00c875` et `#037f4c` → sauge, `#fdab3d` → ambre, `#e2445c` et `#ff7575` → brique, `#c4c4c4` → ardoise, `#66ccff` → indigo. Une couleur hors de l'ancienne palette n'est pas modifiée.

## Plus tard (hors v0)

- Réordonner les éléments par glisser-déposer ; redimensionner les colonnes. (Colonnes et groupes : voir [014-reordonnancement.md](014-reordonnancement.md).)
- Filtre par personne, vues enregistrées.
- Mode sombre.
- Rafraîchissement automatique / temps réel.
