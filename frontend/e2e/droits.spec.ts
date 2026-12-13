// Spec 010 : ce que voit un lecteur (UI-23) ; page Administration et journal de la plateforme.
import { expect, test } from "@playwright/test";
import { DEMO, LECTEUR, NOUVEAU, groupe, ligne, ouvrirProjet, session } from "./comptes";

test.describe("Lecteur de l'espace de démonstration", () => {
  test.use({ storageState: session("lecteur") });

  test("UI-23 : le lecteur voit le projet mais ne peut rien modifier", async ({ page }) => {
    await ouvrirProjet(page, DEMO.erp);
    await expect(page.getByText("Lecture seule")).toBeVisible();
    // Tout est visible…
    await expect(ligne(page, "Recueil des besoins métiers")).toBeVisible();
    await expect(page.locator("table.grid")).toHaveCount(3);
    // … mais boutons d'ajout, de suppression et menus sont masqués
    await expect(page.getByRole("button", { name: /Nouvel élément/ })).toHaveCount(0);
    await expect(page.getByRole("button", { name: "Supprimer le projet" })).toHaveCount(0);
    await expect(page.getByTitle("Options du projet")).toHaveCount(0);
    await expect(page.getByPlaceholder("＋ Ajouter un élément")).toHaveCount(0);
    await expect(page.getByRole("button", { name: "＋ Ajouter un groupe" })).toHaveCount(0);
    await expect(page.getByTitle("Ajouter une colonne")).toHaveCount(0);
    await expect(page.getByTitle("Options du groupe")).toHaveCount(0);
    await expect(page.getByTitle("Options de la colonne")).toHaveCount(0);
    await expect(page.locator(".item-menu")).toHaveCount(0);
    // ORD-01 : rien n'est déplaçable (ni poignée de groupe, ni en-tête de colonne déplaçable)
    await expect(page.locator(".drag-handle")).toHaveCount(0);
    await expect(groupe(page, "Cadrage").locator("th.movable")).toHaveCount(0);
    // Champs non éditables : nom du projet, titre de groupe, nom d'élément, cellule de statut
    await expect(page.locator(".editable")).toHaveCount(0);
    await ligne(page, "Recueil des besoins métiers").locator(".cell.status").click();
    await expect(page.locator(".popover")).toHaveCount(0);
    await ligne(page, "Paramétrage module achats").locator(".cell.deps").click();
    await expect(page.locator(".dep-popover")).toHaveCount(0);
  });

  test("UI-23 : Kanban et fiche projet en lecture seule", async ({ page }) => {
    await ouvrirProjet(page, DEMO.erp);
    await page.locator(".tabs").getByRole("button", { name: "Kanban" }).click();
    await expect(page.locator(".kanban-card").first()).toHaveCSS("cursor", "default");
    await page.locator(".tabs").getByRole("button", { name: "Fiche projet" }).click();
    await expect(page.getByRole("button", { name: "Enregistrer" })).toHaveCount(0);
  });

  test("UI-23 : l'espace se consulte sans pouvoir le gérer", async ({ page }) => {
    await page.goto("/");
    await page.locator("nav.sidebar .ws-name", { hasText: DEMO.espace }).getByTitle("Options de l'espace").click();
    const menu = page.locator(".popover");
    await expect(menu.getByRole("button", { name: "👥 Membres" })).toBeVisible();
    await expect(menu.getByText("Journal")).toHaveCount(0);
    await expect(menu.getByText("Renommer")).toHaveCount(0);
    await expect(menu.getByText("Supprimer l'espace")).toHaveCount(0);
    await menu.getByRole("button", { name: "👥 Membres" }).click();
    const fenetre = page.getByRole("dialog", { name: `Membres — ${DEMO.espace}` });
    await expect(fenetre.locator(".member-row", { hasText: LECTEUR.name })).toContainText("Lecteur");
    await expect(fenetre.getByPlaceholder("Rechercher une personne (nom ou e-mail)…")).toHaveCount(0);
    await expect(fenetre.locator("select")).toHaveCount(0);
  });
});

test("UI-72 : page Administration : comptes et portefeuilles", async ({ page }) => {
  await page.goto("/");
  await page.locator("nav.sidebar").getByRole("link", { name: /Administration/ }).click();
  await expect(page.getByRole("heading", { level: 1, name: "Administration" })).toBeVisible();
  // Comptes : création, désactivation, réinitialisation du mot de passe, droits d'administration
  await expect(page.getByRole("heading", { level: 2, name: "Comptes" })).toBeVisible();
  const comptes = page.locator("table.list").nth(0);
  await expect(comptes.locator("thead th")).toHaveText(["Nom", "E-mail", "Administrateur", "État", ""]);
  const noe = comptes.locator("tbody tr", { hasText: NOUVEAU.email });
  await expect(noe.getByRole("button", { name: "Mot de passe" })).toBeVisible();
  await expect(noe.getByRole("button", { name: /Désactiver/ })).toBeVisible();
  await expect(noe.locator('input[type="checkbox"]')).not.toBeChecked();
  await page.getByRole("button", { name: "＋ Nouveau compte" }).click();
  let fenetre = page.getByRole("dialog");
  await expect(fenetre.getByText("Mot de passe provisoire (10 caractères minimum)")).toBeVisible();
  await expect(fenetre.getByRole("button", { name: "Créer" })).toBeDisabled();
  // Création refusée (e-mail déjà utilisé) : le message s'affiche, la fenêtre reste ouverte avec la saisie
  const champs = fenetre.locator("input");
  await champs.nth(0).fill("Homonyme");
  await champs.nth(1).fill(NOUVEAU.email);
  await champs.nth(2).fill("provisoire-123");
  await fenetre.getByRole("button", { name: "Créer" }).click();
  await expect(page.locator(".toast")).toHaveText("Cet e-mail existe déjà");
  await expect(fenetre).toBeVisible();
  await expect(champs.nth(0)).toHaveValue("Homonyme");
  await fenetre.getByRole("button", { name: "Annuler" }).click();
  // Portefeuilles : création avec un premier gestionnaire, suppression
  await expect(page.getByRole("heading", { level: 2, name: "Portefeuilles" })).toBeVisible();
  const portefeuilles = page.locator("table.list").nth(1);
  await expect(portefeuilles.locator("tbody tr", { hasText: DEMO.portefeuille }).getByRole("button", { name: "Supprimer" })).toBeVisible();
  await page.getByRole("button", { name: "＋ Nouveau portefeuille" }).click();
  fenetre = page.getByRole("dialog");
  await expect(fenetre.getByText("Premier gestionnaire")).toBeVisible();
  await expect(fenetre.getByRole("button", { name: "Créer" })).toBeDisabled();
  await fenetre.getByRole("button", { name: "Annuler" }).click();
});

test("UI-75 : journal de la plateforme : colonnes, filtre, échecs de connexion en rouge", async ({ page }) => {
  // Un échec de connexion, pour être sûr d'en avoir un dans le journal
  await page.request.post("/api/auth/login", { data: { email: "inconnu@exemple.fr", password: "pas-le-bon" } });
  await page.goto("/admin");
  await page.getByRole("button", { name: "🕘 Journal de la plateforme" }).click();
  await expect(page.getByRole("heading", { level: 1, name: "Journal de la plateforme" })).toBeVisible();
  await expect(page.locator("table.list thead th")).toHaveText(["Date", "Qui", "Action", "Objet", "Détail"]);
  // Filtre par catégorie
  await page.locator("select").selectOption({ label: "Connexions" });
  const echec = page.locator("tr.audit-alert", { hasText: "Échec de connexion" }).first();
  await expect(echec).toBeVisible();
  await expect(echec.locator("td").nth(2)).toHaveCSS("color", "rgb(136, 46, 8)");
  await page.locator("select").selectOption({ label: "Portefeuilles" });
  await expect(page.locator("tr.audit-alert")).toHaveCount(0);
});
