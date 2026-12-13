# 004 — Fiche projet et portefeuilles

Statut : **Implémentée** — décisions du 11/12/2026. Interface : voir [010-interface.md](010-interface.md)

Objectif : permettre à chaque service (DSI, Direction des achats, Direction industrielle…)
de piloter **son portefeuille de projets**, ce qui manque souvent aux outils de suivi en tableaux (ou y est payant).
Il n'y a pas de vue « on voit tout » : on voit les portefeuilles auxquels on a accès.

## Fiche projet (sur chaque tableau)

| Champ | Valeurs |
|---|---|
| Chef de projet | un membre de l'espace |
| Commanditaire | texte libre (direction métier) |
| Phase | Idée, Cadrage, Réalisation, Clôture, Terminé, En pause |
| Météo | voir « Météo du projet » ci-dessous |
| Priorité | Basse, Moyenne, Haute, Critique |
| Dates | début, fin prévue |
| Budget | prévu et consommé (€) |

- PORT-01 : Un membre de l'espace peut modifier la fiche projet ; un lecteur la consulte.
- PORT-02 : Le chef de projet doit être membre de l'espace. À la création, le créateur du projet en est le chef de projet.
- PORT-03 : La date de début doit précéder la date de fin.

## Météo du projet

La météo est **unique et attachée au projet**. Elle a quatre axes : **Globale, Coût, Délai, Ressources**,
chacun Vert / Orange / Rouge.

- PORT-04 : Le chef de projet (et les membres de l'espace) renseignent la météo du projet, avec un commentaire. Elle **remonte** dans le portefeuille.
- PORT-05 : Un gestionnaire du portefeuille peut **surcharger** chaque axe, avec un commentaire. La valeur surchargée **redescend** : c'est elle qui s'affiche partout (portefeuille et projet).
- PORT-06 : Sur le projet, on voit pour chaque axe l'avis du chef de projet et, s'il existe, celui du portefeuille.
- PORT-07 : Une surcharge reste en place tant qu'un gestionnaire ne la retire pas, même si le chef de projet modifie sa météo.
- PORT-08 : **Météo affichée** d'un axe = surcharge du gestionnaire si elle existe, sinon valeur du chef de projet.

## Indicateurs calculés

- PORT-10 : **Avancement** = éléments terminés ÷ total, d'après la **première** colonne statut (étiquettes « compte comme terminé »).
- PORT-11 : **Éléments en retard** = éléments non terminés dont une date est dépassée.
- PORT-12 : **Projet en retard** = date de fin dépassée et phase différente de « Terminé ».

## Portefeuilles

> Les exigences PORT-20 à PORT-22 (ancienne « vue portefeuille » globale) sont supprimées
> et remplacées par celles-ci. Leurs identifiants ne sont pas réutilisés.

Un **portefeuille** est un objet à part entière, indépendant des espaces de travail :
il a un nom, une description, un service de rattachement et ses propres membres.
Un projet appartient à **au plus un** portefeuille, sous réserve de l'approbation de son gestionnaire. Un projet peut rester **hors portefeuille** (initiative locale, POC) : son chef de projet le pilote sans le partager.

### Rôles dans un portefeuille

| Rôle | Voir le portefeuille | Rattacher ses projets | Approuver / refuser, surcharger la météo, noter la criticité, gérer les membres |
|---|---|---|---|
| Lecteur | ✅ | ❌ | ❌ |
| Contributeur (ex. chefs de projet du service) | ✅ | ✅ | ❌ |
| Gestionnaire (responsable du portefeuille) | ✅ | ✅ | ✅ |

### Gestion des portefeuilles

- PORT-30 : Seul un administrateur de la plateforme crée et supprime un portefeuille, et désigne son premier gestionnaire. Supprimer un portefeuille détache ses projets.
- PORT-31 : Le gestionnaire modifie le nom, la description et le service, gère les membres et leurs rôles. Un portefeuille garde toujours au moins un gestionnaire.
- PORT-37 : Seuls les membres d'un portefeuille voient son existence et son contenu.

### Rattachement des projets

- PORT-32 : À la création d'un projet, le choix d'un portefeuille est **facultatif** (décision du 11/12/2026, remplace l'obligation). Tout membre de l'espace peut créer un projet ; s'il choisit un portefeuille, ce doit être un portefeuille dont il est contributeur ou gestionnaire.
- PORT-33 : Le rattachement est **« en attente »** jusqu'à ce qu'un gestionnaire du portefeuille l'**approuve** ou le **refuse** (motif facultatif). S'il est demandé par un gestionnaire de ce portefeuille, il est approuvé directement.
- PORT-34 : **C'est le chef de projet qui fait la demande de rattachement** (à la création, ou ensuite depuis la fiche projet), vers un portefeuille dont il est contributeur ou gestionnaire.
- PORT-35 : Un projet appartient à **au plus un** portefeuille (0 ou 1).
- PORT-48 : Le chef de projet peut retirer son projet de son portefeuille ; il redevient hors portefeuille.
- PORT-39 : En attente ou après un refus, l'équipe travaille normalement sur le projet ; il n'apparaît pas dans les indicateurs du portefeuille.
- PORT-45 : Après un refus, le chef de projet peut refaire une demande (même portefeuille ou autre).
- PORT-46 : Changer de portefeuille : le projet quitte l'ancien immédiatement et attend l'approbation du nouveau. Météo, surcharges et criticité sont conservées.
- PORT-47 : Un projet hors portefeuille peut être rattaché à tout moment par son chef de projet, selon PORT-34.
- PORT-36 : Les membres d'un portefeuille voient, pour chaque projet approuvé, la **fiche projet, la météo et les indicateurs** (lecture seule), **même s'ils ne sont pas membres de l'espace du projet**. Ils ne voient pas le détail des tâches, sauf s'ils sont aussi membres de l'espace.
- PORT-38 : Les rattachements (demandé, approuvé, refusé, changé), les surcharges de météo et la criticité sont enregistrés dans le journal d'audit.

### Criticité

- PORT-50 : Un gestionnaire du portefeuille note la **criticité** du projet de 1 (faible) à 5 (vitale). Les membres du projet et du portefeuille la consultent.

### Vue d'un portefeuille

- PORT-40 : Indicateurs en haut : nombre de projets, projets en retard, projets en rouge (sur au moins un axe de la météo affichée), budget prévu et consommé.
- PORT-41 : Tableau des projets approuvés : projet, espace, chef de projet, phase, criticité, météo affichée (Globale, Coût, Délai, Ressources, avec un repère quand elle est surchargée), dates, avancement, retards, budget. Tri et filtres.
- PORT-42 : Frise chronologique des projets selon leurs dates.
- PORT-43 : Les gestionnaires voient en plus les demandes de rattachement en attente.
- PORT-44 : La page « Portefeuilles » liste les portefeuilles dont l'utilisateur est membre.

## Questions ouvertes

1. Portefeuille parent (consolidation groupe) ?
2. Indicateurs supplémentaires : charge / ressources détaillées, jalons, risques, ROI ?
3. Historique de la météo (évolution semaine par semaine) ?
4. Export du portefeuille (Excel, PDF pour un comité) ?
