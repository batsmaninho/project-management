// Préparation des tests d'interface, une fois avant tous les tests :
// création des comptes de test (par l'API, comme le ferait l'administrateur) et
// enregistrement de la session de chacun, pour ne pas se reconnecter à chaque test.
import { mkdirSync } from "node:fs";
import { request, type APIRequestContext, type FullConfig } from "@playwright/test";
import { ADMIN, DEMO, LECTEUR, NOUVEAU, OBSERVATEUR, session } from "./comptes";

async function verifier(rep: { ok(): boolean; status(): number; text(): Promise<string> }, quoi: string) {
  if (!rep.ok()) throw new Error(`${quoi} : erreur ${rep.status()} ${await rep.text()}`);
}

async function connecter(baseURL: string, compte: { email: string; password: string }, fichier: string) {
  const ctx = await request.newContext({ baseURL });
  await verifier(await ctx.post("/api/auth/login", { data: { email: compte.email, password: compte.password } }),
    `Connexion de ${compte.email}`);
  await ctx.storageState({ path: fichier });
  return ctx;
}

/** Crée le compte s'il n'existe pas encore (la base de test garde les comptes entre deux lancements). */
async function creerCompte(admin: APIRequestContext, compte: { email: string; password: string; name: string }) {
  const existants = (await (await admin.get("/api/admin/users")).json()) as { id: number; email: string }[];
  const deja = existants.find((u) => u.email === compte.email);
  if (deja) return deja.id;
  const rep = await admin.post("/api/admin/users", { data: { ...compte, is_superadmin: false } });
  await verifier(rep, `Création du compte ${compte.email}`);
  return ((await rep.json()) as { id: number }).id;
}

export default async function preparation(config: FullConfig) {
  const baseURL = config.projects[0]!.use.baseURL!;
  mkdirSync(session("admin").replace(/\/[^/]+$/, ""), { recursive: true });
  const admin = await connecter(baseURL, ADMIN, session("admin"));

  const espaces = (await (await admin.get("/api/workspaces")).json()) as { id: number; name: string }[];
  const demo = espaces.find((w) => w.name === DEMO.espace);
  if (!demo) throw new Error(`Espace de démonstration « ${DEMO.espace} » introuvable : SEED_DEMO=true ?`);
  const portefeuilles = (await (await admin.get("/api/portfolios")).json()) as { id: number; name: string }[];
  const pf = portefeuilles.find((p) => p.name === DEMO.portefeuille);
  if (!pf) throw new Error(`Portefeuille « ${DEMO.portefeuille} » introuvable`);

  const lecteur = await creerCompte(admin, LECTEUR);
  await verifier(await admin.put(`/api/workspaces/${demo.id}/members`, { data: { user_id: lecteur, role: "viewer" } }),
    "Ajout du lecteur à l'espace de démonstration");
  await creerCompte(admin, NOUVEAU);
  const observateur = await creerCompte(admin, OBSERVATEUR);
  await verifier(await admin.put(`/api/portfolios/${pf.id}/members`, { data: { user_id: observateur, role: "viewer" } }),
    "Ajout de l'observateur au portefeuille de démonstration");

  for (const [compte, nom] of [[LECTEUR, "lecteur"], [NOUVEAU, "nouveau"], [OBSERVATEUR, "observateur"]] as const) {
    await (await connecter(baseURL, compte, session(nom))).dispose();
  }
  await admin.dispose();
}
