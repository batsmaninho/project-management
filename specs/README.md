# Spécifications — mode SDD (Spec-Driven Development)

**La spec fait foi.** Le code et les tests suivent ces fichiers, jamais l'inverse.

## Cycle de travail

1. **Écrire ou modifier la spec** (vous, ou Claude sur votre demande) dans un fichier de ce dossier.
2. **Valider** : passer le statut du fichier à `Validée`.
3. **Implémenter** : Claude code ce qui est décrit, et seulement ça.
4. **Tester** : chaque exigence a un identifiant (ex. `PORT-03`) cité dans les tests qui la vérifient. `python scripts/tracabilite.py` le contrôle ; les lacunes connues sont listées dans [exigences-sans-test.txt](exigences-sans-test.txt).
5. **Clore** : le statut passe à `Implémentée`.

Si, pendant le développement, une spec s'avère floue, incomplète ou contradictoire,
Claude **s'arrête et pose la question** au lieu d'inventer : la réponse est d'abord
reportée dans la spec, puis codée.

## Statuts

| Statut | Signification |
|---|---|
| `Brouillon` | En discussion. Ne pas coder. |
| `Validée` | Prête à être codée. |
| `Implémentée` | Codée et testée. Toute modification repasse par `Validée`. |

## Conventions

- Une exigence = une ligne, avec un identifiant stable (`PRÉFIXE-NN`). On ne réutilise jamais un identifiant supprimé.
- **DOIT** = obligatoire ; **PEUT** = optionnel ; **HORS PÉRIMÈTRE** = explicitement exclu pour l'instant.
- Les questions ouvertes sont listées en bas de chaque fichier, section « Questions ouvertes ».
- L'historique des changements est celui de Git : un changement de spec = un commit dédié.

## Sommaire

| Fichier | Sujet | Statut |
|---|---|---|
| [000-vision.md](000-vision.md) | Vision, périmètre, contraintes | Validée |
| [001-authentification.md](001-authentification.md) | Connexion et comptes | Implémentée (local) |
| [002-espaces-et-droits.md](002-espaces-et-droits.md) | Espaces de travail, rôles | Implémentée |
| [003-tableaux.md](003-tableaux.md) | Tableaux, colonnes, groupes, éléments | Implémentée |
| [004-portefeuille.md](004-portefeuille.md) | Fiche projet, météo et portefeuilles | Implémentée |
| [005-export-et-audit.md](005-export-et-audit.md) | Export Excel, journal d'audit | Implémentée |
| [010-interface.md](010-interface.md) | Interface utilisateur v0 | Implémentée |
| [011-sous-elements.md](011-sous-elements.md) | Sous-éléments des tâches | Implémentée |
| [012-charge.md](012-charge.md) | Charge des tâches et des projets | Implémentée |
| [013-dates-et-dependances.md](013-dates-et-dependances.md) | Début / fin, jalons, dépendances | Implémentée |
| [014-reordonnancement.md](014-reordonnancement.md) | Réordonner colonnes et groupes (glisser-déposer) | Implémentée |
| [015-duplication-et-modeles.md](015-duplication-et-modeles.md) | Duplication et modèles de groupes et de projets | Implémentée |
| [016-donnees-de-demonstration.md](016-donnees-de-demonstration.md) | Données de démonstration : deux portefeuilles complets | Implémentée ; modèles de l'administrateur en Brouillon |
