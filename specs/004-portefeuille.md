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
**Tout projet appartient à exactement un portefeuille**, sous réserve de l'approbation
de son gestionnaire.

### Rôles dans un portefeuille

| Rôle | Voir le portefeuille | Y rattacher des projets | Approuver / refuser, évaluer les projets, gérer les membres |
|---|---|---|---|
| Lecteur | ✅ | ❌ | ❌ |
| Contributeur (ex. chefs de projet du service) | ✅ | ✅ | ❌ |
| Gestionnaire (responsable du portefeuille) | ✅ | ✅ | ✅ |

### Gestion des portefeuilles

- PORT-30 : Seul un administrateur de la plateforme crée (et supprime) un portefeuille, et désigne son premier gestionnaire. *(décision du 11/12/2026)*
- PORT-31 : Le gestionnaire modifie le nom, la description et le service, gère les membres et leurs rôles. Un portefeuille garde toujours au moins un gestionnaire.
- PORT-37 : Seuls les membres d'un portefeuille voient son existence et son contenu.

### Rattachement des projets

- PORT-32 : **À la création d'un projet, le choix d'un portefeuille est obligatoire.** Le créateur choisit parmi les portefeuilles dont il est contributeur ou gestionnaire. *(décision du 11/12/2026)*
- PORT-33 : Le rattachement est d'abord **« en attente d'approbation »**. Un gestionnaire du portefeuille l'**approuve** ou le **refuse** (avec un motif). S'il est fait par un gestionnaire du portefeuille, il est approuvé directement.
- PORT-35 : **Un projet appartient à un seul portefeuille.** *(décision du 11/12/2026)*
- PORT-39 : En attendant l'approbation, ou après un refus, l'équipe peut travailler normalement sur le projet ; il n'apparaît pas dans les indicateurs du portefeuille.
- PORT-45 : Après un refus, un membre du projet peut le rattacher à un autre portefeuille (ou au même, avec une nouvelle demande).
- PORT-46 : Changer un projet de portefeuille repasse par l'approbation du nouveau portefeuille.
- PORT-36 : Les membres d'un portefeuille voient, pour chaque projet approuvé, la **fiche projet, l'évaluation et les indicateurs** (lecture seule), **même s'ils ne sont pas membres de l'espace du projet**. Ils ne voient pas le détail des tâches, sauf s'ils sont aussi membres de l'espace.
- PORT-38 : Les rattachements et leurs changements (demandé, approuvé, refusé, changé de portefeuille) sont enregistrés dans le journal d'audit.

### Évaluation par le portefeuille *(décision du 11/12/2026 — à enrichir plus tard)*

Informations propres au portefeuille, renseignées **par ses gestionnaires** sur chaque projet :

| Champ | Valeurs |
|---|---|
| Criticité | note de 1 (faible) à 5 (vitale) |
| Santé — Coût | Vert, Orange, Rouge |
| Santé — Délai | Vert, Orange, Rouge |
| Santé — Ressources | Vert, Orange, Rouge |
| Commentaire | texte libre |

- PORT-50 : Seuls les gestionnaires du portefeuille modifient l'évaluation ; les autres membres du portefeuille et les membres du projet la consultent.
- PORT-51 : L'évaluation est conservée si le projet change de portefeuille ? → *voir question ouverte*.

### Vue d'un portefeuille

- PORT-40 : Indicateurs en haut : nombre de projets, projets en retard, projets en rouge (sur au moins un axe de santé), budget prévu et consommé.
- PORT-41 : Tableau des projets approuvés : projet, espace, chef de projet, phase, criticité, santé Coût / Délai / Ressources, météo du chef de projet, dates, avancement, retards, budget. Tri et filtres.
- PORT-42 : Frise chronologique des projets selon leurs dates.
- PORT-43 : Les gestionnaires voient en plus les demandes de rattachement en attente.
- PORT-44 : La page « Portefeuilles » liste les portefeuilles dont l'utilisateur est membre.

## Questions ouvertes

1. **Santé du portefeuille et météo du projet** : la fiche projet a déjà une « météo » globale tenue par le chef de projet. Proposition : on garde les deux (le chef de projet donne sa météo, le gestionnaire du portefeuille son évaluation Coût / Délai / Ressources). Ou bien le Coût / Délai / Ressources remplace la météo ?
2. **Qui peut créer un projet** : proposition, il faut être contributeur ou gestionnaire d'au moins un portefeuille (sinon on ne peut en choisir aucun). Les autres utilisateurs travaillent dans les projets existants.
3. **Changement de portefeuille** (PORT-51) : l'évaluation de l'ancien portefeuille est-elle effacée (proposition) ou conservée ?
4. **Projets existants** créés avant les portefeuilles : un administrateur les rattache à la main (proposition).
5. Portefeuille parent (consolidation groupe) ?
6. Indicateurs supplémentaires : charge / ressources détaillées, jalons, risques, ROI ?
7. Historique de la santé (évolution semaine par semaine) ?
8. Export du portefeuille (Excel, PDF pour un comité) ?
