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

### Journal de la plateforme (décisions du 12/12/2026, issues de l'audit)

- AUD-04 : Chaque **échec de connexion** est enregistré : e-mail saisi, adresse IP (AUTH-25) et compte concerné s'il existe. Quand un couple e-mail + adresse IP atteint la limite d'AUTH-23, le **blocage** est enregistré une fois ; les tentatives refusées pendant le blocage ne sont pas enregistrées une à une. Le mot de passe saisi n'est jamais enregistré (AUD-03).
- AUD-05 : Une connexion réussie enregistre aussi l'adresse IP.
- AUD-06 : Un **administrateur de la plateforme** consulte le **journal de la plateforme** : connexions (réussies, échouées, bloquées), comptes (création, modification), portefeuilles (création, modification, membres, suppression) et suppressions d'espaces. Du plus récent au plus ancien, par pages de 100 entrées (500 maximum par requête), avec un filtre par catégorie : Connexions, Comptes, Portefeuilles, Espaces.
- AUD-07 : Le journal de la plateforme ne montre **jamais le contenu des espaces** (ESP-07) : aucune entrée sur les projets, groupes, colonnes, éléments ou membres d'un espace, même après la suppression de cet espace. Seule la suppression elle-même y figure (nom de l'espace, nombre de projets).
- AUD-08 : Un utilisateur qui n'est pas administrateur de la plateforme reçoit « accès refusé » (403).

## Questions ouvertes

- Durée de conservation du journal (RGPD) ?
- Export du journal pour la DSI ?
