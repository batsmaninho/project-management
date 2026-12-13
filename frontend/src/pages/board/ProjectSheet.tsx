import { useEffect, useRef, useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import {
  api, AXES, AXIS_FIELD, AXIS_LABEL, HEALTH_COLOR, HEALTH_LABEL, LINK_LABEL, PHASE_LABEL, PRIORITY_LABEL,
  type Board, type Health, type Phase, type Priority, type ProjectFields, formatDays, formatDate } from "../../api";
import { useMe, usePortfolios } from "../../hooks";
import { Criticality, HealthDot, LoadRatio, Progress, useErrorToast, useToast } from "../../components/ui";
import type { BoardActions } from "./actions";

type Draft = ProjectFields & { description: string };

function toDraft(b: Board): Draft {
  return {
    description: b.description, manager_id: b.manager_id, phase: b.phase, health: b.health,
    health_cost: b.health_cost, health_time: b.health_time, health_resources: b.health_resources,
    priority: b.priority, start_date: b.start_date, end_date: b.end_date, budget: b.budget,
    spent: b.spent, sponsor: b.sponsor, health_comment: b.health_comment,
  };
}

/** UI-50 à UI-53 : fiche projet, météo, portefeuille, indicateurs. */
export default function ProjectSheet({ board, actions, readOnly, stats }: {
  board: Board; actions: BoardActions; readOnly: boolean;
  stats: { progress: number; overdue: number; late: boolean };
}) {
  const toast = useToast();
  const [draft, setDraft] = useState<Draft>(toDraft(board));
  const saved = useRef<{ id: number; draft: string }>({ id: board.id, draft: JSON.stringify(toDraft(board)) });
  // Recharge le brouillon seulement si l'utilisateur n'a rien modifié (ou si l'on change de projet)
  useEffect(() => {
    const fresh = toDraft(board);
    setDraft((current) =>
      board.id !== saved.current.id || JSON.stringify(current) === saved.current.draft ? fresh : current,
    );
    saved.current = { id: board.id, draft: JSON.stringify(fresh) };
  }, [board]);
  const set = <K extends keyof Draft>(k: K, v: Draft[K]) => setDraft({ ...draft, [k]: v });
  const dirty = JSON.stringify(draft) !== JSON.stringify(toDraft(board));
  const num = (v: string) => (v === "" ? null : Number(v));

  async function save() {
    await actions.updateBoard(draft as unknown as Record<string, unknown>);
    toast("Fiche projet enregistrée");
  }

  return (
    <div className="sheet">
      <div className="card">
        <h3>Fiche projet</h3>
        <div className="spacer" />
        <fieldset disabled={readOnly} style={{ border: "none", padding: 0, margin: 0 }}>
          <div className="field">
            <label>Description</label>
            <textarea rows={3} value={draft.description} onChange={(e) => set("description", e.target.value)} />
          </div>
          <div className="form-grid">
            <div className="field">
              <label>Chef de projet</label>
              <select value={draft.manager_id ?? ""} onChange={(e) => set("manager_id", e.target.value ? Number(e.target.value) : null)}>
                <option value="">—</option>
                {board.members.map((m) => <option key={m.id} value={m.id}>{m.name}</option>)}
              </select>
            </div>
            <div className="field">
              <label>Commanditaire</label>
              <input value={draft.sponsor} onChange={(e) => set("sponsor", e.target.value)} placeholder="Direction métier" />
            </div>
            <div className="field">
              <label>Phase</label>
              <select value={draft.phase} onChange={(e) => set("phase", e.target.value as Phase)}>
                {(Object.keys(PHASE_LABEL) as Phase[]).map((p) => <option key={p} value={p}>{PHASE_LABEL[p]}</option>)}
              </select>
            </div>
            <div className="field">
              <label>Priorité</label>
              <select value={draft.priority} onChange={(e) => set("priority", e.target.value as Priority)}>
                {(Object.keys(PRIORITY_LABEL) as Priority[]).map((p) => <option key={p} value={p}>{PRIORITY_LABEL[p]}</option>)}
              </select>
            </div>
            <div className="field">
              <label>Début</label>
              <input type="date" value={draft.start_date ?? ""} onChange={(e) => set("start_date", e.target.value || null)} />
            </div>
            <div className="field">
              <label>Fin prévue</label>
              <input type="date" value={draft.end_date ?? ""} onChange={(e) => set("end_date", e.target.value || null)} />
            </div>
            <div className="field">
              <label>Budget prévu (€)</label>
              <input type="number" min={0} value={draft.budget ?? ""} onChange={(e) => set("budget", num(e.target.value))} />
            </div>
            <div className="field">
              <label>Budget consommé (€)</label>
              <input type="number" min={0} value={draft.spent ?? ""} onChange={(e) => set("spent", num(e.target.value))} />
            </div>
          </div>

          <h3 style={{ marginTop: 8 }}>Météo</h3>
          <p className="small muted">Votre avis remonte au portefeuille. Si le gestionnaire le surcharge, c'est son avis qui s'affiche partout.</p>
          <table className="weather-table">
            <tbody>
              {AXES.map((axis) => {
                const field = AXIS_FIELD[axis] as "health";
                const override = board.weather[axis].override;
                return (
                  <tr key={axis}>
                    <td style={{ width: 110 }}>{AXIS_LABEL[axis]}</td>
                    <td>
                      <div className="seg">
                        {(["green", "amber", "red"] as Health[]).map((h) => (
                          <button key={h} type="button" onClick={() => set(field, h)}
                            style={draft[field] === h ? { background: HEALTH_COLOR[h], color: "var(--blanc)" } : undefined}>
                            {HEALTH_LABEL[h]}
                          </button>
                        ))}
                      </div>
                    </td>
                    <td className="small">
                      {override && (
                        <span className="row" style={{ gap: 6 }}>
                          <HealthDot value={override} overridden /> Portefeuille : {HEALTH_LABEL[override]}
                        </span>
                      )}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
          <div className="field" style={{ marginTop: 10 }}>
            <label>Commentaire météo</label>
            <textarea rows={2} value={draft.health_comment} onChange={(e) => set("health_comment", e.target.value)} />
          </div>
          {board.override_comment && (
            <p className="small"><strong>Commentaire du portefeuille :</strong> {board.override_comment}</p>
          )}
        </fieldset>
        {!readOnly && (
          <div className="row" style={{ justifyContent: "flex-end" }}>
            <button onClick={() => setDraft(toDraft(board))} disabled={!dirty}>Annuler</button>
            <button className="primary" onClick={save} disabled={!dirty}>Enregistrer</button>
          </div>
        )}
      </div>

      <div>
        <div className="card">
          <h3>Indicateurs</h3>
          <div className="spacer" />
          <div className="stat"><span>Avancement</span><span style={{ width: 160 }}><Progress value={stats.progress} /></span></div>
          <div className="stat"><span>Éléments en retard</span><strong style={stats.overdue ? { color: "var(--danger)" } : undefined}>{stats.overdue}</strong></div>
          <div className="stat"><span>Projet en retard</span><strong style={stats.late ? { color: "var(--danger)" } : undefined}>{stats.late ? "Oui" : "Non"}</strong></div>
          <div className="stat"><span>Criticité (portefeuille)</span><Criticality value={board.criticality} /></div>
          {/* CHG-20, CHG-22 : charge du projet */}
          <div className="stat"><span>Charge prévue</span><strong>{formatDays(board.load_planned)}</strong></div>
          <div className="stat"><span>Charge consommée</span><strong>{formatDays(board.load_spent)}</strong></div>
          <div className="stat"><span>% consommé</span><LoadRatio value={board.load_ratio} /></div>
          {/* DEP-28 : planning au-delà de la fin prévue */}
          {board.planning_end && (
            <div className="stat"><span>Fin du planning</span>
              <strong style={board.end_date && board.planning_end > board.end_date ? { color: "var(--danger)" } : undefined}>
                {formatDate(board.planning_end)}
              </strong>
            </div>
          )}
          {board.planning_end && board.end_date && board.planning_end > board.end_date && (
            <p className="warning-line">⚠ Le planning dépasse la fin prévue du projet ({formatDate(board.end_date)}).</p>
          )}
        </div>
        <div className="spacer" />
        <PortfolioBlock board={board} />
      </div>
    </div>
  );
}

/** UI-52 : rattachement au portefeuille, géré par le chef de projet (PORT-34, PORT-48). */
function PortfolioBlock({ board }: { board: Board }) {
  const qc = useQueryClient();
  const onError = useErrorToast();
  const me = useMe();
  const portfolios = usePortfolios();
  const isManager = me.data?.id === board.manager_id;
  const choices = (portfolios.data ?? []).filter((p) => p.role !== "viewer");
  const [target, setTarget] = useState("");

  async function link(portfolioId: number | null) {
    try {
      await api(`/boards/${board.id}/portfolio`, { method: "POST", body: { portfolio_id: portfolioId } });
      await qc.invalidateQueries();
      setTarget("");
    } catch (e) { onError(e); }
  }

  return (
    <div className="card">
      <h3>Portefeuille</h3>
      <div className="spacer" />
      {board.portfolio_id ? (
        <>
          <div className="row"><strong>{board.portfolio_name}</strong>
            {board.portfolio_status && <span className={`badge ${board.portfolio_status}`}>{LINK_LABEL[board.portfolio_status]}</span>}
          </div>
          {board.portfolio_status === "rejected" && board.portfolio_note && <p className="small">Motif : {board.portfolio_note}</p>}
        </>
      ) : (
        <p className="muted">Projet local : il n'est rattaché à aucun portefeuille.</p>
      )}
      {isManager ? (
        <>
          <div className="row" style={{ marginTop: 10 }}>
            <select value={target} onChange={(e) => setTarget(e.target.value)}>
              <option value="">{board.portfolio_id ? "Changer de portefeuille…" : "Rattacher à un portefeuille…"}</option>
              {choices.filter((p) => p.id !== board.portfolio_id || board.portfolio_status === "rejected")
                .map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
            </select>
            <button className="primary" disabled={!target} onClick={() => link(Number(target))}>Demander</button>
          </div>
          {board.portfolio_id && <button className="ghost danger" style={{ marginTop: 8 }} onClick={() => link(null)}>Retirer du portefeuille</button>}
          {choices.length === 0 && <p className="small muted">Vous n'êtes contributeur d'aucun portefeuille.</p>}
        </>
      ) : (
        <p className="small muted">Seul le chef de projet peut rattacher ou retirer le projet.</p>
      )}
    </div>
  );
}
