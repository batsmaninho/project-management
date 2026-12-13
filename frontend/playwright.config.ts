// Tests d'interface (Playwright) : un vrai navigateur pilote l'application complète.
// Lancement : docker compose run --rm e2e   (voir docker-compose.yml, profil « tests »)
import { defineConfig, devices } from "@playwright/test";

const ETAT = process.env.E2E_ETAT ?? "e2e/.etat";

export default defineConfig({
  testDir: "./e2e",
  outputDir: process.env.E2E_RESULTATS ?? "e2e/.resultats",
  // Les tests partagent une base : un seul navigateur à la fois, dans l'ordre des fichiers.
  workers: 1,
  fullyParallel: false,
  retries: 0,
  reporter: [["list"]],
  globalSetup: "./e2e/preparation.ts",
  // Le 13/12/2026, les tâches de démonstration (2027) ne sont pas encore en retard :
  // les tests qui ont besoin d'une date fixent eux-mêmes « aujourd'hui » (page.clock).
  use: {
    baseURL: process.env.E2E_BASE_URL ?? "http://localhost:8000",
    locale: "fr-FR",
    timezoneId: "Europe/Paris",
    storageState: `${ETAT}/admin.json`,
    trace: "retain-on-failure",
  },
  projects: [{ name: "ordinateur", use: { ...devices["Desktop Chrome"], viewport: { width: 1400, height: 900 } } }],
});
