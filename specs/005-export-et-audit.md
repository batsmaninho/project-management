# 005 — Export Excel et journal d'audit

Statut : **Implémentée**

## Export Excel

- EXP-01 : Tout membre (y compris lecteur) peut exporter un tableau en `.xlsx` : une ligne par élément, colonnes Groupe, Élément, puis les colonnes du tableau.
- EXP-02 : Les valeurs sont lisibles (libellé du statut, nom de la personne).
- EXP-03 : Un texte commençant par `=`, `+`, `-` ou `@` est neutralisé pour qu'Excel ne l'exécute pas comme une formule, **y compris dans les en-têtes de colonnes** (précision du 12/12/2026).
- EXP-04 : L'export fonctionne quel que soit le nom du projet. L'onglet porte le nom du projet, limité à 31 caractères, où les caractères interdits par Excel (`/ \ ? * [ ] :`) sont remplacés par `-` (12/12/2026).

## Journal d'audit

- AUD-01 : Chaque création, modification ou suppression (espace, membre, tableau, colonne, groupe, élément, compte) et chaque connexion est enregistrée : qui, quoi, quand, détail.
- AUD-02 : Le propriétaire d'un espace consulte le journal de cet espace (500 dernières entrées maximum par requête).
- AUD-03 : Les mots de passe n'apparaissent jamais dans le journal.

## Questions ouvertes

- Durée de conservation du journal (RGPD) ?
- Export du journal pour la DSI ?
