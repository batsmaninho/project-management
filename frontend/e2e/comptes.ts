// Comptes utilisés par les tests d'interface.
// L'administrateur est créé au démarrage de l'application (INITIAL_ADMIN_*), avec les
// données de démonstration (SEED_DEMO) ; les autres comptes sont créés par preparation.ts.

const ETAT = process.env.E2E_ETAT ?? "e2e/.etat";

export const ADMIN = {
  email: process.env.INITIAL_ADMIN_EMAIL ?? "admin@exemple.fr",
  password: process.env.INITIAL_ADMIN_PASSWORD ?? "mot-de-passe-des-tests",
  name: process.env.INITIAL_ADMIN_NAME ?? "Administrateur",
};

/** Lecteur de l'espace de démonstration : il voit tout, ne modifie rien (UI-23). */
export const LECTEUR = { email: "lucie.lecteur@exemple.fr", password: "lecteur-des-tests", name: "Lucie Lecteur" };

/** Compte sans espace ni portefeuille (UI-04, page d'accueil). */
export const NOUVEAU = { email: "noe.nouveau@exemple.fr", password: "nouveau-des-tests", name: "Noé Nouveau" };

/** Membre du portefeuille de démonstration, mais pas de son espace (UI-65). */
export const OBSERVATEUR = { email: "oscar.observateur@exemple.fr", password: "observateur-des-tests", name: "Oscar Observateur" };

/** Fichier de session (cookie) de chaque compte, écrit par preparation.ts. */
export const session = (compte: "admin" | "lecteur" | "nouveau" | "observateur") => `${ETAT}/${compte}.json`;

// Données de démonstration (backend/app/bootstrap.py)
export const DEMO = {
  espace: "Direction des opérations",
  portefeuille: "Portefeuille DSI",
  erp: "Déploiement nouvel ERP",
  parcPc: "Renouvellement parc PC",
  portail: "Portail fournisseurs",
  // Spec 016 : second espace et second portefeuille, visibles par l'administrateur (DEMO-02)
  espaceAchats: "Direction des achats",
  portefeuilleAchats: "Portefeuille Achats",
};

import type { Page } from "@playwright/test";

/** Ouvre un projet depuis la barre latérale et attend son tableau. */
export async function ouvrirProjet(page: Page, nom: string) {
  await page.goto("/");
  await page.locator("nav.sidebar").getByRole("link", { name: nom, exact: true }).click();
  await page.getByRole("heading", { level: 1, name: nom }).waitFor();
}

/** Groupe du tableau, repéré par son titre. */
export const groupe = (page: Page, titre: string) =>
  page.locator(".group", { has: page.locator(".group-title", { hasText: titre }) });

/** Ligne d'un élément (tâche ou sous-élément) dans la vue Tableau. */
export const ligne = (page: Page, nom: string) =>
  page.locator("table.grid tbody tr", { has: page.locator(".item-name", { hasText: nom }) });

/** Espace de test créé par l'API (au nom de l'administrateur), avec ses projets ; à supprimer après le test. */
export async function creerEspace(page: Page, projets: string[] = []) {
  const nom = `Espace de test ${Date.now()}`;
  const rep = await page.request.post("/api/workspaces", { data: { name: nom } });
  if (!rep.ok()) throw new Error(`Création de l'espace : ${rep.status()}`);
  const espace = (await rep.json()) as { id: number };
  const ids: number[] = [];
  for (const projet of projets) {
    const b = await page.request.post(`/api/workspaces/${espace.id}/boards`, { data: { name: projet } });
    ids.push(((await b.json()) as { id: number }).id);
  }
  return { id: espace.id, nom, projets: ids };
}

export async function supprimerEspace(page: Page, id: number) {
  await page.request.delete(`/api/workspaces/${id}`);
}
