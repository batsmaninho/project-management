// Spec 010 : espaces (menu, renommer, supprimer, membres, journal), nouveau projet, Kanban.
// Chaque test travaille dans un espace créé pour lui, supprimé à la fin : les données
// de démonstration ne sont pas modifiées.
import { expect, test, type Page } from "@playwright/test";
import { DEMO, NOUVEAU, creerEspace, supprimerEspace } from "./comptes";

let espace: { id: number; nom: string; projets: number[] };

const entree = (page: Page, nom: string) => page.locator("nav.sidebar .ws-name", { hasText: nom });

test.beforeEach(async ({ page }) => {
  espace = await creerEspace(page, ["Projet A", "Projet B"]);
  await page.goto("/");
});

test.afterEach(async ({ page }) => {
  await supprimerEspace(page, espace.id);
});

test("UI-74 : menu « ⋯ » de l'espace pour un propriétaire ; « Renommer » avec le nom actuel prérempli", async ({ page }) => {
  await entree(page, espace.nom).getByTitle("Options de l'espace").click();
  const menu = page.locator(".popover");
  await expect(menu.getByRole("button")).toHaveText(["👥 Membres", "✏️ Renommer", "🗑 Supprimer l'espace"]);
  await expect(menu.getByRole("link", { name: "🕘 Journal" })).toBeVisible();
  await menu.getByRole("button", { name: "✏️ Renommer" }).click();
  const fenetre = page.getByRole("dialog", { name: "Renommer l'espace" });
  const champ = fenetre.getByRole("textbox");
  await expect(champ).toHaveValue(espace.nom);
  // Nom inchangé : bouton inactif
  await expect(fenetre.getByRole("button", { name: "Renommer" })).toBeDisabled();
  const nouveau = `${espace.nom} renommé`;
  await champ.fill(nouveau);
  await fenetre.getByRole("button", { name: "Renommer" }).click();
  await expect(fenetre).toHaveCount(0);
  await expect(entree(page, nouveau)).toBeVisible();
});

test("UI-73 : supprimer un espace demande de retaper son nom exact et annonce ses projets", async ({ page }) => {
  await entree(page, espace.nom).getByTitle("Options de l'espace").click();
  await page.locator(".popover").getByRole("button", { name: "🗑 Supprimer l'espace" }).click();
  const fenetre = page.getByRole("dialog", { name: "Supprimer l'espace" });
  await expect(fenetre).toContainText("ses 2 projets");
  await expect(fenetre.locator("li")).toHaveText(["Projet A", "Projet B"]);
  const bouton = fenetre.getByRole("button", { name: "Supprimer définitivement" });
  await expect(bouton).toBeDisabled();
  // Nom approchant (casse différente, espace en trop) : toujours inactif
  await fenetre.getByRole("textbox").fill(espace.nom.toUpperCase());
  await expect(bouton).toBeDisabled();
  await fenetre.getByRole("textbox").fill(`${espace.nom} `);
  await expect(bouton).toBeDisabled();
  await fenetre.getByRole("textbox").fill(espace.nom);
  await expect(bouton).toBeEnabled();
  await bouton.click();
  // Retour à l'accueil (UI-04) : pour l'administrateur, son portefeuille ; l'espace a disparu
  await expect(page).toHaveURL(/\/portfolios\/\d+$/);
  await expect(entree(page, espace.nom)).toHaveCount(0);
  await expect(page.locator("nav.sidebar").getByRole("link", { name: "Projet A" })).toHaveCount(0);
});

test("UI-15 : « Nouveau projet » : nom et portefeuille facultatif", async ({ page }) => {
  await entree(page, espace.nom).getByTitle("Nouveau projet").click();
  const fenetre = page.getByRole("dialog", { name: "Nouveau projet" });
  const portefeuille = fenetre.locator("select");
  // DEMO-71 : l'administrateur est gestionnaire des deux portefeuilles de démonstration
  await expect(portefeuille.locator("option")).toHaveText(["Aucun — projet local", DEMO.portefeuilleAchats, DEMO.portefeuille]);
  await expect(portefeuille).toHaveValue("");
  const creer = fenetre.getByRole("button", { name: "Créer le projet" });
  await expect(creer).toBeDisabled();
  await fenetre.locator(".field", { hasText: "Nom du projet" }).getByRole("textbox").fill("Projet C");
  await creer.click();
  // Le projet s'ouvre, en projet local, et apparaît dans la barre latérale
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("Projet C");
  await expect(page.locator(".page-head").getByText("Projet local")).toBeVisible();
  await expect(page.locator("nav.sidebar").getByRole("link", { name: "Projet C" })).toBeVisible();
});

test("UI-70 : membres d'un espace : ajout par l'annuaire, choix du rôle, retrait", async ({ page }) => {
  await entree(page, espace.nom).getByTitle("Options de l'espace").click();
  await page.locator(".popover").getByRole("button", { name: "👥 Membres" }).click();
  const fenetre = page.getByRole("dialog", { name: `Membres — ${espace.nom}` });
  await expect(fenetre.locator(".member-row")).toHaveCount(1);  // le créateur, propriétaire
  await fenetre.getByPlaceholder("Rechercher une personne (nom ou e-mail)…").fill("noé");
  await fenetre.locator(".search-results .opt", { hasText: NOUVEAU.name }).click();
  const noe = fenetre.locator(".member-row", { hasText: NOUVEAU.name });
  await expect(noe).toBeVisible();
  await expect(noe.locator("select option")).toHaveText(["Propriétaire", "Membre", "Lecteur"]);
  await noe.locator("select").selectOption({ label: "Lecteur" });
  await expect(noe.locator("select")).toHaveValue("viewer");
  // Le rôle est enregistré : il reste après fermeture et réouverture
  await fenetre.getByRole("button", { name: "Fermer" }).last().click();
  await entree(page, espace.nom).getByTitle("Options de l'espace").click();
  await page.locator(".popover").getByRole("button", { name: "👥 Membres" }).click();
  await expect(noe.locator("select")).toHaveValue("viewer");
  await noe.getByTitle("Retirer").click();
  await expect(noe).toHaveCount(0);
});

test("UI-71 : page « Journal » de l'espace, pour les propriétaires", async ({ page }) => {
  await entree(page, espace.nom).getByTitle("Options de l'espace").click();
  await page.locator(".popover").getByRole("link", { name: "🕘 Journal" }).click();
  await expect(page.getByRole("heading", { level: 1, name: "Journal de l'espace" })).toBeVisible();
  await expect(page.locator("table.list thead th")).toHaveText(["Date", "Qui", "Action", "Objet", "Détail"]);
  // La création des deux projets y figure
  await expect(page.locator("table.list tbody tr", { hasText: "Projet A" }).first()).toBeVisible();
  await expect(page.locator("table.list tbody tr", { hasText: "Projet B" }).first()).toBeVisible();
});

test("UI-41 : glisser une carte d'une colonne du Kanban à l'autre change son statut", async ({ page }) => {
  const projet = espace.projets[0]!;
  const tableau = (await (await page.request.get(`/api/boards/${projet}`)).json()) as
    { groups: { id: number }[]; columns: { id: number; type: string }[] };
  const statut = tableau.columns.find((c) => c.type === "status")!.id;
  // Une carte « À faire » (première colonne du Kanban, visible à l'écran)
  await page.request.post(`/api/boards/${projet}/items`, {
    data: { group_id: tableau.groups[0]!.id, name: "Carte à déplacer", values: { [statut]: "todo" } },
  });
  await page.goto(`/boards/${projet}`);
  await page.locator(".tabs").getByRole("button", { name: "Kanban" }).click();
  const colonne = (statut: string) =>
    page.locator(".kanban-col", { has: page.locator(".kanban-col-head", { hasText: statut }) });
  const carte = page.locator(".kanban-card", { hasText: "Carte à déplacer" });
  await expect(colonne("À faire").locator(".kanban-card")).toHaveText([/^Carte à déplacer/]);
  // Glisser à la souris jusqu'à la colonne « En cours »
  const depart = (await carte.boundingBox())!;
  const arrivee = (await colonne("En cours").boundingBox())!;
  const x = depart.x + depart.width / 2, y = depart.y + depart.height / 2;
  await page.mouse.move(x, y);
  await page.mouse.down();
  await page.mouse.move(x + 10, y, { steps: 3 });  // le glisser démarre après un petit déplacement
  await page.mouse.move(arrivee.x + arrivee.width / 2, arrivee.y + arrivee.height / 2, { steps: 15 });
  await page.mouse.up();
  await expect(colonne("En cours").locator(".kanban-card")).toHaveText([/^Carte à déplacer/]);
  await expect(colonne("À faire").locator(".kanban-card")).toHaveCount(0);
  // Le statut est enregistré : visible après rechargement, et dans la vue Tableau
  await page.reload();
  await page.locator(".tabs").getByRole("button", { name: "Tableau" }).click();
  await expect(page.locator("table.grid tbody tr", { hasText: "Carte à déplacer" }).locator(".cell.status")).toHaveText("En cours");
});
