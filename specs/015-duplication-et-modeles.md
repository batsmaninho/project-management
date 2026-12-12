# 015 — Duplication et modèles de groupes et de projets

Statut : **Implémentée** — demande du propriétaire du 12/12/2026.

Complète les specs 002 (droits), 003 (tableaux), 004 (portefeuilles), 011 (sous-éléments),
012 (charge), 013 (dates et dépendances) et 010 (interface).

Deux fonctions distinctes :

- **Dupliquer** : faire tout de suite une copie d'un groupe ou d'un projet existant.
- **Enregistrer comme modèle** : garder une structure réutilisable (groupe ou projet) pour créer plus tard de nouveaux groupes ou projets. Un modèle est **personnel** par défaut et peut être **proposé à un portefeuille**.

> « L'administrateur du portefeuille » est le **gestionnaire** du portefeuille (spec 004),
> et non l'administrateur de la plateforme. (Confirmé le 12/12/2026.)

## Duplication d'un groupe

- DUP-01 : Un membre de l'espace peut **dupliquer un groupe** depuis le menu « ⋯ » du groupe (UI-37), entrée **« Dupliquer le groupe »**, qui ouvre un sous-menu : **« Avec les valeurs »** ou **« Sans les valeurs »** (DUP-06).
- DUP-02 : La copie est insérée **juste sous le groupe d'origine**, avec le titre « *Titre* (copie) » et la même couleur.
- DUP-03 : La copie contient tous les éléments et sous-éléments du groupe, dans le même ordre, avec leur caractère de jalon et, « avec les valeurs », **toutes leurs valeurs** (y compris statut, responsable, dates, charges).
- DUP-06 : **« Sans les valeurs »** (groupe ou projet) : la copie est identique, sauf que le **statut**, les **responsables** (personnes) et la **charge consommée** des éléments et sous-éléments sont vidés, comme dans un modèle (MOD-08). Dates, charge prévue, textes et nombres sont conservés. (Décision du 12/12/2026.)
- DUP-04 : Dépendances (DEP-20) :
  - une dépendance **entre deux éléments du groupe** est reproduite entre leurs copies ;
  - une dépendance d'un élément du groupe **vers un élément hors du groupe** est conservée sur la copie (elle pointe vers le même élément d'origine) ;
  - aucun élément hors du groupe ne se met à dépendre des copies.
- DUP-05 : La duplication ne déclenche **aucun report automatique** (DEP-24) : les copies gardent exactement les dates d'origine.

## Duplication d'un projet

- DUP-10 : Un membre de l'espace peut **dupliquer un projet** depuis un nouveau menu « ⋯ » de l'en-tête du projet (UI-20) et depuis le projet dans la barre latérale, entrée **« Dupliquer le projet »**.
- DUP-11 : Une fenêtre « Dupliquer le projet » demande :
  - le **nom** (prérempli « *Nom* (copie) ») ;
  - l'**espace** de destination (par défaut celui du projet ; liste des espaces où l'utilisateur est membre ou propriétaire) ;
  - le **portefeuille**, facultatif, comme à la création (UI-15, PORT-32 à PORT-34) ;
  - le choix **« Avec les valeurs »** (défaut) ou **« Sans les valeurs »** (DUP-06).
- DUP-12 : Sont copiés : les colonnes (titre, type, étiquettes, largeur, ordre), les groupes (titre, couleur, ordre), les éléments et sous-éléments avec leurs valeurs (selon DUP-06), les jalons et toutes les dépendances (entre les copies).
- DUP-13 : De la fiche projet sont copiés : description, commanditaire, priorité, dates de début et de fin, budget prévu. Ne sont **pas** copiés : budget consommé, météo et surcharges, criticité, rattachement au portefeuille, journal d'audit.
- DUP-14 : Dans la copie, le **chef de projet est l'utilisateur qui duplique** (comme PORT-02) et la **phase** est « Idée ».
- DUP-15 : Si l'espace de destination est différent, les valeurs « personne » qui désignent un non-membre de cet espace sont **vidées** (TAB-31, valeur « personne » = membre de l'espace).

## Modèles : enregistrement

- MOD-01 : Un membre de l'espace peut **enregistrer un groupe comme modèle** (menu « ⋯ » du groupe, « Enregistrer comme modèle ») et **enregistrer un projet comme modèle** (menu « ⋯ » du projet, même entrée).
- MOD-02 : La fenêtre d'enregistrement demande un **nom** (obligatoire, prérempli avec le titre du groupe ou du projet) et une **description** (facultative).
- MOD-03 : Par défaut, le modèle est **personnel** : seul son auteur le voit et l'utilise.
- MOD-04 : Dans la même fenêtre, une case **« Proposer aussi au portefeuille »** et une liste des portefeuilles dont l'auteur est **contributeur ou gestionnaire**. Si elle est cochée, le modèle personnel est créé **et** une proposition est envoyée au portefeuille choisi (MOD-20).
- MOD-05 : Un modèle est une **photographie** prise au moment de l'enregistrement : modifier ou supprimer ensuite le groupe ou le projet d'origine ne change pas le modèle.
- MOD-06 : Contenu d'un modèle de **groupe** : titre, couleur, éléments et sous-éléments (noms, ordre, jalons), dépendances entre éléments du groupe (celles vers l'extérieur sont abandonnées), et les valeurs selon MOD-08. Les valeurs ne sont gardées que pour les colonnes du projet d'origine ; la description de ces colonnes (titre, type, étiquettes) est enregistrée avec le modèle pour MOD-32.
- MOD-07 : Contenu d'un modèle de **projet** : colonnes, groupes, éléments, sous-éléments, jalons, dépendances, valeurs selon MOD-08, et de la fiche projet : description, commanditaire, priorité, budget prévu.
- MOD-08 : Valeurs **conservées** : textes, nombres, charge prévue, étiquettes de statut, dates (voir MOD-09). Valeurs **vidées** : statut des éléments, responsables (personnes), charge consommée. (Confirmé le 12/12/2026.)
- MOD-09 : Les dates sont enregistrées **relativement** à la plus petite date du groupe ou du projet (le « jour 0 ») : durées et écarts sont conservés. Les dates de début et de fin du projet (fiche) sont enregistrées de la même façon.

## Modèles : proposition à un portefeuille

- MOD-20 : Une proposition crée une **copie du modèle** rattachée au portefeuille, à l'état **« en attente »**. Le modèle personnel de l'auteur reste inchangé et indépendant.
- MOD-21 : Un **gestionnaire** du portefeuille **approuve** ou **refuse** la proposition (motif facultatif), comme les rattachements de projets (PORT-33). Une proposition faite par un gestionnaire de ce portefeuille est approuvée directement.
- MOD-22 : Un modèle approuvé est visible et utilisable par **tous les membres du portefeuille** (lecteurs compris), dans tous leurs espaces.
- MOD-23 : Un modèle de portefeuille ne peut être renommé, redécrit ou supprimé **que par un gestionnaire** du portefeuille, y compris si l'auteur est un contributeur. (Confirmé le 12/12/2026.)
- MOD-24 : Un modèle personnel peut être proposé **plus tard** depuis la page « Mes modèles » (MOD-41), vers un portefeuille dont l'auteur est contributeur ou gestionnaire.
- MOD-25 : L'auteur voit l'état de ses propositions (en attente, approuvée, refusée + motif). Après un refus, il peut proposer à nouveau.
- MOD-26 : Supprimer un portefeuille supprime ses modèles. Quitter un portefeuille ne supprime pas les modèles qu'on y a proposés.

## Modèles : utilisation

- MOD-30 : La fenêtre **« Nouveau projet »** (UI-15) propose en tête un choix **« Partir de »** : « Projet vide » (défaut) ou un modèle de projet, dans une liste en deux parties : **« Mes modèles »** et **un intertitre par portefeuille** (modèles approuvés). Chaque modèle affiche son nom et sa description.
- MOD-31 : En partant d'un modèle, la fenêtre propose une case **« Reprendre les dates du modèle »** (cochée par défaut) :
  - cochée, elle demande une **date de début** (aujourd'hui par défaut) : le « jour 0 » du modèle (MOD-09) est placé à cette date et toutes les dates suivent (éléments, sous-éléments, colonnes « Date », fiche projet) ;
  - décochée, les éléments et sous-éléments sont créés **sans dates** (« Chronologie » et « Date » vides), ainsi que les dates de la fiche projet ; jalons et dépendances sont tout de même créés.

  (Décision du 12/12/2026.) Avec un modèle de portefeuille, ce portefeuille est **présélectionné** (rattachement facultatif, modifiable, soumis à PORT-33).
- MOD-32 : Dans la vue Tableau, **« + Groupe »** (UI-30) propose « Groupe vide » ou « Depuis un modèle… » (même liste, modèles de groupes). La fenêtre propose le même choix sur les dates (MOD-31). Les valeurs sont reprises **par titre et type de colonne** : une colonne du modèle absente du projet est **ajoutée** au projet ; une colonne statut de même titre reçoit les étiquettes manquantes.
- MOD-33 : Un projet ou un groupe créé depuis un modèle suit les règles habituelles : chef de projet = créateur, phase « Idée », pas de météo (comme DUP-13, DUP-14).

## Interface de gestion

- MOD-40 : Un lecteur de l'espace ne voit ni « Dupliquer » ni « Enregistrer comme modèle » (UI-23). Il peut utiliser un modèle pour créer un projet dans un **autre** espace où il est membre.
- MOD-41 : Nouvelle page **« Mes modèles »** dans la barre latérale (UI-01) : liste des modèles personnels (type groupe / projet, nom, description, date), avec renommer, modifier la description, proposer à un portefeuille, supprimer (avec confirmation) ; et la liste de mes propositions avec leur état.
- MOD-42 : Sur la page d'un portefeuille (UI-60), une section **« Modèles »** : tous les membres voient les modèles approuvés ; les gestionnaires voient en plus les **propositions en attente** (Approuver / Refuser avec motif, comme UI-63) et peuvent renommer ou supprimer.

## Audit

- DUP-30 : Les duplications (groupe, projet) sont inscrites au journal d'audit avec l'origine de la copie.
- MOD-50 : Création, modification, suppression d'un modèle, proposition, approbation et refus sont inscrits au journal d'audit, ainsi que la création d'un projet ou d'un groupe depuis un modèle.

## Hors périmètre

- Modifier le **contenu** d'un modèle (autrement qu'en en enregistrant un nouveau).
- Modèles partagés avec un **espace** ou avec toute l'entreprise (catalogue de la plateforme).
- Dupliquer ou enregistrer comme modèle un **élément** seul.
- Mettre à jour les projets déjà créés quand un modèle change.

## Questions ouvertes

Aucune : les cinq questions ont reçu une réponse le 12/12/2026 (gestionnaire du portefeuille, DUP-06, MOD-08, MOD-31, MOD-23).
