# 004 — Fiche projet et portefeuilles

Statut :
- Fiche projet et indicateurs calculés : **Implémentée**
- Portefeuilles : **Brouillon — à valider avant de coder**

Objectif : permettre à chaque service (DSI, Direction des achats, Direction industrielle…)
de piloter **son portefeuille de projets**, ce qui manquait dans Monday (ou était payant).
Il n'y a pas de vue « on voit tout » : on voit les portefeuilles auxquels on a accès.

## Fiche projet (sur chaque tableau)

| Champ | Valeurs |
|---|---|
| Chef de projet | un membre de l'espace |
| Commanditaire | texte libre (direction métier) |
| Phase | Idée, Cadrage, Réalisation, Clôture, Terminé, En pause |
| Météo | Vert, Orange, Rouge + commentaire |
| Priorité | Basse, Moyenne, Haute, Critique |
| Dates | début, fin prévue |
| Budget | prévu et consommé (€) |

- PORT-01 : Un membre de l'espace peut modifier la fiche projet ; un lecteur la consulte.
- PORT-02 : Le chef de projet doit être membre de l'espace.
- PORT-03 : La date de début doit précéder la date de fin.

## Indicateurs calculés

- PORT-10 : **Avancement** = éléments terminés ÷ total, d'après la **première** colonne statut (étiquettes « compte comme terminé »).
- PORT-11 : **Éléments en retard** = éléments non terminés dont une date est dépassée.
- PORT-12 : **Projet en retard** = date de fin dépassée et phase différente de « Terminé ».

## Portefeuilles (brouillon)

> Les exigences PORT-20 à PORT-22 (ancienne « vue portefeuille » globale) sont supprimées
> et remplacées par celles-ci. Leurs identifiants ne sont pas réutilisés.

Un **portefeuille** est un objet à part entière, indépendant des espaces de travail :
il a un nom, une description, un service de rattachement et ses propres membres.
Des projets (tableaux), venant de n'importe quel espace, **s'y inscrivent**.

### Rôles dans un portefeuille *(proposition)*

| Rôle | Voir le portefeuille | Inscrire ses projets | Valider / retirer des inscriptions, gérer les membres, modifier le portefeuille |
|---|---|---|---|
| Lecteur | ✅ | ❌ | ❌ |
| Contributeur (ex. chefs de projet du service) | ✅ | ✅ | ❌ |
| Gestionnaire (ex. responsable PMO du service) | ✅ | ✅ | ✅ |

### Exigences *(proposition)*

- PORT-30 : Un administrateur de la plateforme crée un portefeuille et désigne son premier gestionnaire.
- PORT-31 : Le gestionnaire modifie le nom, la description et le service, gère les membres et leurs rôles. Un portefeuille garde toujours au moins un gestionnaire.
- PORT-32 : Un contributeur ou gestionnaire **qui est aussi membre de l'espace du projet** peut demander l'inscription de ce projet dans le portefeuille.
- PORT-33 : Une inscription demandée par un contributeur est **« proposée »** ; un gestionnaire l'**accepte** ou la **refuse**. Une inscription faite par un gestionnaire est acceptée directement.
- PORT-34 : Un gestionnaire peut retirer un projet du portefeuille. Les membres du projet peuvent aussi le retirer.
- PORT-35 : Un projet peut être inscrit dans **plusieurs** portefeuilles (ex. un projet transverse DSI + Achats).
- PORT-36 : Les membres d'un portefeuille voient, pour chaque projet accepté, la **fiche projet et les indicateurs** (lecture seule), **même s'ils ne sont pas membres de l'espace du projet**. Ils ne voient pas le détail des tâches, sauf s'ils sont aussi membres de l'espace.
- PORT-37 : Seuls les membres du portefeuille voient son existence et son contenu.
- PORT-38 : Les inscriptions et leurs changements (proposée, acceptée, refusée, retirée) sont enregistrés dans le journal d'audit.

### Vue d'un portefeuille *(proposition)*

- PORT-40 : Indicateurs en haut : nombre de projets, projets en retard, météo rouge / orange, budget prévu et consommé.
- PORT-41 : Tableau des projets : projet, espace, chef de projet, phase, météo, priorité, dates, avancement, retards, budget. Tri et filtres.
- PORT-42 : Frise chronologique des projets selon leurs dates, colorée par météo.
- PORT-43 : Le gestionnaire voit en plus la liste des inscriptions « proposées » à traiter.
- PORT-44 : La page « Portefeuilles » liste les portefeuilles dont l'utilisateur est membre.

## Questions ouvertes

1. **Qui crée les portefeuilles** : uniquement les administrateurs de la plateforme (proposé), ou tout utilisateur ?
2. **Validation des inscriptions** (PORT-33) : la garder, ou inscription directe par les contributeurs ?
3. **Plusieurs portefeuilles par projet** (PORT-35) : oui, ou un seul portefeuille par projet ?
4. **Champs propres au portefeuille** : le gestionnaire doit-il pouvoir ajouter des informations par projet, propres à son portefeuille (ex. rang d'arbitrage, enveloppe budgétaire, commentaire du comité) ?
5. **Portefeuille parent** : faut-il une consolidation à un niveau supérieur (ex. portefeuille « Groupe » qui agrège ceux des services) ?
6. Indicateurs supplémentaires : charge / ressources, jalons, risques, ROI ?
7. Historique de la météo (évolution semaine par semaine) ?
8. Export du portefeuille (Excel, PDF pour un comité) ?
