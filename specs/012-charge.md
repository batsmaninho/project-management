# 012 — Charge des tâches et des projets

Statut : **Implémentée**

Complète les specs 003 (colonnes), 004 (indicateurs) et 011 (sous-éléments). Décisions du 11/12/2026 :
charge prévue et consommée, en jours-homme, total au niveau du projet, somme remontée des sous-éléments.

## Colonnes de charge

- CHG-01 : Tout nouveau projet est créé avec deux colonnes de plus que celles de TAB-02 : **« Charge prévue »** et **« Charge consommée »**, de type nombre, en **jours-homme** (affichage « 2,5 j »).
- CHG-02 : Les projets existants reçoivent ces deux colonnes lors de la mise à jour de l'application.
- CHG-03 : Une valeur de charge est un nombre **positif ou nul**, avec au plus **deux décimales**. Toute autre valeur est refusée (TAB-32).
- CHG-04 : Ces deux colonnes peuvent être renommées et déplacées, mais **pas supprimées** (les totaux du projet en dépendent).

## Charge et sous-éléments

- CHG-10 : Une tâche qui a des sous-éléments a pour charge (prévue et consommée) la **somme** de celles de ses sous-éléments ; une valeur vide compte pour 0. Sa cellule de charge n'est alors **pas modifiable** et affiche la somme.
- CHG-11 : Si une tâche avait une charge saisie avant de recevoir des sous-éléments, cette valeur est conservée mais ignorée tant qu'elle a des sous-éléments ; elle reprend effet si tous ses sous-éléments sont supprimés.

## Indicateurs du projet

- CHG-20 : Le projet a trois indicateurs calculés : **charge prévue totale**, **charge consommée totale** (somme sur les tâches, selon CHG-10) et **% consommé** = consommée ÷ prévue (non calculé si la charge prévue est nulle).
- CHG-21 : Ces indicateurs s'affichent sur la fiche projet et dans la vue portefeuille (colonnes du tableau des projets et totaux du portefeuille sur les projets approuvés, comme PORT-39).
- CHG-22 : Un % consommé supérieur à 100 % s'affiche en rouge. Il **ne modifie pas** la météo du projet.
- CHG-23 : Dans la vue tableau, le pied de chaque groupe affiche la somme de ses charges.

## Hors périmètre (pour l'instant)

- Charge par personne et vue de plan de charge à travers les projets.
- Alerte ou changement automatique de la météo « Ressources ».
- Saisie des temps par jour (feuilles de temps).
