# 013 — Dates de début et de fin, jalons et dépendances

Statut : **Implémentée**

Complète les specs 003 (colonnes), 004 (indicateurs), 011 (sous-éléments) et 012 (charge).

## Début et fin des tâches

- DEP-01 : Nouveau type de colonne **« Chronologie »** : une date de **début** et une date de **fin** (`AAAA-MM-JJ`). Le début doit être antérieur ou égal à la fin. Les deux dates sont renseignées ensemble ou pas du tout.
- DEP-02 : Tout nouveau projet a une colonne « Chronologie », intitulée **« Début → Fin »**, **à la place** de la colonne « Échéance » de TAB-02.
- DEP-03 : Dans les projets existants, la colonne « Échéance » devient une colonne « Chronologie » : début = fin = ancienne échéance.
- DEP-04 : La colonne « Date » simple reste disponible pour d'autres usages (date de livraison, de comité…).
- DEP-06 : Ergonomie (décision du 11/12/2026) : la cellule affiche toujours **début → fin avec l'année, et la durée dans une pastille à droite** (« 04/01/2027 → 15/01/2027 » suivi de la pastille « 12 j » ; décision du 12/12/2026), même si début = fin ; vide, elle affiche « Début → Fin » pour inviter à saisir les deux dates. Un jalon affiche sa date unique « ◆ 10/02/2027 ». Les colonnes « Chronologie » des projets existants sont renommées « Début → Fin ».
- DEP-05 : Un élément est **en retard** (PORT-11) s'il n'est pas terminé et que sa date de **fin** est dépassée.

## Jalons

- DEP-10 : Un élément peut être marqué **« Jalon »** : il n'a qu'une date (début = fin). Il s'affiche avec un losange ◆.
- DEP-11 : Un jalon n'a pas de sous-éléments ni de charge.

## Dépendances

- DEP-20 : Nouvelle colonne **« Dépend de »**, ajoutée par défaut aux projets (nouveaux et existants) : elle liste les éléments (tâches ou jalons) qui doivent être finis avant que celui-ci commence.
- DEP-21 : Un seul type de lien : **fin → début**. Si X dépend de Y, X ne peut pas commencer avant le **lendemain** de la fin de Y.
- DEP-22 : Dépendances uniquement entre éléments **du même projet**, hors sous-éléments.
- DEP-23 : Une dépendance qui créerait une **boucle** (X dépend de Y qui dépend de X, directement ou non) est refusée.
- DEP-24 : **Report automatique** : quand la fin d'un élément est repoussée (ou qu'une dépendance est ajoutée), chaque élément qui en dépend et commencerait trop tôt est **décalé** juste après, en gardant sa durée ; le décalage se propage en cascade aux suivants.
- DEP-25 : Avancer un élément **ne ramène pas** les suivants plus tôt (ils restent où ils sont).
- DEP-26 : Un élément sans dates n'impose rien à ses suivants ; s'il reçoit des dates, DEP-24 s'applique.
- DEP-27 : Un report automatique n'est **jamais appliqué sans confirmation** : l'utilisateur voit d'abord la fenêtre d'impact (DEP-50 à DEP-55). Chaque décalage confirmé est tracé dans l'audit.
- DEP-28 : Si un report pousse une fin au-delà de la date de fin du projet, la fiche projet l'indique (« Le planning dépasse la fin prévue du projet »). La date de fin du projet n'est pas modifiée automatiquement.
- DEP-29 : Supprimer un élément supprime les dépendances vers lui (sans déplacer les autres).

## Interface

- DEP-40 : Nouvel onglet **« Gantt »** sur le projet : une barre par élément (losange pour les jalons), regroupés par groupe, avec les flèches de dépendance. Déplacer ou étirer une barre modifie les dates et applique DEP-24, via la fenêtre d'impact (DEP-50).
- DEP-41 : Dans la vue tableau, la colonne « Dépend de » se renseigne par une liste de recherche des éléments du projet.
- DEP-42 : Dans cette liste, les éléments sont **regroupés par groupe**, sous le nom et la couleur du groupe, dans cet ordre : le **groupe de l'élément modifié**, puis les **groupes précédents du plus proche au plus lointain** (N-1, N-2…), puis les groupes suivants (N+1, N+2…). Dans un groupe, les éléments gardent l'ordre du tableau. Une recherche ne garde que les éléments dont le nom contient le texte saisi, **dans le même ordre**, et met en évidence le texte trouvé. (Décision du 12/12/2026.)
- DEP-43 : **Pas de cases à cocher** : la ligne survolée (ou atteinte avec les flèches du clavier) est en **surbrillance** ; un clic (ou Entrée) sélectionne ou désélectionne l'élément ; les éléments sélectionnés sont mis en évidence (fond coloré et ✓). Le nombre d'éléments sélectionnés s'affiche en bas ; « Valider » enregistre, « Annuler » ou Échap ferme sans rien changer. (Décision du 12/12/2026.)

## Fenêtre d'impact

- DEP-50 : Quand on modifie les dates d'un élément (vue tableau ou Gantt) ou qu'on ajoute une dépendance, et que cela **décale au moins un autre élément** (DEP-24), une fenêtre **« Impact sur le planning »** s'ouvre **avant** d'enregistrer. Sans impact, la modification s'enregistre directement.
- DEP-51 : En haut de la fenêtre : la modification demandée (« X : fin 12/03 → 20/03 »).
- DEP-52 : Au milieu : la **liste des éléments décalés**, avec anciennes et nouvelles dates et le décalage en jours (« +8 j »). Les **jalons** décalés sont listés en premier et mis en évidence ◆.
- DEP-53 : En bas : une **chronologie globale du projet** (tous les éléments datés, de la première date à la dernière). Pour chaque élément décalé, la position actuelle apparaît en grisé et la nouvelle en couleur ; l'élément modifié et les jalons sont mis en évidence.
- DEP-54 : **Impact sur la durée du projet**, mis en évidence au-dessus de la chronologie :
  - fin du planning (dernière date de fin des éléments) avant → après, et l'écart (« Fin du planning : 30/06 → 14/07, **+14 jours** ») ;
  - si la nouvelle fin dépasse la **date de fin prévue** du projet (fiche projet), un avertissement rouge avec le dépassement en jours ;
  - si la fin du planning ne change pas, la mention « Pas d'impact sur la fin du projet » en vert.
- DEP-55 : Deux boutons : **« Appliquer »** (enregistre la modification et tous les décalages en une seule fois) ou **« Annuler »** (rien n'est modifié, la cellule ou la barre revient à sa place).
- DEP-56 : Si un autre utilisateur a modifié le planning entre l'ouverture de la fenêtre et « Appliquer », l'application est refusée et la fenêtre se recalcule sur les nouvelles dates.

## Choix faits par défaut (à confirmer ou corriger)

- Jours **calendaires** (week-ends compris), pas de jours ouvrés ni de jours fériés.
- Pas de délai ni de chevauchement paramétrable sur un lien (« Y + 2 jours »).
- Pas d'autre type de lien (début → début, fin → fin).
- Report seulement vers l'avant (DEP-25).

## Questions ouvertes

- Faut-il passer en jours ouvrés (et avec quel calendrier de jours fériés) ?
- La charge (012) doit-elle être répartie dans le temps sur la chronologie (plan de charge) ? Hors périmètre ici.
