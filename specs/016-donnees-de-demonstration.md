# 016 — Données de démonstration : deux portefeuilles complets

Statut : **Implémentée** — demande du propriétaire du 13/12/2026, validée le 13/12/2026.
Complément « modèles de l'administrateur » (DEMO-51 à DEMO-53) : **Brouillon** — demande du propriétaire du 13/12/2026.

S'appuie sur les specs 002 (espaces et droits), 003 (tableaux), 004 (portefeuilles),
011 (sous-éléments), 012 (charge), 013 (dates et dépendances) et 015 (modèles).

Objectif : quand on lance l'application avec `SEED_DEMO=true` sur une base vide, chaque écran
doit avoir un contenu réaliste. On doit pouvoir **faire une démonstration complète** sans rien saisir :
deux portefeuilles de services différents, avec des projets à toutes les phases et toutes les météos.

## Principes

- DEMO-01 : Les données de démonstration ne sont créées que si `SEED_DEMO=true` **et** que la base ne contient encore aucun espace. Un redémarrage ne crée rien de plus.
- DEMO-02 : L'administrateur initial (`INITIAL_ADMIN_*`) est **gestionnaire des deux portefeuilles** et **propriétaire des deux espaces** : il voit tout dès sa première connexion.
- DEMO-03 : Les autres personnes de la démonstration sont des comptes **sans mot de passe** : ils ne peuvent pas se connecter. Ils servent de chefs de projet et de responsables de tâches.
- DEMO-04 : L'existant est **conservé tel quel** : espace « Direction des opérations », « Portefeuille DSI », projet « Déploiement nouvel ERP » avec ses groupes, tâches, dépendances, jalons, sous-éléments et sa surcharge de météo. Les tests d'interface s'appuient dessus.
- DEMO-05 : Toute donnée créée respecte les règles des specs (chef de projet membre de l'espace, début avant fin, dépendances sans cycle, etc.).

## Personnes

| Nom | Rôle dans la démonstration |
|---|---|
| Administrateur (compte initial) | propriétaire des deux espaces, gestionnaire des deux portefeuilles |
| Camille Martin | chef de projet DSI (existant) |
| Hugo Bernard | chef de projet DSI (existant) |
| Léa Dubois | chef de projet DSI (existant) |
| Nadia Lefèvre | responsable du portefeuille Achats (gestionnaire) |
| Thomas Garnier | acheteur, chef de projet Achats |
| Inès Moreau | acheteuse, chef de projet Achats |
| Julien Roux | juriste, responsable de tâches Achats (lecteur du portefeuille) |

- DEMO-10 : Les quatre nouvelles personnes ci-dessus sont créées, avec une adresse `@exemple.fr`.

## Portefeuille 1 — « Portefeuille DSI » (existant, complété)

Espace « Direction des opérations ». Les projets existants gardent leur nom, leur chef de projet,
leur phase, leur météo, leurs dates, leur budget, leur criticité et leur statut de rattachement.

- DEMO-20 : « Renouvellement parc PC » (approuvé, Réalisation, vert) reçoit **3 groupes** (Inventaire, Déploiement par site, Reprise des anciens postes) et **8 tâches environ**, avec responsables, dates, charge, au moins une dépendance et un jalon.
- DEMO-21 : « Portail fournisseurs » (demande **en attente**, Cadrage, rouge) reçoit **2 groupes** (Cadrage, Consultation éditeurs) et **5 tâches environ**, dont une **bloquée**.

## Portefeuille 2 — « Portefeuille Achats » (nouveau)

- DEMO-30 : Un nouvel espace **« Direction des achats »** : l'administrateur en est propriétaire, Nadia Lefèvre, Thomas Garnier et Inès Moreau en sont membres, Julien Roux en est **lecteur**.
- DEMO-31 : Un nouveau portefeuille **« Portefeuille Achats »**, service « Direction des achats », description « Projets portés par la direction des achats ». Membres : administrateur et Nadia Lefèvre **gestionnaires**, Thomas Garnier et Inès Moreau **contributeurs**, Julien Roux **lecteur**.
- DEMO-32 : Six projets dans l'espace « Direction des achats », qui couvrent ensemble **toutes les phases sauf « En pause »** (montrée par le projet refusé, DEMO-36), les **trois couleurs de météo**, **toutes les priorités** et **tous les statuts de rattachement** :

| Projet | Chef de projet | Phase | Météo (globale / coût / délai / ressources) | Priorité | Rattachement | Criticité |
|---|---|---|---|---|---|---|
| Refonte des contrats cadres | Thomas Garnier | Réalisation | orange / vert / orange / orange | Haute | approuvé | 4 |
| Politique d'achats responsables | Inès Moreau | Cadrage | vert / vert / vert / vert | Moyenne | approuvé | 3 |
| Dématérialisation des factures fournisseurs | Thomas Garnier | Réalisation | rouge / rouge / rouge / orange | Critique | approuvé | 5 |
| Rationalisation du panel fournisseurs | Inès Moreau | Clôture | vert / vert / vert / vert | Basse | approuvé | 2 |
| Audit des fournisseurs critiques | Inès Moreau | Terminé | vert / vert / vert / vert | Basse | approuvé | 1 |
| Centrale d'achats groupe | Nadia Lefèvre | Idée | vert / vert / vert / vert | Moyenne | **en attente** | — |

- DEMO-33 : Chaque projet a un commanditaire, des dates de début et de fin, un budget prévu et consommé, et un commentaire de météo quand elle n'est pas verte.
- DEMO-34 : « Dématérialisation des factures fournisseurs » a sa **date de fin dépassée** (projet en retard, PORT-12) et au moins **deux tâches en retard** (PORT-11).
- DEMO-35 : Le gestionnaire a **surchargé** la météo « Ressources » de « Refonte des contrats cadres » en **rouge**, avec le commentaire « Juriste partagé avec trois autres projets » (PORT-05).
- DEMO-36 : Un septième projet, **« Veille prix matières premières »** (Inès Moreau, phase En pause), a vu son rattachement **refusé** : il reste hors portefeuille (PORT-33).

### Contenu des projets du portefeuille Achats

- DEMO-40 : Chaque projet approuvé a **2 à 4 groupes** de couleurs différentes et **6 à 12 tâches** ; chaque tâche a un statut, un responsable, des dates de début et de fin et, sauf les jalons, une charge prévue et consommée.
- DEMO-41 : Sur l'ensemble du portefeuille, on trouve des tâches dans **chacun des quatre statuts** (À faire, En cours, Bloqué, Terminé), au moins **trois jalons**, au moins **cinq dépendances** et au moins **deux tâches avec sous-éléments**.
- DEMO-42 : L'avancement des projets approuvés est varié : « Rationalisation du panel fournisseurs » est presque terminé (au moins 80 %), « Politique d'achats responsables » à peine commencé (au plus 20 %), « Audit des fournisseurs critiques » terminé (100 %).
- DEMO-43 : Pour « Centrale d'achats groupe » (Idée), le projet contient un seul groupe de 3 tâches « À faire ».

## Modèles (spec 015)

- DEMO-50 : Un **modèle de projet** « Appel d'offres type » (groupes : Expression du besoin, Consultation, Analyse des offres, Attribution), créé par Thomas Garnier et **proposé au Portefeuille Achats**, est disponible à la création d'un projet.

### Modèles de l'administrateur (complément, Brouillon)

Seul l'administrateur se connecte (DEMO-03) : sans ce complément, sa page « Mes modèles », qui ne montre que
les modèles dont il est l'auteur (MOD-41), serait vide, comme la liste « + Groupe → Depuis un modèle… ».

- DEMO-51 : L'administrateur a un **modèle de groupe personnel** « Revue juridique d'un contrat » : 3 tâches (« Relecture des clauses », avec 3 sous-éléments, « Avis du juriste », puis le jalon « Validation juridique »), liées par des dépendances. Il apparaît dans « Mes modèles » et dans « + Groupe → Depuis un modèle… » de tous ses projets.
- DEMO-52 : L'administrateur a un **modèle de projet personnel** « Déploiement de postes de travail », photographié depuis « Renouvellement parc PC » (MOD-05, MOD-07), et l'a **proposé au Portefeuille DSI**. Étant gestionnaire de ce portefeuille, sa proposition est **approuvée directement** (MOD-21) : elle apparaît dans « Mes propositions aux portefeuilles » et dans la section « Modèles » du Portefeuille DSI.
- DEMO-53 : Inès Moreau a proposé au Portefeuille Achats un **modèle de groupe** « Questionnaire fournisseur » (3 tâches), **en attente** : les gestionnaires le voient dans la section « Modèles » du portefeuille, avec Approuver et Refuser (MOD-42). Il n'est pas proposé à la création tant qu'il n'est pas approuvé.

## Dates

- DEMO-60 : Les dates des nouveaux projets et tâches sont **calculées à partir du jour du peuplement** (par exemple « début il y a 4 mois, fin dans 2 mois »), pour que la démonstration montre toujours des tâches en cours, à venir et en retard. Les dates de l'existant (DEMO-04, en 2027) ne changent pas ; les tâches ajoutées aux projets existants du Portefeuille DSI (DEMO-20, DEMO-21) restent dans les dates de leur projet, en 2027.

## Tests

- DEMO-70 : Un test back-end peuple une base vide et vérifie les comptes ci-dessus (portefeuilles, projets par statut de rattachement, phases, météos, surcharge, projet en retard, tâches par statut, jalons, dépendances, sous-éléments, modèles), puis qu'un second peuplement ne crée rien.
- DEMO-71 : Les tests d'interface existants passent. Ils ne sont ajustés que là où le second espace et le second portefeuille deviennent visibles (barre latérale, liste des portefeuilles, portefeuille d'arrivée) ; leurs vérifications sur l'existant (DEMO-04) ne changent pas.

## Hors périmètre

- Données de démonstration en plusieurs langues.
- Commande pour vider puis recréer la démonstration sur une base non vide.
- Historique d'audit fictif (les entrées d'audit ne sont pas simulées).

## Décisions du 13/12/2026

1. **Le Portefeuille DSI garde ses 3 projets** (2 approuvés, 1 en attente) : on n'y ajoute pas de projet, les tests d'interface qui comptent ses lignes restent inchangés. Le portefeuille Achats sert de vitrine complète.
2. **Dates relatives acceptées (DEMO-60)** : les nouvelles données sont datées par rapport au jour du peuplement ; l'ERP reste en 2027, les deux portefeuilles n'ont donc pas la même époque.
3. **Pas de mot de passe pour les comptes de démonstration** pour l'instant (DEMO-03) : seul l'administrateur initial se connecte. Julien Roux reste lecteur, ce qui se voit dans la liste des membres.
4. **Phase « Terminé »** : un sixième projet approuvé, « Audit des fournisseurs critiques », est ajouté au portefeuille Achats (DEMO-32).
5. **Météo d'un projet à l'état d'idée** : les quatre axes sont verts, l'outil n'ayant pas d'axe vide (DEMO-32).
6. **Tests d'interface ajustés (DEMO-71)** : l'administrateur voyant deux espaces et deux portefeuilles, cinq tests d'interface sont ajustés (UI-01, UI-03, UI-04, UI-06, UI-15). À la connexion, l'administrateur arrive sur le « Portefeuille Achats », premier par ordre alphabétique (UI-04).

## Questions ouvertes

1. **Proposition refusée.** « Mes propositions aux portefeuilles » peut montrer une proposition refusée avec son motif (MOD-25). Mais l'administrateur est gestionnaire des deux portefeuilles : ses propositions sont approuvées d'office (MOD-21), un refus ne peut donc pas lui arriver sans enfreindre DEMO-05. *Proposition : on n'en montre pas.*
