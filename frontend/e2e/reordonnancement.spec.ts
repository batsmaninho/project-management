// Spec 014 : réordonner colonnes et groupes au glisser-déposer (souris).
// Chaque test travaille sur un projet neuf, dans un espace créé pour lui puis supprimé.
// Colonnes d'un projet neuf : Statut, Responsable, Début → Fin, Charge prévue, Charge consommée, Dépend de.
import { expect, test, type Page } from "@playwright/test";
import { creerEspace, groupe, supprimerEspace } from "./comptes";

let espace: { id: number; nom: string; projets: number[] };
const COLONNES = ["Statut", "Responsable", "Début → Fin", "Charge prévue", "Charge consommée", "Dépend de"];

/** Projet neuf, avec des groupes en plus du groupe par défaut (« Nouveau groupe », bleu). */
async function preparer(page: Page, groupes: [string, string][] = [["Groupe B", "#8e4a8c"], ["Groupe C", "#3f8f5f"]]) {
  espace = await creerEspace(page, ["Projet à réordonner"]);
  const projet = espace.projets[0]!;
  for (const [title, color] of groupes) {
    await page.request.post(`/api/boards/${projet}/groups`, { data: { title, color } });
  }
  await page.goto(`/boards/${projet}`);
  await page.getByRole("heading", { level: 1, name: "Projet à réordonner" }).waitFor();
}

test.afterEach(async ({ page }) => {
  await supprimerEspace(page, espace.id);
});

const titresColonnes = (page: Page) => groupe(page, "Nouveau groupe").locator("thead .col-head .editable");
const titresGroupes = (page: Page) => page.locator(".group-title .editable");
const entete = (page: Page, titre: string) => groupe(page, "Nouveau groupe").locator("thead th", { hasText: titre });
const centre = async (page: Page, l: ReturnType<Page["locator"]>) => {
  const b = (await l.boundingBox())!;
  return { x: b.x + b.width / 2, y: b.y + b.height / 2, b };
};

/** Commence à glisser l'en-tête d'une colonne (bouton enfoncé, déplacement au-delà du seuil). */
async function saisirColonne(page: Page, titre: string) {
  const { x, b } = await centre(page, entete(page, titre));
  const y = b.y + b.height - 4;  // bas de l'en-tête, hors du texte du titre
  await page.mouse.move(x, y);
  await page.mouse.down();
  await page.mouse.move(x + 12, y, { steps: 3 });
  return y;
}

test.describe("Colonnes", () => {
  test.beforeEach(async ({ page }) => preparer(page));

  test("ORD-10 ORD-05 ORD-04 ORD-12 : glisser une colonne par son en-tête, avec indicateur de dépose", async ({ page }) => {
    await expect(titresColonnes(page)).toHaveText(COLONNES);
    const { x, b } = await centre(page, entete(page, "Responsable"));
    const y = b.y + b.height - 4;
    // ORD-10 : un petit déplacement (moins de 5 pixels) ne démarre pas le glisser
    await page.mouse.move(x, y);
    await page.mouse.down();
    await page.mouse.move(x + 3, y);
    await expect(page.locator(".drag-ghost")).toHaveCount(0);
    // Au-delà : le glisser démarre
    await page.mouse.move(x + 12, y, { steps: 3 });
    // ORD-05 : copie semi-transparente qui suit le pointeur, place d'origine grisée
    const fantome = page.locator(".drag-ghost");
    await expect(fantome).toHaveText("Responsable");
    await expect(fantome).toHaveCSS("opacity", "0.85");
    await expect(entete(page, "Responsable")).toHaveClass(/drag-origin/);
    // ORD-04 : encore au-dessus de sa propre place, pas d'indicateur
    await expect(page.locator(".drop-bar")).toHaveCount(0);
    // Au-dessus de « Charge consommée » (moitié gauche) : insertion entre « Charge prévue » et elle
    const cible = (await entete(page, "Charge consommée").boundingBox())!;
    await page.mouse.move(cible.x + 10, y, { steps: 10 });
    const fb = (await fantome.boundingBox())!;
    expect(Math.abs(fb.x - (cible.x + 10 + 12))).toBeLessThan(3);  // le fantôme suit le pointeur
    // ORD-12 : barre verticale colorée, sur toute la hauteur de l'en-tête, entre les deux colonnes
    const barre = page.locator(".drop-bar.column");
    await expect(barre).toBeVisible();
    await expect(barre).toHaveCSS("background-color", "rgb(29, 111, 138)");  // couleur d'accent (--primary)
    const bb = (await barre.boundingBox())!;
    const thead = (await groupe(page, "Nouveau groupe").locator("thead").boundingBox())!;
    expect(bb.width).toBe(4);
    expect(Math.round(bb.height)).toBe(Math.round(thead.height));
    expect(Math.abs(bb.x + 2 - cible.x)).toBeLessThan(2);
    await page.mouse.up();
    await expect(page.locator(".drag-ghost")).toHaveCount(0);
    await expect(titresColonnes(page)).toHaveText(
      ["Statut", "Début → Fin", "Charge prévue", "Responsable", "Charge consommée", "Dépend de"]);
    // ORD-10 : relâcher n'a pas ouvert la modification du titre
    await expect(groupe(page, "Nouveau groupe").locator("thead input")).toHaveCount(0);
    // Enregistré : même ordre après rechargement, dans tous les groupes
    await page.reload();
    await expect(titresColonnes(page)).toHaveText(
      ["Statut", "Début → Fin", "Charge prévue", "Responsable", "Charge consommée", "Dépend de"]);
    await expect(groupe(page, "Groupe C").locator("thead .col-head .editable")).toHaveText(
      ["Statut", "Début → Fin", "Charge prévue", "Responsable", "Charge consommée", "Dépend de"]);
  });

  test("ORD-10 : un simple clic sur l'en-tête garde son comportement (modifier le titre)", async ({ page }) => {
    await entete(page, "Responsable").locator(".editable").click();
    await expect(groupe(page, "Nouveau groupe").locator("thead input")).toHaveValue("Responsable");
    await expect(page.locator(".drag-ghost")).toHaveCount(0);
    await page.keyboard.press("Escape");
  });

  test("ORD-11 : rien ne se dépose avant la colonne « Élément »", async ({ page }) => {
    const y = await saisirColonne(page, "Charge prévue");
    // Pointeur au-dessus de la colonne « Élément » : insertion au plus tôt avant « Statut »
    const nom = (await groupe(page, "Nouveau groupe").locator("thead th.name-col").boundingBox())!;
    await page.mouse.move(nom.x + 20, y, { steps: 10 });
    const statut = (await entete(page, "Statut").boundingBox())!;
    const bb = (await page.locator(".drop-bar.column").boundingBox())!;
    expect(Math.abs(bb.x + 2 - statut.x)).toBeLessThan(2);
    await page.mouse.up();
    await expect(titresColonnes(page)).toHaveText(
      ["Charge prévue", "Statut", "Responsable", "Début → Fin", "Charge consommée", "Dépend de"]);
    await expect(groupe(page, "Nouveau groupe").locator("thead th").nth(1)).toHaveText("Élément");
  });

  test("ORD-06 : Échap, ou lâcher hors du tableau, annule le déplacement", async ({ page }) => {
    let y = await saisirColonne(page, "Responsable");
    const cible = (await entete(page, "Charge consommée").boundingBox())!;
    await page.mouse.move(cible.x + cible.width - 10, y, { steps: 10 });
    await expect(page.locator(".drop-bar")).toBeVisible();
    await page.keyboard.press("Escape");
    await expect(page.locator(".drag-ghost")).toHaveCount(0);
    await page.mouse.up();
    await expect(titresColonnes(page)).toHaveText(COLONNES);
    // Lâcher sur la barre latérale, hors de la zone du tableau
    y = await saisirColonne(page, "Responsable");
    await page.mouse.move(100, y, { steps: 10 });
    await expect(page.locator(".drop-bar")).toHaveCount(0);
    await page.mouse.up();
    await expect(titresColonnes(page)).toHaveText(COLONNES);
  });

  test("ORD-07 : l'ordre change dès la dépose ; si l'enregistrement échoue, il est rétabli avec un message", async ({ page }) => {
    // Le serveur répond lentement, puis refuse
    await page.route("**/api/columns/*", async (route) => {
      if (route.request().method() !== "PATCH") return route.continue();
      await new Promise((r) => setTimeout(r, 1500));
      await route.fulfill({ status: 500, body: "{}" });
    });
    const y = await saisirColonne(page, "Responsable");
    const cible = (await entete(page, "Charge consommée").boundingBox())!;
    await page.mouse.move(cible.x + cible.width - 10, y, { steps: 10 });
    await page.mouse.up();
    // Avant la réponse du serveur : nouvel ordre affiché
    await expect(titresColonnes(page)).toHaveText(
      ["Statut", "Début → Fin", "Charge prévue", "Charge consommée", "Responsable", "Dépend de"], { timeout: 1000 });
    // Après le refus : message et ancien ordre
    await expect(page.locator(".toast")).toHaveText("Le déplacement n'a pas pu être enregistré.");
    await expect(titresColonnes(page)).toHaveText(COLONNES);
  });

  test("ORD-13 : près du bord droit du tableau, il défile tout seul pendant le glisser", async ({ page }) => {
    await page.setViewportSize({ width: 800, height: 800 });
    const zone = page.locator(".board-scroll");
    expect(await zone.evaluate((el) => el.scrollLeft)).toBe(0);
    const y = await saisirColonne(page, "Statut");
    const z = (await zone.boundingBox())!;
    await page.mouse.move(z.x + z.width - 15, y, { steps: 10 });
    await expect.poll(() => zone.evaluate((el) => el.scrollLeft)).toBeGreaterThan(50);
    await page.keyboard.press("Escape");
    await page.mouse.up();
  });
});

test.describe("Groupes", () => {
  test("ORD-20 ORD-21 ORD-22 ORD-24 : glisser un groupe par sa poignée ; tous repliés pendant le glisser", async ({ page }) => {
    await preparer(page);
    const projet = espace.projets[0]!;
    const t = (await (await page.request.get(`/api/boards/${projet}`)).json()) as { groups: { id: number; title: string }[] };
    const idC = t.groups.find((g) => g.title === "Groupe C")!.id;
    for (const name of ["Tâche C1", "Tâche C2"]) {
      await page.request.post(`/api/boards/${projet}/items`, { data: { group_id: idC, name } });
    }
    await page.reload();
    await expect(titresGroupes(page)).toHaveText(["Nouveau groupe", "Groupe B", "Groupe C"]);
    // « Groupe B » replié avant le glisser : il le restera après
    await groupe(page, "Groupe B").locator(".caret").click();
    // ORD-20 : la poignée ⋮⋮ n'apparaît qu'au survol du titre du groupe
    const poignee = groupe(page, "Groupe C").locator(".drag-handle");
    await expect(poignee).toBeHidden();
    await groupe(page, "Groupe C").locator(".group-title").hover();
    await expect(poignee).toBeVisible();
    await expect(poignee).toHaveText("⋮⋮");
    const { x, y } = await centre(page, poignee);
    await page.mouse.move(x, y);
    await page.mouse.down();
    await page.mouse.move(x, y - 10, { steps: 3 });
    // ORD-21 : tous les groupes repliés pendant le glisser (titre et nombre d'éléments seulement)
    await expect(page.locator("table.grid")).toHaveCount(0);
    await expect(groupe(page, "Groupe C").locator(".group-count")).toHaveText(/^2 éléments · /);
    // Au-dessus du premier groupe
    const premier = (await page.locator("[data-group-id]").first().boundingBox())!;
    await page.mouse.move(x, premier.y + 4, { steps: 10 });
    // ORD-22 : ligne horizontale épaisse, de la couleur du groupe déplacé, avant le premier groupe
    const barre = page.locator(".drop-bar.group");
    await expect(barre).toBeVisible();
    await expect(barre).toHaveCSS("background-color", "rgb(63, 143, 95)");
    const bb = (await barre.boundingBox())!;
    expect(bb.height).toBe(4);
    expect(bb.width).toBeGreaterThan(300);
    expect(bb.y).toBeLessThan(premier.y);
    await page.mouse.up();
    await expect(titresGroupes(page)).toHaveText(["Groupe C", "Nouveau groupe", "Groupe B"]);
    // ORD-21 : chaque groupe retrouve son état d'avant (B replié, les autres dépliés)
    await expect(groupe(page, "Groupe C").locator("table.grid")).toBeVisible();
    await expect(groupe(page, "Nouveau groupe").locator("table.grid")).toBeVisible();
    await expect(groupe(page, "Groupe B").locator("table.grid")).toHaveCount(0);
    // ORD-24 : le groupe a emporté ses éléments, dans leur ordre ; enregistré après rechargement
    await page.reload();
    await expect(titresGroupes(page)).toHaveText(["Groupe C", "Nouveau groupe", "Groupe B"]);
    await expect(groupe(page, "Groupe C").locator("tbody .item-name .editable")).toHaveText(["Tâche C1", "Tâche C2"]);
  });

  test("ORD-06 ORD-21 ORD-25 : Échap annule ; rien ne se dépose après « + Ajouter un groupe »", async ({ page }) => {
    await preparer(page);
    await groupe(page, "Nouveau groupe").locator(".group-title").hover();
    const { x, y } = await centre(page, groupe(page, "Nouveau groupe").locator(".drag-handle"));
    await page.mouse.move(x, y);
    await page.mouse.down();
    await page.mouse.move(x, y + 10, { steps: 3 });
    await expect(page.locator("table.grid")).toHaveCount(0);  // groupes repliés (ORD-21)
    // Tout en bas, sous « + Ajouter un groupe » : la dépose se fait au plus tard après le dernier groupe
    const ajout = (await page.getByRole("button", { name: "＋ Ajouter un groupe" }).boundingBox())!;
    await page.mouse.move(x, ajout.y + ajout.height, { steps: 10 });
    const dernier = (await page.locator("[data-group-id]").last().boundingBox())!;
    const bb = (await page.locator(".drop-bar.group").boundingBox())!;
    expect(bb.y).toBeGreaterThan(dernier.y + 10);  // après le dernier groupe…
    expect(bb.y).toBeLessThan(ajout.y);           // … et avant « + Ajouter un groupe »
    // Échap : rien ne change, et les groupes se déplient à nouveau
    await page.keyboard.press("Escape");
    await page.mouse.up();
    await expect(titresGroupes(page)).toHaveText(["Nouveau groupe", "Groupe B", "Groupe C"]);
    await expect(page.locator("table.grid")).toHaveCount(3);
  });

  test("ORD-23 : près du bas de la fenêtre, la page défile pendant le glisser d'un groupe", async ({ page }) => {
    const groupes: [string, string][] = Array.from({ length: 12 }, (_, i) => [`Groupe ${i + 2}`, "#8e4a8c"]);
    await preparer(page, groupes);
    await page.setViewportSize({ width: 1400, height: 500 });
    await groupe(page, "Nouveau groupe").locator(".group-title").hover();
    const { x, y } = await centre(page, groupe(page, "Nouveau groupe").locator(".drag-handle"));
    await page.mouse.move(x, y);
    await page.mouse.down();
    await page.mouse.move(x, y + 10, { steps: 3 });
    expect(await page.evaluate(() => window.scrollY)).toBe(0);
    await page.mouse.move(x, 490, { steps: 10 });
    await expect.poll(() => page.evaluate(() => window.scrollY)).toBeGreaterThan(50);
    await page.keyboard.press("Escape");
    await page.mouse.up();
  });
});
