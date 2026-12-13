import { expect, test, type Locator, type Page } from "@playwright/test";
import { creerEspace, supprimerEspace } from "./comptes";

// Onglet Gantt (DEP-40) et chronologie de la fenêtre d'impact (DEP-53), sur un projet créé pour le test :
//   Groupe « Étude » :      Analyse 01/03/2027 → 05/03/2027
//                           Conception 06/03 → 10/03, dépend d'Analyse
//                           ◆ Validation 11/03, jalon, dépend de Conception
//   Groupe « Déploiement » : Formation 20/03 → 22/03, sans dépendance

let espace: { id: number; projets: number[] };
let projet: number;

test.beforeEach(async ({ page }) => {
  espace = await creerEspace(page, ["Projet Gantt"]);
  projet = espace.projets[0]!;
  const tableau = (await (await page.request.get(`/api/boards/${projet}`)).json()) as
    { groups: { id: number }[]; columns: { id: number; type: string }[] };
  const chrono = String(tableau.columns.find((c) => c.type === "timeline")!.id);
  const dep = String(tableau.columns.find((c) => c.type === "dependency")!.id);
  const etude = tableau.groups[0]!.id;
  await page.request.patch(`/api/groups/${etude}`, { data: { title: "Étude" } });
  const deploiement = ((await (await page.request.post(`/api/boards/${projet}/groups`,
    { data: { title: "Déploiement", color: "#00c875" } })).json()) as { id: number }).id;
  const creer = async (group_id: number, name: string, values: object, is_milestone = false) => {
    const rep = await page.request.post(`/api/boards/${projet}/items`, { data: { group_id, name, values, is_milestone } });
    if (!rep.ok()) throw new Error(`Création de « ${name} » : ${rep.status()} ${await rep.text()}`);
    return ((await rep.json()) as { id: number }).id;
  };
  const analyse = await creer(etude, "Analyse", { [chrono]: { start: "2027-03-01", end: "2027-03-05" } });
  const conception = await creer(etude, "Conception",
    { [chrono]: { start: "2027-03-06", end: "2027-03-10" }, [dep]: [analyse] });
  await creer(etude, "Validation", { [chrono]: { start: "2027-03-11", end: "2027-03-11" }, [dep]: [conception] }, true);
  await creer(deploiement, "Formation", { [chrono]: { start: "2027-03-20", end: "2027-03-22" } });
  await page.goto(`/boards/${projet}`);
  await page.locator(".tabs").getByRole("button", { name: "Gantt" }).click();
  await page.locator(".gantt-project").waitFor();
});

test.afterEach(async ({ page }) => {
  await supprimerEspace(page, espace.id);
});

const barre = (page: Page, nom: string) => page.locator(".gantt-project .gp-bar", { hasText: nom });

/** Glisse l'élément `de` de `jours` jours vers la droite (vers la gauche si négatif). */
async function glisser(page: Page, de: Locator, jours: number, largeurJour: number) {
  const b = (await de.boundingBox())!;
  const x = b.x + b.width / 2, y = b.y + b.height / 2;
  await page.mouse.move(x, y);
  await page.mouse.down();
  await page.mouse.move(x + jours * largeurJour + 4, y, { steps: 10 });
  await page.mouse.up();
}

/** Largeur d'un jour à l'écran, lue sur la barre `nom`, longue de `duree` jours. */
async function largeurJour(page: Page, nom: string, duree: number) {
  return (await barre(page, nom).boundingBox())!.width / duree;
}

test("DEP-40 : une barre par élément, regroupées par groupe, losange pour le jalon, flèches de dépendance", async ({ page }) => {
  const gantt = page.locator(".gantt-project");
  // Libellés : les groupes, chacun suivi de ses éléments, dans l'ordre du tableau
  await expect(gantt.locator(".gp-labels .gp-row")).toHaveText(["Étude", /^Analyse/, /^Conception/, "◆Validation", "Déploiement", /^Formation/]);
  // Une barre par tâche, un losange pour le jalon
  await expect(gantt.locator(".gp-bar")).toHaveCount(3);
  await expect(barre(page, "Analyse")).toHaveAttribute("title", "Analyse : 01/03/2027 → 05/03/2027");
  await expect(gantt.locator(".gp-milestone")).toHaveCount(1);
  await expect(gantt.locator(".gp-milestone")).toHaveAttribute("title", "◆ Validation : 11/03/2027");
  // Les barres prennent la couleur de leur groupe
  await expect(barre(page, "Formation")).toHaveCSS("background-color", "rgb(0, 200, 117)");
  // Deux flèches : Analyse → Conception, Conception → Validation
  await expect(gantt.locator("svg.gp-arrows > path")).toHaveCount(2);
  // Les barres sont à leur place : Conception commence là où Analyse finit (+1 jour)
  const jour = await largeurJour(page, "Analyse", 5);
  const a = (await barre(page, "Analyse").boundingBox())!;
  const c = (await barre(page, "Conception").boundingBox())!;
  expect(Math.round(c.x - a.x)).toBe(Math.round(5 * jour));
});

test("DEP-40 : étirer la fin d'une barre sans élément dépendant enregistre directement les dates", async ({ page }) => {
  const jour = await largeurJour(page, "Formation", 3);
  await barre(page, "Formation").hover();
  await glisser(page, barre(page, "Formation").locator(".gp-handle.end"), 2, jour);
  // Pas de fenêtre d'impact (DEP-50 : aucun autre élément décalé)
  await expect(page.getByRole("heading", { name: "Impact sur le planning" })).toHaveCount(0);
  await expect(barre(page, "Formation")).toHaveAttribute("title", "Formation : 20/03/2027 → 24/03/2027");
  // Enregistré : visible après rechargement
  await page.reload();
  await page.locator(".tabs").getByRole("button", { name: "Gantt" }).click();
  await expect(barre(page, "Formation")).toHaveAttribute("title", "Formation : 20/03/2027 → 24/03/2027");
  // Étirer le début vers la gauche avance le début, la fin ne bouge pas
  await barre(page, "Formation").hover();
  await glisser(page, barre(page, "Formation").locator(".gp-handle.start"), -1, jour);
  await expect(barre(page, "Formation")).toHaveAttribute("title", "Formation : 19/03/2027 → 24/03/2027");
});

test("DEP-40 DEP-53 : déplacer une barre ouvre la fenêtre d'impact ; Annuler la remet en place, Appliquer décale les suivants", async ({ page }) => {
  const jour = await largeurJour(page, "Analyse", 5);
  // Analyse est déplacée de 3 jours : Conception et Validation doivent suivre
  await glisser(page, barre(page, "Analyse"), 3, jour);
  const fenetre = page.locator(".modal", { has: page.getByRole("heading", { name: "Impact sur le planning" }) });
  await expect(fenetre).toBeVisible();
  await expect(fenetre.locator(".impact-change")).toContainText("Analyse : 01/03/2027 → 05/03/2027⟹04/03/2027 → 08/03/2027");

  // DEP-53 : chronologie globale, tous les éléments datés du projet, dans l'ordre du tableau
  const chrono = fenetre.locator(".impact-timeline");
  await expect(chrono.locator(".gp-row")).toHaveText(["Analyse", "Conception", "◆Validation", "Formation"]);
  // L'élément modifié et les éléments décalés sont mis en évidence ; Formation, non touchée, ne l'est pas
  await expect(chrono.locator(".gp-row.edited")).toHaveText(["Analyse"]);
  await expect(chrono.locator(".gp-row.shifted")).toHaveText(["Conception", "◆Validation"]);
  // Position actuelle en grisé pour chaque élément décalé (2 barres et le jalon), nouvelle position en couleur
  await expect(chrono.locator(".gp-bar.ghost")).toHaveCount(2);
  await expect(chrono.locator(".gp-milestone.ghost")).toHaveCount(1);
  await expect(chrono.locator(".gp-bar.highlight")).toHaveCount(2);
  await expect(chrono.locator(".gp-milestone.highlight")).toHaveCount(1);
  await expect(chrono.locator(".gp-bar:not(.ghost)")).toHaveCount(3);  // Analyse, Conception, Formation
  // L'élément modifié est dans la couleur principale ; la nouvelle barre est 3 jours après l'ancienne
  const lignes = chrono.locator(".gp-canvas > div:not(.tl-marker)");
  const ancienne = (await lignes.nth(0).locator(".gp-bar.ghost").boundingBox())!;
  const nouvelle = lignes.nth(0).locator(".gp-bar:not(.ghost)");
  await expect(nouvelle).toHaveCSS("background-color", "rgb(61, 109, 234)");
  const jourFenetre = ancienne.width / 5;
  expect(Math.round((await nouvelle.boundingBox())!.x - ancienne.x)).toBe(Math.round(3 * jourFenetre));

  // Annuler : rien n'est modifié, la barre revient à sa place
  await fenetre.getByRole("button", { name: "Annuler" }).click();
  await expect(fenetre).toHaveCount(0);
  await expect(barre(page, "Analyse")).toHaveAttribute("title", "Analyse : 01/03/2027 → 05/03/2027");
  await expect(barre(page, "Conception")).toHaveAttribute("title", "Conception : 06/03/2027 → 10/03/2027");

  // Appliquer : la barre et ses suivants sont décalés de 3 jours (DEP-24)
  await glisser(page, barre(page, "Analyse"), 3, jour);
  await fenetre.getByRole("button", { name: /^Appliquer/ }).click();
  await expect(fenetre).toHaveCount(0);
  await expect(barre(page, "Analyse")).toHaveAttribute("title", "Analyse : 04/03/2027 → 08/03/2027");
  await expect(barre(page, "Conception")).toHaveAttribute("title", "Conception : 09/03/2027 → 13/03/2027");
  await expect(page.locator(".gantt-project .gp-milestone")).toHaveAttribute("title", "◆ Validation : 14/03/2027");
  await expect(barre(page, "Formation")).toHaveAttribute("title", "Formation : 20/03/2027 → 22/03/2027");
});
