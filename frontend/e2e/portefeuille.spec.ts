// Spec 004 et 010 : page d'un portefeuille. « Portefeuille DSI » de démonstration :
// 2 projets approuvés (ERP, criticité 5 ; parc PC, criticité 3) et 1 demande en attente (Portail fournisseurs).
// Ces tests ne modifient rien.
import { expect, test, type Page } from "@playwright/test";
import { DEMO, OBSERVATEUR, session } from "./comptes";

async function ouvrirPortefeuille(page: Page) {
  await page.goto("/");
  await page.locator("nav.sidebar").getByRole("link", { name: DEMO.portefeuille }).click();
  await page.getByRole("heading", { level: 1, name: new RegExp(DEMO.portefeuille) }).waitFor();
}
const lignes = (page: Page) => page.locator("table.list tbody tr");
const indicateur = (page: Page, nom: string) =>
  page.locator(".kpi", { has: page.locator(".label", { hasText: new RegExp(`^${nom}`) }) });

test.beforeEach(async ({ page }) => {
  await ouvrirPortefeuille(page);
});

test("PORT-40 UI-60 : indicateurs : projets, en retard, en rouge, budget prévu et consommé", async ({ page }) => {
  await expect(indicateur(page, "Projets").locator(".value")).toHaveText("2");
  await expect(indicateur(page, "En retard").locator(".value")).toHaveText("0");
  // ERP : délai rouge (et ressources rouges par surcharge) ; parc PC : tout vert
  await expect(indicateur(page, "En rouge").locator(".value")).toHaveText("1");
  await expect(indicateur(page, "Budget prévu").locator(".value")).toHaveText(/^670\s000\s€$/);
  await expect(indicateur(page, "Consommé").locator(".value")).toHaveText(/^220\s000\s€$/);
  await expect(indicateur(page, "Consommé")).toContainText("33 % du prévu");
});

test("PORT-41 UI-61 : tableau des projets approuvés, avec toutes ses colonnes", async ({ page }) => {
  await expect(page.locator("table.list thead th")).toHaveText([
    "Projet", "Espace", "Chef de projet", "Phase", /^Criticité/, "Météo", "Dates", "Avancement", "Budget", "Charge (j)",
  ]);
  // Projets approuvés seulement : la demande en attente n'y figure pas
  await expect(lignes(page)).toHaveCount(2);
  await expect(lignes(page).filter({ hasText: DEMO.portail })).toHaveCount(0);
  const erp = lignes(page).filter({ hasText: DEMO.erp });
  await expect(erp).toContainText(DEMO.espace);
  await expect(erp).toContainText("Camille Martin");
  await expect(erp).toContainText("Réalisation");
  await expect(erp.locator(".crit span.on")).toHaveCount(5);
  // Météo sur 4 axes, avec le repère de surcharge sur « Ressources »
  await expect(erp.locator(".weather .dot")).toHaveCount(4);
  await expect(erp.locator(".weather .dot.overridden")).toHaveCount(1);
  await expect(erp).toContainText("04/01/2027 → 30/06/2027");
  await expect(erp).toContainText("180 k€ / 450 k€");
});

test("PORT-41 UI-61 : tri par colonne, filtres par phase et par météo", async ({ page }) => {
  const noms = lignes(page).locator("td:first-child a, td:first-child > span:first-child");
  // Par défaut : criticité décroissante
  await expect(noms).toHaveText([DEMO.erp, DEMO.parcPc]);
  // Tri par nom : croissant, puis décroissant au second clic
  await page.locator("table.list thead th", { hasText: /^Projet/ }).click();
  await expect(page.locator("table.list thead th", { hasText: /^Projet/ })).toHaveText("Projet ▲");
  await expect(noms).toHaveText([DEMO.erp, DEMO.parcPc]);
  await page.locator("table.list thead th", { hasText: /^Projet/ }).click();
  await expect(noms).toHaveText([DEMO.parcPc, DEMO.erp]);
  // Filtre météo : au moins un axe rouge → l'ERP seul
  await page.locator(".toolbar select").nth(1).selectOption({ label: "Au moins un axe rouge" });
  await expect(noms).toHaveText([DEMO.erp]);
  // Filtre phase : aucun projet en « Idée »
  await page.locator(".toolbar select").nth(1).selectOption({ label: "Toutes les météos" });
  await page.locator(".toolbar select").first().selectOption({ label: "Idée" });
  await expect(lignes(page)).toHaveText(["Aucun projet"]);
  await page.locator(".toolbar select").first().selectOption({ label: "Réalisation" });
  await expect(lignes(page)).toHaveCount(2);
});

test("PORT-42 UI-62 UI-83 : frise chronologique des projets datés, couleur de la météo globale", async ({ page }) => {
  await expect(page.getByRole("heading", { name: "Frise chronologique" })).toBeVisible();
  const rangs = page.locator(".gantt-row");
  await expect(rangs.locator(".gantt-label")).toHaveText([DEMO.erp, DEMO.parcPc]);
  // ERP : météo globale orange ; parc PC : vert
  await expect(rangs.nth(0).locator(".gantt-bar")).toHaveCSS("background-color", "rgb(217, 119, 6)");
  await expect(rangs.nth(1).locator(".gantt-bar")).toHaveCSS("background-color", "rgb(63, 143, 95)");
  // La barre de l'ERP (janvier → juin 2027) commence avant celle du parc PC (février → septembre)
  const erp = (await rangs.nth(0).locator(".gantt-bar").boundingBox())!;
  const pc = (await rangs.nth(1).locator(".gantt-bar").boundingBox())!;
  expect(erp.x).toBeLessThan(pc.x);
  expect(erp.x + erp.width).toBeLessThan(pc.x + pc.width);
});

test("UI-63 : le gestionnaire voit les demandes en attente, avec Approuver et Refuser", async ({ page }) => {
  const bloc = page.locator(".card", { hasText: "Demandes de rattachement en attente" });
  await expect(bloc.getByRole("heading")).toHaveText("Demandes de rattachement en attente (1)");
  const demande = bloc.locator(".member-row", { hasText: DEMO.portail });
  await expect(demande).toContainText(DEMO.espace);
  await expect(demande).toContainText("Léa Dubois");
  await expect(demande.getByRole("button", { name: "Approuver" })).toBeVisible();
  await expect(demande.getByRole("button", { name: "Refuser" })).toBeVisible();
});

test("UI-64 : un clic sur la météo ou la criticité ouvre l'évaluation du projet", async ({ page }) => {
  const erp = lignes(page).filter({ hasText: DEMO.erp });
  await erp.locator(".weather").click();
  let fenetre = page.getByRole("dialog", { name: `Évaluation — ${DEMO.erp}` });
  await expect(fenetre).toBeVisible();
  await expect(fenetre.getByText("Criticité")).toBeVisible();
  await expect(fenetre.getByRole("button", { name: "Aucune" })).toHaveCount(4);  // surcharge par axe
  await expect(fenetre.locator("textarea, input:not([type])").first()).toBeVisible();  // commentaire
  await fenetre.getByRole("button", { name: "Annuler" }).click();
  await expect(fenetre).toHaveCount(0);
  await erp.locator(".crit").click();
  fenetre = page.getByRole("dialog", { name: `Évaluation — ${DEMO.erp}` });
  await expect(fenetre).toBeVisible();
  await fenetre.getByRole("button", { name: "Annuler" }).click();
});

test("UI-65 : le nom d'un projet ouvre sa page quand on y a accès", async ({ page }) => {
  await lignes(page).filter({ hasText: DEMO.erp }).getByRole("link", { name: DEMO.erp }).click();
  await expect(page).toHaveURL(/\/boards\/\d+$/);
  await expect(page.getByRole("heading", { level: 1 })).toHaveText(DEMO.erp);
});

test("UI-66 : le gestionnaire gère les membres du portefeuille (annuaire, rôle, retrait)", async ({ page }) => {
  await page.getByRole("button", { name: "👥 Membres" }).click();
  const fenetre = page.getByRole("dialog", { name: `Membres — ${DEMO.portefeuille}` });
  await expect(fenetre.getByPlaceholder("Rechercher une personne (nom ou e-mail)…")).toBeVisible();
  const oscar = fenetre.locator(".member-row", { hasText: OBSERVATEUR.name });
  await expect(oscar.locator("select")).toHaveValue("viewer");
  await expect(oscar.getByTitle("Retirer")).toBeVisible();
  // Recherche dans l'annuaire : seules les personnes qui ne sont pas déjà membres sont proposées
  await fenetre.getByPlaceholder("Rechercher une personne (nom ou e-mail)…").fill("noé");
  await expect(fenetre.locator(".search-results .opt")).toContainText(["Noé Nouveau"]);
  await fenetre.getByPlaceholder("Rechercher une personne (nom ou e-mail)…").fill("oscar");
  await expect(fenetre.locator(".search-results")).toHaveCount(0);
  await fenetre.getByRole("button", { name: "Fermer" }).last().click();
});

test.describe("Membre du portefeuille sans accès à l'espace", () => {
  test.use({ storageState: session("observateur") });

  test("UI-65 : le nom d'un projet n'est pas cliquable sans accès à son espace", async ({ page }) => {
    await ouvrirPortefeuille(page);
    await expect(lignes(page)).toHaveCount(2);
    await expect(lignes(page).getByRole("link")).toHaveCount(0);
    await expect(lignes(page).filter({ hasText: DEMO.erp }).locator("td").first().locator("span").first())
      .toHaveAttribute("title", "Vous n'êtes pas membre de l'espace de ce projet");
  });

  test("UI-63 UI-64 UI-66 : un lecteur du portefeuille ne voit ni demandes, ni évaluation, ni gestion des membres", async ({ page }) => {
    await ouvrirPortefeuille(page);
    await expect(page.getByText("Demandes de rattachement en attente")).toHaveCount(0);
    await lignes(page).filter({ hasText: DEMO.erp }).locator(".weather").click();
    await expect(page.getByRole("dialog")).toHaveCount(0);
    await page.getByRole("button", { name: "👥 Membres" }).click();
    const fenetre = page.getByRole("dialog");
    await expect(fenetre.locator(".member-row").first()).toBeVisible();
    await expect(fenetre.getByPlaceholder("Rechercher une personne (nom ou e-mail)…")).toHaveCount(0);
    await expect(fenetre.getByTitle("Retirer")).toHaveCount(0);
  });
});
