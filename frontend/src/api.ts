// Accès à l'API et types partagés (miroir de backend/app/api/schemas.py)

export type Role = "owner" | "member" | "viewer";
export type PfRole = "manager" | "contributor" | "viewer";
export type Health = "green" | "amber" | "red";
export type Phase = "idea" | "framing" | "execution" | "closing" | "done" | "on_hold";
export type Priority = "low" | "medium" | "high" | "critical";
export type ColumnType = "text" | "status" | "person" | "date" | "number" | "timeline" | "dependency";
export type Axis = "global" | "cost" | "time" | "resources";

export interface User { id: number; email: string; name: string; is_active: boolean; is_superadmin: boolean }
export interface UserBrief { id: number; name: string; email: string }
export interface Workspace { id: number; name: string; role: Role; boards: { id: number; name: string }[] }
export interface StatusLabel { id: string; label: string; color: string; done?: boolean }
export interface Column {
  id: number; title: string; type: ColumnType; position: number; width: number;
  settings: { labels?: StatusLabel[]; role?: "load_planned" | "load_spent"; unit?: string };
}
export interface Timeline { start: string; end: string }
export interface Group { id: number; title: string; color: string; position: number }
export interface Item {
  id: number; group_id: number; parent_id: number | null; is_milestone: boolean;
  name: string; values: Record<string, unknown>; position: number;
}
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
  load_planned: number; load_spent: number; load_ratio: number | null;
  planning_end: string | null; planning_version: string;
}
export interface PortfolioSummary { id: number; name: string; description: string; service: string; role: PfRole }
export interface PortfolioProject extends ProjectFields, PortfolioInfo {
  id: number; name: string; workspace_id: number; workspace_name: string; manager: UserBrief | null;
  can_open: boolean; items_total: number; items_done: number; items_overdue: number; progress: number; late: boolean;
  load_planned: number; load_spent: number; load_ratio: number | null;
}
export interface Portfolio extends PortfolioSummary { projects: PortfolioProject[]; pending: PortfolioProject[] }
export interface AuditEntry { id: number; at: string; user: UserBrief | null; entity: string; entity_id: number | null; action: string; details: Record<string, unknown> }

/** DEP-50 à DEP-54 : contenu de la fenêtre « Impact sur le planning ». */
export interface ImpactShift { item_id: number; name: string; is_milestone: boolean; old: Timeline; new: Timeline; delta_days: number }
export interface Impact {
  item_id: number; item_name: string; old: Timeline | null; new: Timeline | null; shifts: ImpactShift[];
  planning_end_before: string | null; planning_end_after: string | null; project_end_date: string | null;
  planning_version: string;
}

export class ApiError extends Error {
  constructor(public status: number, message: string, public detail?: unknown) { super(message); }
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
    let detail: unknown;
    try {
      const data = await res.json();
      detail = data.detail;
      if (typeof data.detail === "string") message = data.detail;
      else if (data.detail && typeof data.detail.message === "string") message = data.detail.message;
      else if (Array.isArray(data.detail)) message = data.detail.map((d: { msg: string }) => d.msg).join(", ");
    } catch { /* réponse sans JSON */ }
    throw new ApiError(res.status, message, detail);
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
  timeline: "Chronologie (début → fin)", dependency: "Dépend de",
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

/** CHG-01 : charge en jours-homme, « 2,5 j ». */
export function formatDays(n: number | null | undefined): string {
  if (n == null) return "";
  return `${n.toLocaleString("fr-FR", { maximumFractionDigits: 2 })} j`;
}

/** Nombre de jours entre deux dates ISO (b - a). */
export function daysBetween(a: string, b: string): number {
  return Math.round((Date.parse(b) - Date.parse(a)) / 86_400_000);
}

export function addDays(iso: string, days: number): string {
  const d = new Date(Date.parse(iso) + days * 86_400_000);
  return d.toISOString().slice(0, 10);
}

// ─── Duplication et modèles (spec 015) ─────────────────────────────────────

export type TemplateKind = "group" | "project";
export interface Template {
  id: number; kind: TemplateKind; name: string; description: string; author: UserBrief | null;
  portfolio_id: number | null; portfolio_name: string | null;
  status: "pending" | "approved" | "rejected" | null; note: string; created_at: string;
}
export interface TemplateCatalog { mine: Template[]; portfolios: { id: number; name: string; templates: Template[] }[] }
export interface MyTemplates { templates: Template[]; proposals: Template[] }
export const TEMPLATE_KIND_LABEL: Record<TemplateKind, string> = { group: "Groupe", project: "Projet" };
