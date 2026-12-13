// Spec 010 (interface) : page de connexion et page d'arrivée.
import { expect, test } from "@playwright/test";
import { ADMIN, DEMO, LECTEUR, NOUVEAU } from "./comptes";

test.describe("Sans être connecté", () => {
  test.use({ storageState: { cookies: [], origins: [] } });

  test("UI-10 UI-11 : la page de connexion demande e-mail et mot de passe, sans lien d'inscription", async ({ page }) => {
    await page.goto("/");
    await expect(page.getByLabel("E-mail")).toBeVisible();
    await expect(page.getByLabel("Mot de passe")).toBeVisible();
    await expect(page.getByRole("button", { name: "Se connecter" })).toBeVisible();
    // UI-10 : le bouton Microsoft n'existe qu'en mode Entra (AUTH_MODE=local ici)
    await expect(page.getByText("Microsoft")).toHaveCount(0);
    // UI-11 : aucun moyen de créer soi-même un compte
    await expect(page.getByText(/inscri|créer un compte/i)).toHaveCount(0);
    await expect(page.getByText("Les comptes sont créés par un administrateur.")).toBeVisible();
  });

  test("UI-10 : un mauvais mot de passe affiche un message d'erreur en français", async ({ page }) => {
    await page.goto("/");
    // Adresse inconnue : n'entame pas le compteur d'échecs d'un vrai compte (AUTH-23)
    await page.getByLabel("E-mail").fill("inconnu@exemple.fr");
    await page.getByLabel("Mot de passe").fill("pas-le-bon-mot-de-passe");
    await page.getByRole("button", { name: "Se connecter" }).click();
    await expect(page.locator(".error")).toContainText(/incorrect|invalide/i);
    await expect(page.getByLabel("E-mail")).toBeVisible();
  });

  // DEMO-71 : gestionnaire des deux portefeuilles, il arrive sur le premier par ordre alphabétique
  test("UI-04 : l'administrateur, gestionnaire d'un portefeuille, arrive sur ce portefeuille", async ({ page }) => {
    await page.goto("/");
    await page.getByLabel("E-mail").fill(ADMIN.email);
    await page.getByLabel("Mot de passe").fill(ADMIN.password);
    await page.getByRole("button", { name: "Se connecter" }).click();
    await expect(page).toHaveURL(/\/portfolios\/\d+$/);
    await expect(page.getByRole("heading", { level: 1 })).toContainText(DEMO.portefeuilleAchats);
  });

  test("UI-04 : sans portefeuille, on arrive sur son premier projet", async ({ page }) => {
    await page.goto("/");
    await page.getByLabel("E-mail").fill(LECTEUR.email);
    await page.getByLabel("Mot de passe").fill(LECTEUR.password);
    await page.getByRole("button", { name: "Se connecter" }).click();
    await expect(page).toHaveURL(/\/boards\/\d+$/);
    await expect(page.getByRole("heading", { level: 1 })).toContainText(DEMO.erp);
  });

  test("UI-04 : sans espace ni portefeuille, une page d'accueil invite à créer un espace", async ({ page }) => {
    await page.goto("/");
    await page.getByLabel("E-mail").fill(NOUVEAU.email);
    await page.getByLabel("Mot de passe").fill(NOUVEAU.password);
    await page.getByRole("button", { name: "Se connecter" }).click();
    await expect(page.getByRole("heading", { name: "Bienvenue" })).toBeVisible();
    await expect(page.getByText("Créez un espace de travail")).toBeVisible();
  });
});
