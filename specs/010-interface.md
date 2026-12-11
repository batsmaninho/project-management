# 010 — Interface utilisateur v0

Statut : **Brouillon — à valider avant de coder**

Ergonomie inspirée de Monday (que les utilisateurs connaissent), en plus léger.
Identité visuelle propre à l'outil (nom, couleurs, logo à définir), pas de copie de Monday.

## Structure générale

- UI-01 : Barre latérale gauche : logo, **Portefeuilles**, liste des espaces avec leurs projets, bouton « + Espace », lien **Administration** (administrateurs seulement), utilisateur connecté et déconnexion.
- UI-02 : Sur téléphone, la barre latérale devient un menu repliable ; toutes les pages restent utilisables.
- UI-03 : Interface en français, dates au format JJ/MM/AAAA.

## Connexion

- UI-10 : Page de connexion e-mail + mot de passe (mode local), ou bouton « Se connecter avec Microsoft » (mode Entra).
- UI-11 : Pas de lien d'inscription.

## Page projet (tableau)

- UI-20 : En-tête : nom du projet (modifiable en cliquant), météo, phase, chef de projet, avancement.
- UI-21 : Onglets : **Tableau**, **Kanban**, **Fiche projet**.
- UI-22 : Barre d'outils : « + Nouvel élément », recherche, filtre par personne, export Excel.

### Vue Tableau

- UI-30 : Les groupes s'affichent les uns sous les autres, avec leur couleur, repliables, renommables.
- UI-31 : Chaque ligne : nom de l'élément puis une cellule par colonne.
- UI-32 : Modification directe dans la cellule selon le type : texte libre, menu d'étiquettes colorées (statut), choix d'un membre avec initiales (personne), sélecteur de date, nombre.
- UI-33 : Ligne « + Ajouter un élément » en bas de chaque groupe.
- UI-34 : Bouton « + » en fin d'en-tête pour ajouter une colonne (choix du type).
- UI-35 : Menu sur chaque colonne : renommer, modifier les étiquettes (statut), supprimer.
- UI-36 : Les lecteurs voient tout mais ne peuvent rien modifier.

### Vue Kanban

- UI-40 : Une colonne par étiquette de la première colonne statut, plus « Sans statut ».
- UI-41 : Glisser une carte d'une colonne à l'autre change son statut.
- UI-42 : Une carte affiche : nom, groupe, responsable, échéance (en rouge si dépassée).

### Fiche projet

- UI-50 : Formulaire des champs de la spec 004 ; enregistrement explicite.
- UI-51 : Rappel des indicateurs calculés (avancement, éléments en retard).

## Portefeuilles

- UI-60 : Page « Portefeuilles » : liste des portefeuilles dont l'utilisateur est membre (PORT-44).
- UI-61 : Page d'un portefeuille : indicateurs, tableau des projets, frise chronologique (PORT-40 à PORT-42). Le contenu exact suit la spec [004](004-portefeuille.md).
- UI-62 : Filtres : espace, phase, météo, chef de projet.
- UI-63 : Le gestionnaire traite les inscriptions proposées depuis cette page (PORT-43) et gère les membres.
- UI-64 : Un clic sur un projet ouvre sa page si l'utilisateur y a accès, sinon sa fiche en lecture seule (PORT-36).
- UI-65 : Depuis la fiche projet, bouton « Inscrire dans un portefeuille » (PORT-32).

## Espaces et administration

- UI-70 : Fenêtre « Membres » d'un espace : liste, ajout par recherche dans l'annuaire, choix du rôle, retrait (propriétaires).
- UI-71 : Page « Journal » de l'espace (propriétaires).
- UI-72 : Page Administration : liste des comptes, création, désactivation, réinitialisation du mot de passe.

## Questions ouvertes

- Nom de l'outil et couleurs ? (provisoire : « Project »)
- Faut-il un mode sombre ?
- Rafraîchissement automatique toutes les X secondes en attendant le temps réel ?
- Page d'accueil après connexion : portefeuille ou dernier projet ouvert ?
