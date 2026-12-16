// Spec 010 (vue Tableau d'un projet), 011 (sous-éléments), 012 (charge), 013 (dépendances),
// 014 (réordonnancement : ce qui se vérifie sans glisser).
// Projet de démonstration « Déploiement nouvel ERP » : 3 groupes de 3 éléments.
// Ces tests ne modifient rien : les menus sont ouverts puis refermés sans valider.
import { expect, test } from "@playwright/test";
import { DEMO, groupe, ligne, ouvrirProjet } from "./comptes";

test.beforeEach(async ({ page }) => {
  await ouvrirProjet(page, DEMO.erp);
});

test("UI-20 : l'en-tête montre nom, météo sur 4 axes, portefeuille, chef de projet et avancement", async ({ page }) => {
  const entete = page.locator(".page-head");
  await expect(entete.getByRole("heading", { level: 1 })).toHaveText(DEMO.erp);
  await expect(entete.locator(".editable")).toHaveAttribute("title", "Cliquer pour modifier");
  for (const axe of ["Globale", "Coût", "Délai", "Ressources"]) {
    await expect(entete.locator(".weather-item", { hasText: axe })).toBeVisible();
  }
  // La météo « Ressources » est surchargée par le portefeuille : repère sur la pastille
  await expect(entete.locator(".weather-item", { hasText: "Ressources" }).locator(".dot.overridden")).toBeVisible();
  await expect(entete.getByText(`📊 ${DEMO.portefeuille}`)).toBeVisible();
  await expect(entete.getByText("Camille Martin")).toBeVisible();
  // Avancement : 2 tâches terminées sur 9
  await expect(entete.locator(".progress")).toBeVisible();
  await expect(entete.getByText("22 %")).toBeVisible();
});

test("UI-21 UI-22 : onglets du projet et barre d'outils", async ({ page }) => {
  const onglets = page.locator(".tabs");
  for (const nom of ["Tableau", "Kanban", "Gantt", "Fiche projet"]) {
    await expect(onglets.getByRole("button", { name: nom })).toBeVisible();
  }
  const outils = page.locator(".toolbar");
  await expect(outils.getByRole("button", { name: /Nouvel élément/ })).toBeVisible();
  await expect(outils.getByPlaceholder("🔍 Rechercher")).toBeVisible();
  await expect(outils.locator("a", { hasText: "Export Excel" })).toHaveAttribute("href", /\/api\/boards\/\d+\/export\.xlsx$/);
});

test("UI-30 UI-31 UI-33 ORD-25 : groupes dans l'ordre, nombre d'éléments, ligne d'ajout, « + groupe » en dernier", async ({ page }) => {
  await expect(page.locator(".group-title .editable")).toHaveText(["Cadrage", "Paramétrage", "Formation & bascule"]);
  for (const [titre, couleur] of [
    ["Cadrage", "rgb(29, 111, 138)"], ["Paramétrage", "rgb(142, 74, 140)"], ["Formation & bascule", "rgb(63, 143, 95)"],
  ]) {
    const g = groupe(page, titre!);
    // Couleur du groupe (pétrole, prune, sauge) : pastille devant le titre, qui reste en texte normal,
    // et liseré de 3 px à gauche de chaque ligne (3 éléments et la ligne d'ajout)
    await expect(g.locator(".group-title")).toHaveCSS("color", "rgb(31, 41, 55)");
    await expect(g.locator(".group-dot")).toHaveCSS("background-color", couleur!);
    const lisere = g.locator("tbody tr:not(.group-footer) td.color-bar");
    await expect(lisere).toHaveCount(4);
    for (const td of await lisere.all()) {
      await expect(td).toHaveCSS("background-color", couleur!);
      expect(Math.round((await td.boundingBox())!.width)).toBe(3);
    }
    await expect(g.locator(".group-count")).toHaveText(/^3 éléments · /);
    await expect(g.getByPlaceholder("＋ Ajouter un élément")).toBeVisible();
  }
  // UI-31 : le nom de l'élément, puis une cellule par colonne (6 colonnes)
  const recueil = ligne(page, "Recueil des besoins métiers");
  await expect(recueil.locator("td.name-col")).toContainText("Recueil des besoins métiers");
  await expect(recueil.locator("td")).toHaveCount(1 + 1 + 6 + 1);
  // ORD-25 : « + Ajouter un groupe » vient après le dernier groupe
  const dernierGroupe = page.locator(".group").last();
  const bouton = page.getByRole("button", { name: "＋ Ajouter un groupe" });
  expect((await bouton.boundingBox())!.y).toBeGreaterThan((await dernierGroupe.boundingBox())!.y);
});

test("UI-30 : un groupe se replie et se déplie", async ({ page }) => {
  const cadrage = groupe(page, "Cadrage");
  await expect(cadrage.locator("table.grid")).toBeVisible();
  await cadrage.locator(".caret").click();
  await expect(cadrage.locator("table.grid")).toHaveCount(0);
  await expect(cadrage.locator(".group-count")).toHaveText(/^3 éléments · /);
  await cadrage.locator(".caret").click();
  await expect(cadrage.locator("table.grid")).toBeVisible();
});

test("UI-32 : statut en badge, menu d'étiquettes, pastille d'initiales, date dépassée en rouge", async ({ page }) => {
  // Le 20/03/2027, « Reprise des données fournisseurs » (bloquée, fin le 01/03/2027) est en retard
  await page.clock.setFixedTime(new Date("2027-03-20T10:00:00"));
  await ouvrirProjet(page, DEMO.erp);
  const recueil = ligne(page, "Recueil des besoins métiers");
  // Statut « Terminé » (sauge) : badge à fond pâle et texte foncé ; la cellule elle-même n'est pas colorée
  const statut = recueil.locator(".cell.status");
  await expect(statut).toHaveText("Terminé");
  await expect(statut).toHaveCSS("background-color", "rgba(0, 0, 0, 0)");
  const badge = statut.locator(".status-badge");
  await expect(badge).toHaveCSS("background-color", "rgb(228, 239, 233)");
  await expect(badge).toHaveCSS("color", "rgb(44, 100, 67)");
  // Le point du badge est dans la couleur de l'étiquette
  expect(await badge.evaluate((e) => getComputedStyle(e, "::before").backgroundColor)).toBe("rgb(63, 143, 95)");
  await statut.click();
  const menu = page.locator(".popover");
  await expect(menu.locator(".label-opt")).toHaveText(["À faire", "En cours", "Bloqué", "Terminé"]);
  await page.keyboard.press("Escape");
  await expect(menu).toHaveCount(0);
  // Responsable : pastille avec les initiales de Camille Martin
  await expect(recueil.locator(".avatar")).toHaveText("CM");
  // Dates : en rouge si dépassées et non terminées ; pas en rouge si l'élément est terminé
  await expect(ligne(page, "Reprise des données fournisseurs").locator(".cell.timeline")).toHaveClass(/late/);
  await expect(ligne(page, "Reprise des données fournisseurs").locator(".cell.timeline")).toHaveCSS("color", "rgb(194, 65, 12)");
  await expect(recueil.locator(".cell.timeline")).not.toHaveClass(/late/);
  await expect(ligne(page, "Plan de formation").locator(".cell.timeline")).not.toHaveClass(/late/);
});

test("UI-34 : le « + » en fin d'en-tête ajoute une colonne (titre et type)", async ({ page }) => {
  const cadrage = groupe(page, "Cadrage");
  await cadrage.getByTitle("Ajouter une colonne").click();
  const menu = page.locator(".popover");
  await expect(menu.getByText("Titre")).toBeVisible();
  await expect(menu.locator("select option")).toContainText(["Texte", "Statut", "Personne", "Date", "Nombre"]);
  await expect(menu.getByRole("button", { name: "Ajouter" })).toBeDisabled();
  await page.keyboard.press("Escape");
});

test("UI-35 ORD-30 : menu de colonne : déplacer, modifier les étiquettes, supprimer", async ({ page }) => {
  const cadrage = groupe(page, "Cadrage");
  // Première colonne (Statut) : « Déplacer à gauche » est grisé, pas « à droite »
  // Le bouton du menu apparaît au survol de l'en-tête
  await cadrage.locator("th", { hasText: "Statut" }).hover();
  await cadrage.locator("th", { hasText: "Statut" }).getByTitle("Options de la colonne").click();
  let menu = page.locator(".popover");
  await expect(menu.getByRole("button", { name: "← Déplacer à gauche" })).toBeDisabled();
  await expect(menu.getByRole("button", { name: "→ Déplacer à droite" })).toBeEnabled();
  await expect(menu.getByRole("button", { name: "Modifier les étiquettes" })).toBeVisible();
  await expect(menu.getByRole("button", { name: "Supprimer la colonne" })).toBeVisible();
  // « Modifier les étiquettes » : libellé, couleur et case « Terminé » pour chaque étiquette
  await menu.getByRole("button", { name: "Modifier les étiquettes" }).click();
  const fenetre = page.getByRole("dialog", { name: "Étiquettes — Statut" });
  await expect(fenetre.locator('input[type="color"]')).toHaveCount(4);
  await expect(fenetre.getByLabel("Terminé")).toHaveCount(4);
  await fenetre.getByRole("button", { name: "Annuler" }).click();
  // Dernière colonne (Dépend de) : « Déplacer à droite » est grisé
  await cadrage.locator("th", { hasText: "Dépend de" }).hover();
  await cadrage.locator("th", { hasText: "Dépend de" }).getByTitle("Options de la colonne").click();
  menu = page.locator(".popover");
  await expect(menu.getByRole("button", { name: "← Déplacer à gauche" })).toBeEnabled();
  await expect(menu.getByRole("button", { name: "→ Déplacer à droite" })).toBeDisabled();
  await page.keyboard.press("Escape");
});

test("UI-36 : menu d'élément : supprimer, déplacer vers un autre groupe", async ({ page }) => {
  const recueil = ligne(page, "Recueil des besoins métiers");
  await recueil.hover();
  await recueil.getByTitle("Options").click();
  const menu = page.locator(".popover");
  await expect(menu.getByText("Déplacer vers")).toBeVisible();
  // Les autres groupes seulement, pas le sien
  await expect(menu.getByRole("button", { name: "Paramétrage" })).toBeVisible();
  await expect(menu.getByRole("button", { name: "Formation & bascule" })).toBeVisible();
  await expect(menu.getByRole("button", { name: "Cadrage" })).toHaveCount(0);
  await expect(menu.getByRole("button", { name: "Supprimer l'élément" })).toBeVisible();
  await page.keyboard.press("Escape");
});

test("UI-37 ORD-30 : menu du groupe : couleur actuelle cochée, monter / descendre, suppression en rouge", async ({ page }) => {
  await groupe(page, "Cadrage").getByTitle("Options du groupe").click();
  const menu = page.locator(".popover");
  await expect(menu.getByText("Couleur du groupe")).toBeVisible();
  // Une seule pastille cochée : la couleur actuelle
  await expect(menu.locator(".swatch.current")).toHaveCount(1);
  await expect(menu.locator(".swatch.current")).toHaveText("✓");
  // Premier groupe : « Monter » grisé
  await expect(menu.getByRole("button", { name: "↑ Monter" })).toBeDisabled();
  await expect(menu.getByRole("button", { name: "↓ Descendre" })).toBeEnabled();
  const supprimer = menu.getByRole("button", { name: "🗑 Supprimer le groupe" });
  await expect(supprimer).toHaveClass(/danger/);
  await expect(supprimer).toHaveCSS("color", "rgb(194, 65, 12)");
  await page.keyboard.press("Escape");
  // Dernier groupe : « Descendre » grisé
  await groupe(page, "Formation & bascule").getByTitle("Options du groupe").click();
  await expect(page.locator(".popover").getByRole("button", { name: "↓ Descendre" })).toBeDisabled();
  await page.keyboard.press("Escape");
});

test("UI-37 : quand le tableau défile horizontalement, le titre du groupe et son menu restent visibles", async ({ page }) => {
  await page.setViewportSize({ width: 700, height: 900 });
  const zone = page.locator(".board-scroll");
  await zone.evaluate((el) => { el.scrollLeft = el.scrollWidth; });
  expect(await zone.evaluate((el) => el.scrollLeft)).toBeGreaterThan(0);
  const cadrage = groupe(page, "Cadrage");
  await expect(cadrage.locator(".group-title .editable")).toBeInViewport();
  await expect(cadrage.getByTitle("Options du groupe")).toBeInViewport();
});

test("ORD-11 : la colonne du nom reste la première, le « + » d'ajout de colonne le dernier", async ({ page }) => {
  const entetes = groupe(page, "Cadrage").locator("thead th");
  // Bandeau de couleur, puis « Élément » (non déplaçable), puis les 6 colonnes, puis « + »
  await expect(entetes.nth(1)).toHaveText("Élément");
  await expect(entetes.nth(1)).not.toHaveClass(/movable/);
  await expect(entetes.nth(2)).toHaveClass(/movable/);
  await expect(entetes.last().getByTitle("Ajouter une colonne")).toBeVisible();
});

test("ORD-31 : pendant une recherche, les groupes ne se réordonnent pas, les colonnes si", async ({ page }) => {
  await expect(page.locator(".drag-handle")).toHaveCount(3);
  await page.getByPlaceholder("🔍 Rechercher").fill("e");
  await expect(page.locator(".drag-handle")).toHaveCount(0);
  await groupe(page, "Paramétrage").getByTitle("Options du groupe").click();
  const menu = page.locator(".popover");
  await expect(menu.getByRole("button", { name: "↑ Monter" })).toBeDisabled();
  await expect(menu.getByRole("button", { name: "↓ Descendre" })).toBeDisabled();
  await page.keyboard.press("Escape");
  await expect(groupe(page, "Paramétrage").locator("thead th.movable").first()).toBeVisible();
});

test("SUB-20 SUB-21 : compteur « terminés / total », sous-éléments dépliés en retrait avec leur ligne d'ajout", async ({ page }) => {
  const reprise = ligne(page, "Reprise des données fournisseurs");
  // 3 sous-éléments, 1 terminé
  await expect(reprise.locator(".sub-count")).toHaveText("1/3");
  await expect(page.locator("tr.sub-row")).toHaveCount(0);
  await reprise.getByTitle("Déplier les sous-éléments").click();
  const sous = page.locator("tr.sub-row:not(.add-row)");
  await expect(sous.locator(".item-name.sub .editable")).toHaveText(["Fournisseurs actifs", "Fournisseurs inactifs", "Contrôle qualité des données"]);
  await expect(sous.locator(".sub-mark")).toHaveCount(3);
  // Mêmes cellules modifiables que les tâches (ex. statut)
  await expect(sous.first().locator(".cell.status")).toHaveText("Terminé");
  await expect(page.getByPlaceholder("＋ Ajouter un sous-élément")).toBeVisible();
  await reprise.getByTitle("Replier les sous-éléments").click();
  await expect(page.locator("tr.sub-row")).toHaveCount(0);
});

test("SUB-22 : la recherche trouve les sous-éléments et déplie leur tâche", async ({ page }) => {
  await page.getByPlaceholder("🔍 Rechercher").fill("inactifs");
  await expect(ligne(page, "Fournisseurs inactifs")).toBeVisible();
  await expect(ligne(page, "Reprise des données fournisseurs")).toBeVisible();
  // Les autres éléments, et les sous-éléments qui ne correspondent pas, sont masqués
  await expect(ligne(page, "Fournisseurs actifs")).toHaveCount(0);
  await expect(ligne(page, "Plan de formation")).toHaveCount(0);
});

test("CHG-23 : le pied de chaque groupe affiche la somme de ses charges", async ({ page }) => {
  // Colonnes : Statut, Responsable, Début → Fin, Charge prévue, Charge consommée, Dépend de
  const pied = (titre: string) => groupe(page, titre).locator("tr.group-footer td");
  // Cadrage : 10 + 6 prévus, 11 + 5 consommés (le jalon ne compte pas)
  await expect(pied("Cadrage").nth(1)).toHaveText("Total du groupe");
  await expect(pied("Cadrage").nth(5)).toHaveText("16 j");
  await expect(pied("Cadrage").nth(6)).toHaveText("16 j");
  // Paramétrage : 25 + (6 + 5 + 4, sous-éléments de la reprise) + 12 = 52 ; 12 + (7 + 7 + 0) + 0 = 26
  await expect(pied("Paramétrage").nth(5)).toHaveText("52 j");
  await expect(pied("Paramétrage").nth(6)).toHaveText("26 j");
  // Formation & bascule : 8 + 20 = 28 ; rien de consommé
  await expect(pied("Formation & bascule").nth(5)).toHaveText("28 j");
  await expect(pied("Formation & bascule").nth(6)).toHaveText("0 j");
});

test.describe("Colonne « Dépend de »", () => {
  test("DEP-41 DEP-42 : liste de recherche regroupée : groupe de l'élément, puis précédents, puis suivants", async ({ page }) => {
    // « Paramétrage module achats » (groupe Paramétrage) dépend de « Validation budget COMEX »
    const achats = ligne(page, "Paramétrage module achats");
    await expect(achats.locator(".cell.deps .chip")).toHaveText(["◆ Validation budget COMEX"]);
    await achats.locator(".cell.deps").click();
    const liste = page.locator(".dep-popover");
    await expect(liste.getByPlaceholder("Rechercher un élément")).toBeFocused();
    await expect(liste.locator(".dep-group")).toHaveText(["Paramétrage · groupe actuel", "Cadrage", "Formation & bascule"]);
    // Dans chaque groupe, l'ordre du tableau ; l'élément lui-même n'est pas proposé
    await expect(liste.locator(".dep-name")).toHaveText([
      "Reprise des données fournisseurs", "Interfaces avec la paie",
      "Recueil des besoins métiers", "Choix de l'intégrateur", "◆ Validation budget COMEX",
      "Plan de formation", "Recette utilisateurs", "◆ Bascule en production",
    ]);
    // Recherche : seuls les noms qui contiennent le texte, dans le même ordre, texte mis en évidence
    await liste.getByPlaceholder("Rechercher un élément").fill("re");
    await expect(liste.locator(".dep-name")).toHaveText([
      "Reprise des données fournisseurs", "Recueil des besoins métiers", "Recette utilisateurs",
    ]);
    await expect(liste.locator("mark")).toHaveText(["Re", "Re", "Re"]);
    await page.keyboard.press("Escape");
  });

  test("DEP-43 : pas de cases à cocher ; survol en surbrillance, clic pour (dé)sélectionner, Annuler ne change rien", async ({ page }) => {
    const achats = ligne(page, "Paramétrage module achats");
    await achats.locator(".cell.deps").click();
    const liste = page.locator(".dep-popover");
    await expect(liste.locator('input[type="checkbox"]')).toHaveCount(0);
    await expect(liste.getByText("1 élément sélectionné")).toBeVisible();
    const comex = liste.getByRole("option", { name: /Validation budget COMEX/ });
    await expect(comex).toHaveClass(/selected/);
    await expect(comex).toContainText("✓");
    // Survol : surbrillance
    const reprise = liste.getByRole("option", { name: /Reprise des données/ });
    await reprise.hover();
    await expect(reprise).toHaveClass(/active/);
    // Clic : sélection, compteur à 2 ; second clic : désélection
    await reprise.click();
    await expect(reprise).toHaveClass(/selected/);
    await expect(liste.getByText("2 éléments sélectionnés")).toBeVisible();
    await reprise.click();
    await expect(reprise).not.toHaveClass(/selected/);
    // Clavier : flèche bas puis Entrée sélectionne la première ligne
    await page.mouse.move(0, 0);  // la souris quitte la liste : plus de ligne en surbrillance
    await liste.getByPlaceholder("Rechercher un élément").focus();
    await page.keyboard.press("ArrowDown");
    await expect(reprise).toHaveClass(/active/);
    await page.keyboard.press("Enter");
    await expect(reprise).toHaveClass(/selected/);
    // Annuler : la fenêtre se ferme, la dépendance enregistrée est inchangée
    await liste.getByRole("button", { name: "Annuler" }).click();
    await expect(liste).toHaveCount(0);
    await expect(achats.locator(".cell.deps .chip")).toHaveText(["◆ Validation budget COMEX"]);
    // Échap ferme aussi sans rien changer
    await achats.locator(".cell.deps").click();
    await page.locator(".dep-popover").getByRole("option", { name: /Interfaces avec la paie/ }).click();
    await page.keyboard.press("Escape");
    await expect(page.locator(".dep-popover")).toHaveCount(0);
    await expect(achats.locator(".cell.deps .chip")).toHaveText(["◆ Validation budget COMEX"]);
  });
});
