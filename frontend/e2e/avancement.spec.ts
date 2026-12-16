// Spec 010, UI-39 : avancement de chaque groupe à côté de son titre.
// Projet de démonstration « Dématérialisation des factures fournisseurs » (DEMO-34) : ses dates sont
// calculées depuis le jour du remplissage, donc ses tâches en retard le restent quel que soit le jour du test.
// Ce test ne modifie rien.
import { expect, test } from "@playwright/test";
import { groupe, ouvrirProjet } from "./comptes";

const FACTURES = "Dématérialisation des factures fournisseurs";

test.beforeEach(async ({ page }) => {
  await ouvrirProjet(page, FACTURES);
});

test("UI-39 PORT-10 PORT-11 SUB-06 : nombre d'éléments, de terminés et d'éléments en retard par groupe", async ({ page }) => {
  // Tout est terminé : pas de mention « en retard »
  const solution = groupe(page, "Choix de la solution").locator(".group-count");
  await expect(solution).toHaveText("2 éléments · 2 terminés");
  await expect(solution.locator(".group-overdue")).toHaveCount(0);

  // « Connecteur avec l'ERP » est bloqué et sa fin est dépassée ; ses 3 sous-éléments ne comptent pas
  const integration = groupe(page, "Intégration").locator(".group-count");
  await expect(integration).toHaveText("2 éléments · 1 terminé · 1 en retard");

  // Rien n'est terminé et toutes les dates sont passées, jalon « Mise en service » compris
  const deploiement = groupe(page, "Déploiement").locator(".group-count");
  await expect(deploiement).toHaveText("3 éléments · 0 terminé · 3 en retard");
  // « en retard » est en rouge (couleur d'alerte, brique), le reste en gris
  await expect(deploiement.locator(".group-overdue")).toHaveCSS("color", "rgb(194, 65, 12)");
  await expect(deploiement).toHaveCSS("color", "rgb(107, 114, 128)");
});

test("UI-39 : pendant une recherche, les nombres portent sur les éléments affichés", async ({ page }) => {
  await page.locator(".toolbar").getByPlaceholder("🔍 Rechercher").fill("Formation des comptables");
  await expect(groupe(page, "Déploiement").locator(".group-count")).toHaveText("1 élément · 0 terminé · 1 en retard");
});
