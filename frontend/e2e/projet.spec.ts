// Spec 010 : vue Kanban et fiche projet ; spec 011 : sous-éléments dans le Kanban.
// Projet de démonstration « Déploiement nouvel ERP ». Ces tests ne modifient rien.
import { expect, test, type Page } from "@playwright/test";
import { DEMO, ouvrirProjet } from "./comptes";

const colonne = (page: Page, statut: string) =>
  page.locator(".kanban-col", { has: page.locator(".kanban-col-head", { hasText: statut }) });
const carte = (page: Page, nom: string) => page.locator(".kanban-card", { hasText: nom });

test.describe("Kanban", () => {
  test("UI-40 : une colonne par étiquette de statut, plus « Sans statut »", async ({ page }) => {
    await ouvrirProjet(page, DEMO.erp);
    await page.locator(".tabs").getByRole("button", { name: "Kanban" }).click();
    await expect(page.locator(".kanban-col-head > span:first-child"))
      .toHaveText(["À faire", "En cours", "Bloqué", "Terminé", "Sans statut"]);
    // Chaque tâche dans la colonne de son statut, avec le nombre de cartes
    await expect(colonne(page, "À faire").locator(".kanban-card")).toHaveCount(4);
    await expect(colonne(page, "À faire").locator(".kanban-col-head")).toContainText("4");
    await expect(colonne(page, "En cours").locator(".kanban-card")).toHaveCount(2);
    await expect(colonne(page, "Bloqué").locator(".kanban-card")).toHaveText([/Reprise des données fournisseurs/]);
    await expect(colonne(page, "Terminé").locator(".kanban-card")).toHaveCount(2);
    await expect(colonne(page, "Sans statut").locator(".kanban-card")).toHaveCount(0);
  });

  test("UI-42 : une carte affiche nom, groupe, responsable et échéance, en rouge si dépassée", async ({ page }) => {
    // Le 20/03/2027 : « Reprise des données fournisseurs » (fin le 01/03/2027, bloquée) est en retard
    await page.clock.setFixedTime(new Date("2027-03-20T10:00:00"));
    await ouvrirProjet(page, DEMO.erp);
    await page.locator(".tabs").getByRole("button", { name: "Kanban" }).click();
    const reprise = carte(page, "Reprise des données fournisseurs");
    await expect(reprise).toContainText("Paramétrage");
    await expect(reprise.locator(".avatar")).toHaveText("LD");  // Léa Dubois
    const echeance = reprise.getByText("01/03/2027");
    await expect(echeance).toBeVisible();
    await expect(echeance).toHaveCSS("color", "rgb(194, 65, 12)");
    // Échéance dépassée mais tâche terminée : pas en rouge
    const recueil = carte(page, "Recueil des besoins métiers");
    await expect(recueil).toContainText("Cadrage");
    await expect(recueil.getByText("15/01/2027")).not.toHaveCSS("color", "rgb(194, 65, 12)");
    // Échéance à venir : pas en rouge
    await expect(carte(page, "Plan de formation").getByText("15/04/2027")).not.toHaveCSS("color", "rgb(194, 65, 12)");
  });

  test("SUB-23 : les sous-éléments n'ont pas de carte ; la carte de la tâche montre le compteur", async ({ page }) => {
    await ouvrirProjet(page, DEMO.erp);
    await page.locator(".tabs").getByRole("button", { name: "Kanban" }).click();
    await expect(page.locator(".kanban-card")).toHaveCount(9);
    for (const sous of ["Fournisseurs actifs", "Fournisseurs inactifs", "Contrôle qualité des données"]) {
      await expect(page.locator(".kanban-card", { hasText: sous })).toHaveCount(0);
    }
    await expect(carte(page, "Reprise des données fournisseurs").locator(".sub-count")).toHaveText("1/3");
  });
});

test.describe("Fiche projet", () => {
  test.beforeEach(async ({ page }) => {
    await ouvrirProjet(page, DEMO.erp);
    await page.locator(".tabs").getByRole("button", { name: "Fiche projet" }).click();
  });

  test("UI-50 : formulaire : description, chef de projet, commanditaire, phase, priorité, dates, budgets", async ({ page }) => {
    const fiche = page.locator(".sheet");
    for (const champ of ["Description", "Chef de projet", "Commanditaire", "Phase", "Priorité", "Début", "Fin prévue",
      "Budget prévu (€)", "Budget consommé (€)"]) {
      await expect(fiche.locator("label", { hasText: champ }).first()).toBeVisible();
    }
    // Valeurs du projet de démonstration
    await expect(fiche.locator("textarea").first()).toHaveValue("Projet de migration ERP 2027");
    await expect(fiche.locator('input[value="Direction financière"]')).toBeVisible();
    await expect(fiche.locator('input[type="date"]').first()).toHaveValue("2027-01-04");
    await expect(fiche.locator('input[type="number"]').first()).toHaveValue("450000");
    await expect(fiche.locator("select").filter({ hasText: "Réalisation" }).first()).toHaveValue("execution");
  });

  test("UI-51 UI-83 : météo : avis du chef de projet modifiable et, s'il existe, avis et commentaire du portefeuille", async ({ page }) => {
    const meteo = page.locator(".weather-table tr");
    await expect(meteo.locator("td:first-child")).toHaveText(["Globale", "Coût", "Délai", "Ressources"]);
    // Avis du chef de projet : trois choix par axe (Délai : rouge dans les données de démonstration)
    const delai = meteo.filter({ hasText: "Délai" });
    await expect(delai.getByRole("button")).toHaveText(["Vert", "Orange", "Rouge"]);
    await expect(delai.getByRole("button", { name: "Rouge" })).toHaveCSS("background-color", "rgb(194, 65, 12)");
    // Ressources : surchargée en rouge par le portefeuille, avec son commentaire
    await expect(meteo.filter({ hasText: "Ressources" })).toContainText("Portefeuille : Rouge");
    await expect(meteo.filter({ hasText: "Coût" })).not.toContainText("Portefeuille");
    await expect(page.getByText("Commentaire du portefeuille : Intégrateur en sous-effectif")).toBeVisible();
    // Modifier sans enregistrer : « Annuler » redevient actif, puis remet la fiche en l'état
    await delai.getByRole("button", { name: "Vert" }).click();
    await expect(page.getByRole("button", { name: "Annuler" })).toBeEnabled();
    await page.getByRole("button", { name: "Annuler" }).click();
    await expect(delai.getByRole("button", { name: "Rouge" })).toHaveCSS("background-color", "rgb(194, 65, 12)");
  });

  test("UI-52 : bloc Portefeuille : nom et état du rattachement", async ({ page }) => {
    const bloc = page.locator(".card", { has: page.getByRole("heading", { name: "Portefeuille", exact: true }) });
    await expect(bloc.getByText(DEMO.portefeuille)).toBeVisible();
    await expect(bloc.getByText("Approuvé")).toBeVisible();
  });

  test("UI-53 : rappel des indicateurs calculés et de la criticité", async ({ page }) => {
    const bloc = page.locator(".card", { has: page.getByRole("heading", { name: "Indicateurs" }) });
    await expect(bloc.locator(".stat", { hasText: "Avancement" })).toContainText("22 %");
    await expect(bloc.locator(".stat", { hasText: "Éléments en retard" })).toContainText("0");
    await expect(bloc.locator(".stat", { hasText: "Projet en retard" })).toContainText("Non");
    // Criticité 5 sur 5 : les cinq crans allumés
    await expect(bloc.locator(".stat", { hasText: "Criticité" }).locator(".crit span.on")).toHaveCount(5);
  });

  test("UI-53 : une fois les échéances et la fin prévue passées, éléments et projet sont en retard", async ({ page }) => {
    await page.clock.setFixedTime(new Date("2027-07-01T10:00:00"));
    await ouvrirProjet(page, DEMO.erp);
    await page.locator(".tabs").getByRole("button", { name: "Fiche projet" }).click();
    const bloc = page.locator(".card", { has: page.getByRole("heading", { name: "Indicateurs" }) });
    // Au 01/07/2027, les 7 tâches non terminées ont toutes dépassé leur fin ; fin prévue du projet : 30/06/2027
    await expect(bloc.locator(".stat", { hasText: "Éléments en retard" }).locator("strong")).toHaveText("7");
    await expect(bloc.locator(".stat", { hasText: "Projet en retard" }).locator("strong")).toHaveText("Oui");
  });
});
