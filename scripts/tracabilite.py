"""Traçabilité spec ↔ tests (méthode SDD).

Vérifie que chaque exigence des specs est citée dans au moins un test,
et que les tests ne citent pas d'exigence inexistante.

Usage : python scripts/tracabilite.py            (contrôle, code de sortie 1 si problème)
        python scripts/tracabilite.py --detail   (liste aussi les exigences sans test)

Une exigence = une ligne de spec de la forme « - PRÉFIXE-NN : … ».
Ne sont pas exigées en test :
- la vision (VIS-*) : ce sont des orientations, pas des comportements ;
- les exigences d'une section « Hors périmètre », « À venir » ou « Plus tard »,
  ou marquées HORS PÉRIMÈTRE sur leur ligne.

Les exigences connues sans test sont listées dans specs/exigences-sans-test.txt.
Le contrôle échoue si :
- une exigence n'a pas de test et n'est pas dans cette liste (nouvelle lacune) ;
- une exigence de la liste a maintenant un test (la retirer de la liste) ;
- un test cite une exigence qui n'existe dans aucune spec.
"""

from __future__ import annotations

import re
import sys
from collections import defaultdict
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
SPECS = RACINE / "specs"
TESTS = [RACINE / "backend" / "tests", RACINE / "frontend" / "src", RACINE / "frontend" / "e2e"]
LISTE_CONNUE = SPECS / "exigences-sans-test.txt"

ID = r"[A-Z]{2,5}-\d{2}"
DEFINITION = re.compile(rf"^\s*[-*]\s*\**({ID})\**\s*:")
CITATION = re.compile(rf"\b({ID})\b")
SECTION_EXCLUE = re.compile(r"hors périmètre|à venir|plus tard", re.IGNORECASE)
PREFIXES_EXCLUS = {"VIS"}
EXTENSIONS_TESTS = {".py", ".ts", ".tsx"}


def lire_exigences() -> tuple[dict[str, str], set[str]]:
    """Renvoie {identifiant: fichier} des exigences à tester, et l'ensemble de toutes les exigences."""
    a_tester: dict[str, str] = {}
    toutes: set[str] = set()
    for spec in sorted(SPECS.glob("[0-9]*.md")):
        exclue = False
        for ligne in spec.read_text(encoding="utf-8").splitlines():
            if ligne.startswith("#"):
                exclue = bool(SECTION_EXCLUE.search(ligne))
                continue
            m = DEFINITION.match(ligne)
            if not m:
                continue
            ident = m.group(1)
            toutes.add(ident)
            if exclue or "HORS PÉRIMÈTRE" in ligne or ident.split("-")[0] in PREFIXES_EXCLUS:
                continue
            a_tester[ident] = spec.name
    return a_tester, toutes


def est_un_test(fichier: Path) -> bool:
    if fichier.suffix not in EXTENSIONS_TESTS:
        return False
    nom = fichier.name
    return nom.startswith("test_") or ".test." in nom or ".spec." in nom


def lire_citations() -> dict[str, set[str]]:
    """Renvoie {identifiant: fichiers de test qui le citent}."""
    citations: dict[str, set[str]] = defaultdict(set)
    for dossier in TESTS:
        if not dossier.exists():
            continue
        for fichier in dossier.rglob("*"):
            if "node_modules" in fichier.parts or not est_un_test(fichier):
                continue
            for ident in CITATION.findall(fichier.read_text(encoding="utf-8")):
                citations[ident].add(fichier.relative_to(RACINE).as_posix())
    return citations


def lire_liste_connue() -> set[str]:
    if not LISTE_CONNUE.exists():
        return set()
    lignes = LISTE_CONNUE.read_text(encoding="utf-8").splitlines()
    return {ligne.split("#")[0].strip() for ligne in lignes if ligne.split("#")[0].strip()}


def main() -> int:
    detail = "--detail" in sys.argv
    a_tester, toutes = lire_exigences()
    citations = lire_citations()
    connues = lire_liste_connue()

    sans_test = {i for i in a_tester if i not in citations}
    nouvelles_lacunes = sorted(sans_test - connues)
    desormais_testees = sorted(connues - sans_test)
    inconnues = sorted(i for i in citations if i not in toutes)

    # Bilan par spec
    par_spec: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    for ident, spec in a_tester.items():
        par_spec[spec][0] += 1
        if ident in citations:
            par_spec[spec][1] += 1
    print("Couverture des exigences par les tests")
    print(f"{'Spec':<36} {'Testées':>8} {'Total':>6}")
    for spec in sorted(par_spec):
        total, testees = par_spec[spec]
        print(f"{spec:<36} {testees:>8} {total:>6}")
    nb_testees = len(a_tester) - len(sans_test)
    print(f"{'Ensemble':<36} {nb_testees:>8} {len(a_tester):>6}  ({100 * nb_testees // max(len(a_tester), 1)} %)")

    if detail and sans_test:
        print("\nExigences sans test :")
        for ident in sorted(sans_test):
            print(f"  {ident}  ({a_tester[ident]})")

    erreur = False
    if nouvelles_lacunes:
        erreur = True
        print("\nERREUR : exigences sans test (à tester, ou à ajouter à specs/exigences-sans-test.txt en le justifiant) :")
        for ident in nouvelles_lacunes:
            print(f"  {ident}  ({a_tester[ident]})")
    if desormais_testees:
        erreur = True
        print("\nERREUR : exigences désormais testées (ou disparues) à retirer de specs/exigences-sans-test.txt :")
        for ident in desormais_testees:
            print(f"  {ident}")
    if inconnues:
        erreur = True
        print("\nERREUR : identifiants cités dans les tests mais absents des specs :")
        for ident in inconnues:
            print(f"  {ident}  (dans {', '.join(sorted(citations[ident]))})")

    if not erreur:
        print("\nTraçabilité correcte.")
    return 1 if erreur else 0


if __name__ == "__main__":
    sys.exit(main())
