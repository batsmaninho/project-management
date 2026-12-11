// Accès à l'API et types partagés (miroir de backend/app/api/schemas.py)

export type Role = "owner" | "member" | "viewer";
export type PfRole = "manager" | "contributor" | "viewer";
export type Health = "green" | "amber" | "red";
export type Phase = "idea" | "framing" | "execution" | "closing" | "done" | "on_hold";
export type Priority = "low" | "medium" | "high" | "critical";
export type ColumnType = "text" | "status" | "person" | "date" | "number";
export type Axis = "global" | "cost" | "time" | "resources";

export interface User { id: number; email: string; name: string; is_active: boolean; is_superadmin: boolean }
export interface UserBrief { id: number; name: string; email: string }
export interface Workspace { id: number; name: string; role: Role; boards: { id: number; name: string }[] }
export interface StatusLabel { id: string; label: string; color: string; done?: boolean }
export interface Column { id: number; title: string; type: ColumnType; settings: { labels?: StatusLabel[] }; position: number; width: number }
export interface Group { id: number; title: string; color: string; position: number }
export interface Item { id: number; group_id: number; name: string; values: Record<string, unknown>; position: number }
export interface Weather { project: Health; override: Health | null; shown: Health }

export interface ProjectFields {
  manager_id: number | null; phase: Phase; health: Health; health_cost: Health; health_time: Health;
  health_resources: Health; priority: Priority; start_date: string | null; end_date: string | null;
  budget: number | null; spent: number | null; sponsor: string; health_comment: string;
}
export interface PortfolioInfo {
  portfolio_id: number | null; portfolio_name: string | null;
  portfolio_status: "pending" | "approved" | "rejected" | null; portfolio_note: string;
  criticality: number | null; override_comment: string; weather: Record<Axis, Weather>;
}
export interface Board extends ProjectFields, PortfolioInfo {
  id: number; workspace_id: number; name: string; description: string; role: Role;
  columns: Column[]; groups: Group[]; items: Item[]; members: UserBrief[];
}
export interface PortfolioSummary { id: number; name: string; description: string; service: string; role: PfRole }
export interface PortfolioProject extends ProjectFields, PortfolioInfo {
  id: number; name: string; workspace_id: number; workspace_name: string; manager: UserBrief | null;
  can_open: boolean; items_total: number; items_done: number; items_overdue: number; progress: number; late: boolean;
}
export interface Portfolio extends PortfolioSummary { projects: PortfolioProject[]; pending: PortfolioProject[] }
export interface AuditEntry { id: number; at: string; user: UserBrief | null; entity: string; entity_id: number | null; action: string; details: Record<string, unknown> }

export class ApiError extends Error {
  constructor(public status: number, message: string) { super(message); }
}

export async function api<T = unknown>(path: string, options: { method?: string; body?: unknown } = {}): Promise<T> {
  const res = await fetch(`/api${path}`, {
    method: options.method ?? "GET",
    credentials: "same-origin",
    headers: options.body !== undefined ? { "Content-Type": "application/json" } : undefined,
    body: options.body !== undefined ? JSON.stringify(options.body) : undefined,
  });
  if (!res.ok) {
    let message = `Erreur ${res.status}`;
    try {
      const data = await res.json();
      if (typeof data.detail === "string") message = data.detail;
      else if (Array.isArray(data.detail)) message = data.detail.map((d: { msg: string }) => d.msg).join(", ");
    } catch { /* réponse sans JSON */ }
    throw new ApiError(res.status, message);
  }
  if (res.status === 204) return undefined as T;
  return res.json() as Promise<T>;
}

// ─── Libellés ───────────────────────────────────────────────────────────────

export const HEALTH_LABEL: Record<Health, string> = { green: "Vert", amber: "Orange", red: "Rouge" };
export const HEALTH_COLOR: Record<Health, string> = { green: "#00c875", amber: "#fdab3d", red: "#e2445c" };
export const AXIS_LABEL: Record<Axis, string> = { global: "Globale", cost: "Coût", time: "Délai", resources: "Ressources" };
export const AXES: Axis[] = ["global", "cost", "time", "resources"];
export const AXIS_FIELD: Record<Axis, keyof ProjectFields> = {
  global: "health", cost: "health_cost", time: "health_time", resources: "health_resources",
};
export const PHASE_LABEL: Record<Phase, string> = {
  idea: "Idée", framing: "Cadrage", execution: "Réalisation", closing: "Clôture", done: "Terminé", on_hold: "En pause",
};
export const PRIORITY_LABEL: Record<Priority, string> = { low: "Basse", medium: "Moyenne", high: "Haute", critical: "Critique" };
export const ROLE_LABEL: Record<Role, string> = { owner: "Propriétaire", member: "Membre", viewer: "Lecteur" };
export const PF_ROLE_LABEL: Record<PfRole, string> = { manager: "Gestionnaire", contributor: "Contributeur", viewer: "Lecteur" };
export const COLUMN_TYPE_LABEL: Record<ColumnType, string> = {
  text: "Texte", status: "Statut", person: "Personne", date: "Date", number: "Nombre",
};
export const LINK_LABEL = { pending: "En attente d'approbation", approved: "Approuvé", rejected: "Refusé" } as const;

export function formatDate(iso: string | null | undefined): string {
  if (!iso) return "";
  const [y, m, d] = iso.slice(0, 10).split("-");
  return `${d}/${m}/${y}`;
}

export function formatEuros(n: number | null | undefined): string {
  if (n == null) return "—";
  return n.toLocaleString("fr-FR", { style: "currency", currency: "EUR", maximumFractionDigits: 0 });
}

/** Montant court pour les tableaux : 180 k€, 1,2 M€. */
export function formatEurosShort(n: number | null | undefined): string {
  if (n == null) return "—";
  if (n >= 1_000_000) return `${(n / 1_000_000).toLocaleString("fr-FR", { maximumFractionDigits: 1 })} M€`;
  if (n >= 1_000) return `${Math.round(n / 1_000).toLocaleString("fr-FR")} k€`;
  return `${n.toLocaleString("fr-FR")} €`;
}

export function initials(name: string): string {
  return name.split(/\s+/).filter(Boolean).slice(0, 2).map((p) => p[0]!.toUpperCase()).join("");
}

export function todayIso(): string {
  return new Date().toISOString().slice(0, 10);
}
