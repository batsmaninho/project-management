// Spec 010 (interface) : barre latérale, langue et dates, affichage sur téléphone.
import { expect, test } from "@playwright/test";
import { ADMIN, DEMO, LECTEUR, session } from "./comptes";

test("UI-01 : la barre latérale montre portefeuilles, espaces et projets, administration et déconnexion", async ({ page }) => {
  await page.goto("/");
  const barre = page.locator("nav.sidebar");
  // Nom de l'outil en tête de la barre, et dans le titre de l'onglet
  await expect(barre.locator(".brand")).toHaveText("◆ project-management");
  await expect(page).toHaveTitle("project-management");
  await expect(barre.getByText("Portefeuilles")).toBeVisible();
  await expect(barre.getByRole("link", { name: DEMO.portefeuille })).toBeVisible();
  await expect(barre.getByText("Espaces")).toBeVisible();
  await expect(barre.getByTitle("Nouvel espace")).toBeVisible();
  await expect(barre.getByText(DEMO.espace)).toBeVisible();
  // Les trois projets de l'espace de démonstration, et « + Projet » dans l'espace
  for (const projet of [DEMO.erp, DEMO.parcPc, DEMO.portail]) {
    await expect(barre.getByRole("link", { name: projet })).toBeVisible();
  }
  // « + Projet » dans chaque espace : celui des opérations et celui des achats (DEMO-71)
  await expect(barre.getByText(DEMO.espaceAchats)).toBeVisible();
  await expect(barre.getByTitle("Nouveau projet")).toHaveCount(2);
  // Administrateur : lien Administration ; utilisateur connecté et déconnexion
  await expect(barre.getByRole("link", { name: /Administration/ })).toBeVisible();
  await expect(barre.getByText(ADMIN.name, { exact: true })).toBeVisible();
  await expect(barre.getByRole("button", { name: "Se déconnecter" })).toBeVisible();
});

test.describe("Lecteur", () => {
  test.use({ storageState: session("lecteur") });

  test("UI-01 : sans droit d'administration ni de modification, ni « Administration » ni « + Projet »", async ({ page }) => {
    await page.goto("/");
    const barre = page.locator("nav.sidebar");
    await expect(barre.getByText(LECTEUR.name, { exact: true })).toBeVisible();
    await expect(barre.getByRole("link", { name: DEMO.erp })).toBeVisible();
    await expect(barre.getByRole("link", { name: /Administration/ })).toHaveCount(0);
    await expect(barre.getByTitle("Nouveau projet")).toHaveCount(0);
  });
});

test("UI-01 : « Se déconnecter » ramène à la page de connexion", async ({ browser }) => {
  // Session à part : se déconnecter ici ne touche pas la session partagée des autres tests
  const ctx = await browser.newContext({ storageState: { cookies: [], origins: [] } });
  const page = await ctx.newPage();
  await page.goto("/");
  await page.getByLabel("E-mail").fill(LECTEUR.email);
  await page.getByLabel("Mot de passe").fill(LECTEUR.password);
  await page.getByRole("button", { name: "Se connecter" }).click();
  await page.getByRole("button", { name: "Se déconnecter" }).click();
  await expect(page.getByRole("button", { name: "Se connecter" })).toBeVisible();
  await ctx.close();
});

test("UI-03 : interface en français, dates au format JJ/MM/AAAA", async ({ page }) => {
  await page.goto("/");
  await expect(page).toHaveURL(/\/portfolios\//);
  // DEMO-71 : on arrive sur le portefeuille Achats ; l'ERP est dans le Portefeuille DSI
  await page.locator("nav.sidebar").getByRole("link", { name: DEMO.portefeuille }).click();
  await expect(page.getByRole("heading", { level: 1 })).toContainText(DEMO.portefeuille);
  // Projet ERP de démonstration : du 4 janvier au 30 juin 2027
  const ligne = page.locator("table.list tr", { hasText: DEMO.erp });
  await expect(ligne).toContainText("04/01/2027 → 30/06/2027");
  await expect(page.getByRole("columnheader", { name: /Chef de projet/ })).toBeVisible();
  await expect(page.getByText("Toutes les phases")).toBeAttached();
});

test.describe("Sur téléphone", () => {
  test.use({ viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true });

  test("UI-02 : la barre latérale est cachée et s'ouvre par le bouton Menu", async ({ page }) => {
    await page.goto("/");
    const barre = page.locator("nav.sidebar");
    await expect(barre).not.toBeInViewport();
    await page.getByRole("button", { name: "Menu" }).click();
    await expect(barre).toBeInViewport();
    await expect(barre.getByRole("link", { name: DEMO.erp })).toBeVisible();
  });

  test("UI-02 UI-05 : toucher l'écran à côté du menu le referme", async ({ page }) => {
    await page.goto("/");
    const barre = page.locator("nav.sidebar");
    await page.getByRole("button", { name: "Menu" }).click();
    await expect(barre).toBeInViewport();
    // Toucher la zone assombrie, à droite du menu
    await page.locator(".sidebar-backdrop").click({ position: { x: 370, y: 400 } });
    await expect(barre).not.toBeInViewport();
  });

  test("UI-05 : ouvrir une fenêtre depuis le menu referme le menu", async ({ page }) => {
    await page.goto("/");
    const barre = page.locator("nav.sidebar");
    await page.getByRole("button", { name: "Menu" }).click();
    await barre.getByTitle("Nouvel espace").click();
    await expect(page.getByRole("dialog", { name: "Nouvel espace de travail" })).toBeVisible();
    await expect(barre).not.toBeInViewport();
  });

  test("UI-06 : une fenêtre tient dans l'écran et son bouton de fermeture reste visible", async ({ page }) => {
    await page.goto("/");
    await page.getByRole("button", { name: "Menu" }).click();
    // Fenêtre « Nouveau projet » : la plus haute des fenêtres de la barre latérale
    // DEMO-71 : deux espaces, donc deux « + Projet » ; on prend le premier
    await page.locator("nav.sidebar").getByTitle("Nouveau projet").first().click();
    const fenetre = page.getByRole("dialog");
    await expect(fenetre).toBeVisible();
    const cadre = (await fenetre.boundingBox())!;
    expect(cadre.x).toBeGreaterThanOrEqual(0);
    expect(cadre.y).toBeGreaterThanOrEqual(0);
    expect(cadre.x + cadre.width).toBeLessThanOrEqual(390);
    expect(cadre.y + cadre.height).toBeLessThanOrEqual(844);
    await expect(fenetre.getByRole("button", { name: "Fermer" })).toBeInViewport();
    await fenetre.getByRole("button", { name: "Fermer" }).click();
    await expect(fenetre).toHaveCount(0);
  });
});
