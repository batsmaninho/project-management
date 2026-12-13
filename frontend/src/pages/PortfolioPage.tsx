import { useMemo, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  api, AXES, AXIS_LABEL, formatDate, formatEuros, formatEurosShort, HEALTH_COLOR, HEALTH_LABEL, PF_ROLE_LABEL, PHASE_LABEL,
  type Axis, type Health, type Phase, type Portfolio, type PortfolioProject,
  formatDays,
} from "../api";
import { MembersDialog } from "../components/dialogs";
import { PortfolioTemplatesSection } from "../components/templates";
import { Criticality, LoadRatio, Modal, Progress, WeatherDots, useErrorToast } from "../components/ui";

type SortKey = "name" | "workspace" | "manager" | "phase" | "criticality" | "health" | "end" | "progress" | "budget" | "load";
const HEALTH_RANK: Record<Health, number> = { red: 0, amber: 1, green: 2 };

export default function PortfolioPage() {
  const id = Number(useParams().id);
  const qc = useQueryClient();
  const onError = useErrorToast();
  const pf = useQuery({ queryKey: ["portfolio", id], queryFn: () => api<Portfolio>(`/portfolios/${id}`) });
  const [phase, setPhase] = useState<Phase | "">("");
  const [health, setHealth] = useState<Health | "">("");
  const [sort, setSort] = useState<{ key: SortKey; asc: boolean }>({ key: "criticality", asc: false });
  const [dialog, setDialog] = useState<React.ReactNode>(null);

  const p = pf.data;
  const isManager = p?.role === "manager";

  const projects = useMemo(() => {
    if (!p) return [];
    const list = p.projects.filter((x) =>
      (!phase || x.phase === phase) && (!health || AXES.some((a) => x.weather[a].shown === health)));
    const val = (x: PortfolioProject): string | number => {
      switch (sort.key) {
        case "name": return x.name.toLowerCase();
        case "workspace": return x.workspace_name.toLowerCase();
        case "manager": return x.manager?.name.toLowerCase() ?? "";
        case "phase": return Object.keys(PHASE_LABEL).indexOf(x.phase);
        case "criticality": return x.criticality ?? 0;
        case "health": return Math.min(...AXES.map((a) => HEALTH_RANK[x.weather[a].shown]));
        case "end": return x.end_date ?? "9999";
        case "progress": return x.progress;
        case "budget": return x.budget ?? 0;
        case "load": return x.load_ratio ?? -1;
      }
    };
    return [...list].sort((a, b) => {
      const va = val(a), vb = val(b);
      return (va < vb ? -1 : va > vb ? 1 : 0) * (sort.asc ? 1 : -1);
    });
  }, [p, phase, health, sort]);

  if (pf.isError) return <div className="empty">Portefeuille introuvable.</div>;
  if (!p) return null;

  const kpi = {
    count: p.projects.length,
    late: p.projects.filter((x) => x.late).length,
    red: p.projects.filter((x) => AXES.some((a) => x.weather[a].shown === "red")).length,
    budget: p.projects.reduce((s, x) => s + (x.budget ?? 0), 0),
    spent: p.projects.reduce((s, x) => s + (x.spent ?? 0), 0),
    // CHG-21 : totaux de charge sur les projets approuvés
    loadPlanned: p.projects.reduce((s, x) => s + x.load_planned, 0),
    loadSpent: p.projects.reduce((s, x) => s + x.load_spent, 0),
  };

  async function decide(project: PortfolioProject, approve: boolean) {
    let note = "";
    if (!approve) {
      const answer = prompt(`Refuser « ${project.name} ». Motif (facultatif) :`, "");
      if (answer === null) return;
      note = answer;
    }
    try {
      await api(`/portfolios/${id}/projects/${project.id}/decision`, { method: "POST", body: { approve, note } });
      await qc.invalidateQueries({ queryKey: ["portfolio", id] });
    } catch (e) { onError(e); }
  }

  const th = (key: SortKey, label: string) => (
    <th onClick={() => setSort({ key, asc: sort.key === key ? !sort.asc : true })}>
      {label}{sort.key === key ? (sort.asc ? " ▲" : " ▼") : ""}
    </th>
  );
  const openAssessment = (x: PortfolioProject) =>
    setDialog(<AssessmentDialog project={x} onClose={() => setDialog(null)} portfolioId={id} />);

  return (
    <div>
      <div className="page-head">
        <div>
          <h1>📊 {p.name}</h1>
          <div className="muted" style={{ marginTop: 4 }}>
            {[p.service, p.description].filter(Boolean).join(" — ")} · Vous êtes {PF_ROLE_LABEL[p.role].toLowerCase()}
          </div>
        </div>
        <button onClick={() => setDialog(
          <MembersDialog title={`Membres — ${p.name}`} path={`/portfolios/${id}/members`} roles={PF_ROLE_LABEL}
            canManage={isManager} onClose={() => setDialog(null)} invalidate={[["portfolios"]]} />,
        )}>👥 Membres</button>
      </div>

      <div className="kpis">
        <div className="kpi"><div className="label">Projets</div><div className="value">{kpi.count}</div></div>
        <div className={`kpi${kpi.late ? " alert" : ""}`}><div className="label">En retard</div><div className="value">{kpi.late}</div></div>
        <div className={`kpi${kpi.red ? " alert" : ""}`}><div className="label">En rouge (au moins un axe)</div><div className="value">{kpi.red}</div></div>
        <div className="kpi"><div className="label">Budget prévu</div><div className="value" style={{ fontSize: 20 }}>{formatEuros(kpi.budget)}</div></div>
        <div className="kpi">
          <div className="label">Consommé</div>
          <div className="value" style={{ fontSize: 20 }}>{formatEuros(kpi.spent)}</div>
          {kpi.budget > 0 && <div className="small muted">{Math.round((kpi.spent / kpi.budget) * 100)} % du prévu</div>}
        </div>
        <div className="kpi">
          <div className="label">Charge consommée / prévue</div>
          <div className="value" style={{ fontSize: 20 }}>{formatDays(kpi.loadSpent) || "0 j"} / {formatDays(kpi.loadPlanned) || "0 j"}</div>
          {kpi.loadPlanned > 0 && <div className="small"><LoadRatio value={kpi.loadSpent / kpi.loadPlanned} /> <span className="muted">consommé</span></div>}
        </div>
      </div>

      {isManager && p.pending.length > 0 && (
        <div className="card" style={{ marginBottom: 18, borderColor: "var(--amber)" }}>
          <h3>Demandes de rattachement en attente ({p.pending.length})</h3>
          {p.pending.map((x) => (
            <div key={x.id} className="member-row">
              <div className="grow">
                <strong>{x.name}</strong>
                <div className="small muted">{x.workspace_name} · chef de projet : {x.manager?.name ?? "—"} · {PHASE_LABEL[x.phase]}</div>
              </div>
              <button className="primary" onClick={() => decide(x, true)}>Approuver</button>
              <button onClick={() => decide(x, false)}>Refuser</button>
            </div>
          ))}
        </div>
      )}

      <div className="toolbar">
        <select value={phase} onChange={(e) => setPhase(e.target.value as Phase | "")} style={{ width: 180 }}>
          <option value="">Toutes les phases</option>
          {(Object.keys(PHASE_LABEL) as Phase[]).map((ph) => <option key={ph} value={ph}>{PHASE_LABEL[ph]}</option>)}
        </select>
        <select value={health} onChange={(e) => setHealth(e.target.value as Health | "")} style={{ width: 180 }}>
          <option value="">Toutes les météos</option>
          <option value="red">Au moins un axe rouge</option>
          <option value="amber">Au moins un axe orange</option>
          <option value="green">Au moins un axe vert</option>
        </select>
        <span className="small muted">Météo : {AXES.map((a) => AXIS_LABEL[a]).join(" · ")} — ● repère noir = surchargée par le portefeuille</span>
      </div>

      <div className="table-wrap">
        <table className="list">
          <thead>
            <tr>
              {th("name", "Projet")}{th("workspace", "Espace")}{th("manager", "Chef de projet")}{th("phase", "Phase")}
              {th("criticality", "Criticité")}{th("health", "Météo")}{th("end", "Dates")}{th("progress", "Avancement")}{th("budget", "Budget")}{th("load", "Charge (j)")}
            </tr>
          </thead>
          <tbody>
            {projects.map((x) => (
              <tr key={x.id}>
                <td className={x.can_open ? "link" : ""}>
                  {x.can_open ? <Link to={`/boards/${x.id}`}>{x.name}</Link> : <span title="Vous n'êtes pas membre de l'espace de ce projet">{x.name}</span>}
                  {x.late && <span className="badge rejected" style={{ marginLeft: 6 }}>En retard</span>}
                </td>
                <td>{x.workspace_name}</td>
                <td>{x.manager?.name ?? "—"}</td>
                <td>{PHASE_LABEL[x.phase]}</td>
                <td className={isManager ? "clickable" : ""} onClick={() => isManager && openAssessment(x)}><Criticality value={x.criticality} /></td>
                <td><WeatherDots weather={x.weather} onClick={isManager ? () => openAssessment(x) : undefined} /></td>
                <td className="small">{formatDate(x.start_date) || "?"} → {formatDate(x.end_date) || "?"}</td>
                <td style={{ minWidth: 140 }}><Progress value={x.progress} /></td>
                <td className="small" title={`Consommé ${formatEuros(x.spent)} sur ${formatEuros(x.budget)}`}>{formatEurosShort(x.spent)} / {formatEurosShort(x.budget)}</td>
                <td className="small" title="Charge consommée / prévue (jours-homme)">
                  {x.load_planned || x.load_spent ? <>{formatDays(x.load_spent)} / {formatDays(x.load_planned)} · <LoadRatio value={x.load_ratio} /></> : <span className="muted">—</span>}
                </td>
              </tr>
            ))}
            {projects.length === 0 && <tr><td colSpan={10} className="muted" style={{ textAlign: "center", padding: 24 }}>Aucun projet</td></tr>}
          </tbody>
        </table>
      </div>

      <div className="spacer" />
      <h2 style={{ marginBottom: 10 }}>Frise chronologique</h2>
      <Gantt projects={projects} />
      <PortfolioTemplatesSection portfolioId={id} isManager={isManager} />
      {dialog}
    </div>
  );
}

/** UI-62 : Gantt simplifié des projets datés. */
function Gantt({ projects }: { projects: PortfolioProject[] }) {
  const dated = projects.filter((x) => x.start_date && x.end_date);
  if (!dated.length) return <div className="card muted">Aucun projet avec des dates de début et de fin.</div>;
  const t = (d: string) => new Date(d).getTime();
  const min = Math.min(...dated.map((x) => t(x.start_date!)));
  const max = Math.max(...dated.map((x) => t(x.end_date!)));
  const span = Math.max(max - min, 1);
  const pct = (d: number) => `${((d - min) / span) * 100}%`;
  const months: { label: string; at: number }[] = [];
  const cursor = new Date(min); cursor.setDate(1);
  while (cursor.getTime() <= max) {
    if (cursor.getTime() >= min) months.push({ label: cursor.toLocaleDateString("fr-FR", { month: "short", year: "2-digit" }), at: cursor.getTime() });
    cursor.setMonth(cursor.getMonth() + 1);
  }
  const step = Math.ceil(months.length / 12);
  const now = Date.now();
  return (
    <div className="gantt">
      <div className="gantt-months">
        {months.filter((_, i) => i % step === 0).map((m) => <span key={m.at} style={{ left: pct(m.at) }}>{m.label}</span>)}
      </div>
      {dated.map((x) => (
        <div key={x.id} className="gantt-row">
          <div className="gantt-label" title={x.name}>{x.name}</div>
          <div className="gantt-track">
            {now >= min && now <= max && <div className="gantt-today" style={{ left: pct(now) }} title="Aujourd'hui" />}
            <div className="gantt-bar" title={`${x.name} : ${formatDate(x.start_date)} → ${formatDate(x.end_date)}`}
              style={{ left: pct(t(x.start_date!)), width: `calc(${pct(t(x.end_date!))} - ${pct(t(x.start_date!))})`, minWidth: 6, background: HEALTH_COLOR[x.weather.global.shown] }} />
          </div>
        </div>
      ))}
    </div>
  );
}

/** UI-64 : surcharge de la météo par axe, commentaire et criticité (PORT-05, PORT-50). */
function AssessmentDialog({ project, portfolioId, onClose }: { project: PortfolioProject; portfolioId: number; onClose: () => void }) {
  const qc = useQueryClient();
  const onError = useErrorToast();
  const [overrides, setOverrides] = useState<Record<Axis, Health | null>>(
    Object.fromEntries(AXES.map((a) => [a, project.weather[a].override])) as Record<Axis, Health | null>,
  );
  const [comment, setComment] = useState(project.override_comment);
  const [crit, setCrit] = useState<number | null>(project.criticality);
  const field: Record<Axis, string> = { global: "override_health", cost: "override_cost", time: "override_time", resources: "override_resources" };

  async function save() {
    try {
      await api(`/boards/${project.id}/assessment`, {
        method: "PATCH",
        body: { ...Object.fromEntries(AXES.map((a) => [field[a], overrides[a]])), override_comment: comment, criticality: crit },
      });
      await qc.invalidateQueries({ queryKey: ["portfolio", portfolioId] });
      await qc.invalidateQueries({ queryKey: ["board", project.id] });
      onClose();
    } catch (e) { onError(e); }
  }

  return (
    <Modal title={`Évaluation — ${project.name}`} onClose={onClose}
      footer={<><button onClick={onClose}>Annuler</button><button className="primary" onClick={save}>Enregistrer</button></>}>
      <div className="field">
        <label>Criticité</label>
        <div className="seg">
          {[1, 2, 3, 4, 5].map((n) => (
            <button key={n} onClick={() => setCrit(n)} style={crit === n ? { background: "var(--jalon)", color: "var(--blanc)" } : undefined}>{n}</button>
          ))}
          <button onClick={() => setCrit(null)}>—</button>
        </div>
      </div>
      <label>Météo : avis du chef de projet et surcharge du portefeuille</label>
      <table className="weather-table">
        <tbody>
          {AXES.map((a) => (
            <tr key={a}>
              <td style={{ width: 100 }}>{AXIS_LABEL[a]}</td>
              <td className="small muted" style={{ width: 120 }}>Chef de projet : {HEALTH_LABEL[project.weather[a].project]}</td>
              <td>
                <div className="seg">
                  {(["green", "amber", "red"] as Health[]).map((h) => (
                    <button key={h} onClick={() => setOverrides({ ...overrides, [a]: h })}
                      style={overrides[a] === h ? { background: HEALTH_COLOR[h], color: "var(--blanc)" } : undefined}>{HEALTH_LABEL[h]}</button>
                  ))}
                  <button onClick={() => setOverrides({ ...overrides, [a]: null })}
                    style={overrides[a] === null ? { background: "var(--neutre-100)", fontWeight: 600 } : undefined} title="Pas de surcharge">Aucune</button>
                </div>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      <div className="field" style={{ marginTop: 12 }}>
        <label>Commentaire du portefeuille (visible par le projet)</label>
        <textarea rows={3} value={comment} onChange={(e) => setComment(e.target.value)} />
      </div>
    </Modal>
  );
}
