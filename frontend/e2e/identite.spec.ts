// Spec 010, section « Identité visuelle » (UI-80 à UI-85). UI-82 et UI-86 sont vérifiées côté API.
// Ces tests ne modifient rien.
import { readdirSync, readFileSync, statSync } from "node:fs";
import { join, relative } from "node:path";
import { expect, test } from "@playwright/test";
import { DEMO, groupe, ligne, ouvrirProjet } from "./comptes";

const PALETTE = [
  ["pétrole", "rgb(29, 111, 138)"], ["indigo", "rgb(79, 91, 213)"], ["prune", "rgb(142, 74, 140)"],
  ["sauge", "rgb(63, 143, 95)"], ["ambre", "rgb(217, 119, 6)"], ["brique", "rgb(194, 65, 12)"],
  ["ardoise", "rgb(100, 116, 139)"], ["sable", "rgb(176, 138, 74)"],
] as const;

function fichiers(dossier: string): string[] {
  return readdirSync(dossier).flatMap((nom) => {
    const chemin = join(dossier, nom);
    return statSync(chemin).isDirectory() ? fichiers(chemin) : [chemin];
  });
}

test("UI-80 : aucun code couleur dans l'interface en dehors de palette.ts", () => {
  const src = join(process.cwd(), "src");  // lancé depuis frontend/
  const codes = /#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b|rgba?\(|hsla?\(/;
  const sources = fichiers(src).filter((f) => /\.(tsx?|css)$/.test(f));
  expect(sources.length).toBeGreaterThan(20);
  const fautifs = sources
    .filter((f) => relative(src, f) !== "palette.ts")
    .flatMap((f) => readFileSync(f, "utf-8").split("\n")
      .map((l, i) => (codes.test(l) ? `${relative(src, f)}:${i + 1} ${l.trim()}` : null))
      .filter((x): x is string => x !== null));
  expect(fautifs).toEqual([]);
});

test("UI-80 UI-85 : la palette est appliquée : couleur principale pétrole, texte et texte secondaire", async ({ page }) => {
  await ouvrirProjet(page, DEMO.erp);
  const racine = await page.evaluate(() => getComputedStyle(document.documentElement).getPropertyValue("--primary").trim());
  expect(racine).toBe("#1d6f8a");
  await expect(page.locator(".toolbar").getByRole("button", { name: /Nouvel élément/ })).toHaveCSS("background-color", "rgb(29, 111, 138)");
  await expect(page.locator(".tabs button.active")).toHaveCSS("color", "rgb(29, 111, 138)");
  await expect(page.locator("body")).toHaveCSS("color", "rgb(31, 41, 55)");
  await expect(groupe(page, "Cadrage").locator(".group-count")).toHaveCSS("color", "rgb(107, 114, 128)");
});

test("UI-81 : le menu du groupe propose les 8 couleurs de la palette, dans l'ordre", async ({ page }) => {
  await ouvrirProjet(page, DEMO.erp);
  const cadrage = groupe(page, "Cadrage");
  await cadrage.getByTitle("Options du groupe").click();
  const pastilles = page.locator(".popover .swatch");
  await expect(pastilles).toHaveCount(8);
  for (const [i, [, couleur]] of PALETTE.entries()) {
    await expect(pastilles.nth(i)).toHaveCSS("background-color", couleur);
  }
  // La couleur actuelle de « Cadrage » (pétrole, la première) est cochée
  await expect(pastilles.nth(0)).toHaveClass(/current/);
  await page.keyboard.press("Escape");
});

test("UI-84 : la pastille d'une personne a une couleur calculée d'après son nom, la même partout", async ({ page }) => {
  await ouvrirProjet(page, DEMO.erp);
  // Camille Martin → pétrole, Léa Dubois → ambre, dans le tableau…
  const camille = ligne(page, "Recueil des besoins métiers").locator(".avatar");
  const lea = ligne(page, "Reprise des données fournisseurs").locator(".avatar");
  await expect(camille).toHaveText("CM");
  await expect(camille).toHaveCSS("background-color", "rgb(29, 111, 138)");
  await expect(lea).toHaveText("LD");
  await expect(lea).toHaveCSS("background-color", "rgb(217, 119, 6)");
  // … et dans le Kanban
  await page.locator(".tabs").getByRole("button", { name: "Kanban" }).click();
  const carte = (nom: string) => page.locator(".kanban-card", { hasText: nom });
  await expect(carte("Recueil des besoins métiers").locator(".avatar")).toHaveCSS("background-color", "rgb(29, 111, 138)");
  await expect(carte("Reprise des données fournisseurs").locator(".avatar")).toHaveCSS("background-color", "rgb(217, 119, 6)");
});
