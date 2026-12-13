import { expect, test, type Page } from "@playwright/test";
import { DEMO, ligne, ouvrirProjet } from "./comptes";

// UI-38 : un menu qui manquerait de place en bas s'ouvre au-dessus de son élément,
// et ses boutons « Valider » / « Annuler » restent visibles sans faire défiler la page.
// Projet de démonstration, en lecture seule : chaque test ferme le menu par « Annuler ».

const HAUTEUR = 700;
test.use({ viewport: { width: 1400, height: HAUTEUR } });

/** Amène la ligne en bas de l'écran, puis ouvre sa liste « Dépend de ». */
async function ouvrirDependancesEnBas(page: Page, nom: string) {
  const l = ligne(page, nom);
  await l.evaluate((el) => el.scrollIntoView({ block: "end" }));
  const cellule = l.locator(".cell.deps");
  await cellule.click();
  const menu = page.locator(".dep-popover");
  await expect(menu).toBeVisible();
  return { cellule, menu };
}

test("UI-38 : en bas de l'écran, la liste « Dépend de » s'ouvre au-dessus de sa cellule, boutons visibles", async ({ page }) => {
  await ouvrirProjet(page, DEMO.erp);
  const { cellule, menu } = await ouvrirDependancesEnBas(page, "Bascule en production");
  const c = (await cellule.boundingBox())!;
  const m = (await menu.boundingBox())!;
  // La cellule est près du bas : il n'y aurait pas eu la place en dessous
  expect(HAUTEUR - (c.y + c.height)).toBeLessThan(m.height);
  // Le menu est au-dessus de la cellule, entièrement dans l'écran
  expect(m.y + m.height).toBeLessThanOrEqual(c.y + 1);
  expect(m.y).toBeGreaterThanOrEqual(0);
  // « Valider » et « Annuler » sont dans l'écran, sans défilement
  for (const nom of ["Valider", "Annuler"]) {
    const b = (await menu.getByRole("button", { name: nom }).boundingBox())!;
    expect(b.y).toBeGreaterThanOrEqual(0);
    expect(b.y + b.height).toBeLessThanOrEqual(HAUTEUR);
  }
  await menu.getByRole("button", { name: "Annuler" }).click();
  await expect(menu).toHaveCount(0);
});

test("UI-38 : sans place ni au-dessus ni en dessous, la hauteur du menu est limitée et ses boutons restent visibles", async ({ page }) => {
  // Fenêtre très basse : la liste (≈ 400 px) ne tient d'aucun côté
  await page.setViewportSize({ width: 1400, height: 380 });
  await ouvrirProjet(page, DEMO.erp);
  const l = ligne(page, "Bascule en production");
  await l.evaluate((el) => el.scrollIntoView({ block: "center" }));
  await l.locator(".cell.deps").click();
  const menu = page.locator(".dep-popover");
  await expect(menu).toBeVisible();
  const m = (await menu.boundingBox())!;
  expect(m.y).toBeGreaterThanOrEqual(0);
  expect(m.y + m.height).toBeLessThanOrEqual(380);
  // La liste défile dans le menu ; les boutons, eux, sont dans l'écran
  for (const nom of ["Valider", "Annuler"]) {
    const b = (await menu.getByRole("button", { name: nom }).boundingBox())!;
    expect(b.y).toBeGreaterThanOrEqual(0);
    expect(b.y + b.height).toBeLessThanOrEqual(380);
  }
  await menu.getByRole("button", { name: "Annuler" }).click();
});

test("UI-38 : avec de la place en dessous, le menu s'ouvre normalement sous sa cellule", async ({ page }) => {
  await ouvrirProjet(page, DEMO.erp);
  const l = ligne(page, "Recueil des besoins métiers");
  await l.evaluate((el) => el.scrollIntoView({ block: "start" }));
  await page.mouse.wheel(0, -200);  // la ligne n'est pas cachée par l'en-tête collant
  const cellule = l.locator(".cell.deps");
  await cellule.click();
  const menu = page.locator(".dep-popover");
  await expect(menu).toBeVisible();
  const c = (await cellule.boundingBox())!;
  const m = (await menu.boundingBox())!;
  expect(m.y).toBeGreaterThanOrEqual(c.y + c.height - 1);
  await menu.getByRole("button", { name: "Annuler" }).click();
});
