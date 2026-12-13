// Spec 015 : fenêtres de duplication et de modèles.
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { api, todayIso, type Template, type TemplateCatalog, type TemplateKind } from "../api";
import { usePortfolios, useWorkspaces } from "../hooks";
import { Modal, useErrorToast, useToast } from "./ui";

/** Portefeuilles où l'on peut rattacher un projet ou proposer un modèle (contributeur ou gestionnaire). */
function useContribPortfolios() {
  const portfolios = usePortfolios();
  return (portfolios.data ?? []).filter((p) => p.role !== "viewer");
}

/** DUP-11 / DUP-06 : choix « Avec les valeurs » / « Sans les valeurs ». */
function ValuesChoice({ value, onChange }: { value: boolean; onChange: (v: boolean) => void }) {
  return (
    <div className="field">
      <label>Valeurs</label>
      <label className="choice">
        <input type="radio" checked={value} onChange={() => onChange(true)} /> Avec les valeurs
      </label>
      <label className="choice">
        <input type="radio" checked={!value} onChange={() => onChange(false)} /> Sans les valeurs
        <span className="small muted"> — statuts, responsables et charge consommée vidés</span>
      </label>
    </div>
  );
}

/** DUP-10, DUP-11 : fenêtre « Dupliquer le projet ». */
export function DuplicateProjectDialog({ board, onClose }: {
  board: { id: number; name: string; workspace_id: number }; onClose: () => void;
}) {
  const qc = useQueryClient();
  const navigate = useNavigate();
  const onError = useErrorToast();
  const workspaces = useWorkspaces();
  const portfolios = useContribPortfolios();
  const [name, setName] = useState(`${board.name} (copie)`);
  const [workspaceId, setWorkspaceId] = useState(String(board.workspace_id));
  const [portfolioId, setPortfolioId] = useState("");
  const [withValues, setWithValues] = useState(true);
  const [busy, setBusy] = useState(false);
  const targets = (workspaces.data ?? []).filter((w) => w.role !== "viewer");
  async function save() {
    setBusy(true);
    try {
      const copy = await api<{ id: number }>(`/boards/${board.id}/duplicate`, {
        method: "POST",
        body: { name: name.trim(), workspace_id: Number(workspaceId), portfolio_id: portfolioId ? Number(portfolioId) : null, with_values: withValues },
      });
      await qc.invalidateQueries();
      onClose();
      navigate(`/boards/${copy.id}`);
    } catch (e) { setBusy(false); onError(e); }
  }
  return (
    <Modal title="Dupliquer le projet" onClose={onClose}
      footer={<><button onClick={onClose}>Annuler</button><button className="primary" disabled={!name.trim() || busy} onClick={save}>Dupliquer</button></>}>
      <div className="field">
        <label>Nom du nouveau projet</label>
        <input autoFocus value={name} onChange={(e) => setName(e.target.value)} onFocus={(e) => e.target.select()} />
      </div>
      <div className="field">
        <label>Espace</label>
        <select value={workspaceId} onChange={(e) => setWorkspaceId(e.target.value)}>
          {targets.map((w) => <option key={w.id} value={w.id}>{w.name}</option>)}
        </select>
      </div>
      <div className="field">
        <label>Portefeuille</label>
        <select value={portfolioId} onChange={(e) => setPortfolioId(e.target.value)}>
          <option value="">Aucun — projet local</option>
          {portfolios.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
        </select>
      </div>
      <ValuesChoice value={withValues} onChange={setWithValues} />
      <p className="small muted">
        Vous serez chef de projet de la copie, en phase « Idée ». La météo, la criticité, le budget consommé
        et le rattachement au portefeuille ne sont pas copiés.
        {workspaceId !== String(board.workspace_id) && " Les responsables qui ne sont pas membres de l'espace choisi seront retirés."}
      </p>
    </Modal>
  );
}

/** MOD-01 à MOD-04 : fenêtre « Enregistrer comme modèle ». */
export function SaveTemplateDialog({ kind, path, defaultName, onClose }: {
  kind: TemplateKind; path: string; defaultName: string; onClose: () => void;
}) {
  const qc = useQueryClient();
  const onError = useErrorToast();
  const toast = useToast();
  const portfolios = useContribPortfolios();
  const [name, setName] = useState(defaultName);
  const [description, setDescription] = useState("");
  const [propose, setPropose] = useState(false);
  const [portfolioId, setPortfolioId] = useState("");
  const chosen = portfolios.find((p) => String(p.id) === portfolioId);
  const ok = !!name.trim() && (!propose || !!portfolioId);
  async function save() {
    try {
      await api(path, {
        method: "POST",
        body: { name: name.trim(), description, portfolio_id: propose && portfolioId ? Number(portfolioId) : null },
      });
      await qc.invalidateQueries({ queryKey: ["templates"] });
      toast(propose && chosen
        ? chosen.role === "manager" ? `Modèle enregistré et ajouté au portefeuille « ${chosen.name} ».` : `Modèle enregistré et proposé au portefeuille « ${chosen.name} ».`
        : "Modèle enregistré dans « Mes modèles ».");
      onClose();
    } catch (e) { onError(e); }
  }
  return (
    <Modal title={kind === "group" ? "Enregistrer le groupe comme modèle" : "Enregistrer le projet comme modèle"} onClose={onClose}
      footer={<><button onClick={onClose}>Annuler</button><button className="primary" disabled={!ok} onClick={save}>Enregistrer</button></>}>
      <div className="field">
        <label>Nom du modèle</label>
        <input autoFocus value={name} onChange={(e) => setName(e.target.value)} onFocus={(e) => e.target.select()} />
      </div>
      <div className="field">
        <label>Description (facultative)</label>
        <textarea rows={3} value={description} onChange={(e) => setDescription(e.target.value)} />
      </div>
      <p className="small muted">
        Le modèle est personnel : vous seul le voyez. Statuts, responsables et charge consommée ne sont pas repris ;
        les dates sont gardées les unes par rapport aux autres.
      </p>
      {portfolios.length > 0 && (
        <div className="field">
          <label className="choice">
            <input type="checkbox" checked={propose} onChange={(e) => setPropose(e.target.checked)} /> Proposer aussi au portefeuille
          </label>
          {propose && (
            <select value={portfolioId} onChange={(e) => setPortfolioId(e.target.value)}>
              <option value="">Choisir un portefeuille…</option>
              {portfolios.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
            </select>
          )}
          {propose && chosen && (
            <p className="small muted">
              {chosen.role === "manager"
                ? "Vous gérez ce portefeuille : le modèle y sera ajouté directement."
                : "Un gestionnaire du portefeuille devra l'approuver ; il sera alors visible de tous ses membres."}
            </p>
          )}
        </div>
      )}
    </Modal>
  );
}

/** MOD-30 : liste des modèles en deux parties, « Mes modèles » puis un intertitre par portefeuille. */
export function TemplatePicker({ kind, value, onChange }: {
  kind: TemplateKind; value: Template | null; onChange: (t: Template) => void;
}) {
  const catalog = useQuery({ queryKey: ["templates", "catalog", kind], queryFn: () => api<TemplateCatalog>(`/templates?kind=${kind}`) });
  const data = catalog.data;
  if (!data) return <div className="small muted">Chargement…</div>;
  const sections = [
    { key: "mine", title: "Mes modèles", templates: data.mine },
    ...data.portfolios.map((p) => ({ key: `pf${p.id}`, title: `📊 ${p.name}`, templates: p.templates })),
  ].filter((s) => s.templates.length);
  if (!sections.length) {
    return <div className="small muted">Aucun modèle disponible. Enregistrez un {kind === "group" ? "groupe" : "projet"} comme modèle depuis son menu « ⋯ ».</div>;
  }
  return (
    <div className="template-list">
      {sections.map((s) => (
        <div key={s.key}>
          <div className="menu-label">{s.title}</div>
          {s.templates.map((t) => (
            <button key={t.id} type="button" className={`template-opt${value?.id === t.id ? " selected" : ""}`} onClick={() => onChange(t)}>
              <strong>{t.name}</strong>
              {t.description && <span className="small muted">{t.description}</span>}
            </button>
          ))}
        </div>
      ))}
    </div>
  );
}

/** MOD-31 : reprendre les dates du modèle à partir d'une date de début, ou créer sans dates. */
export function DatesChoice({ keep, onKeep, start, onStart }: {
  keep: boolean; onKeep: (v: boolean) => void; start: string; onStart: (v: string) => void;
}) {
  return (
    <div className="field">
      <label className="choice">
        <input type="checkbox" checked={keep} onChange={(e) => onKeep(e.target.checked)} /> Reprendre les dates du modèle
      </label>
      {keep ? (
        <div className="row" style={{ gap: 8 }}>
          <span className="small">Date de début</span>
          <input type="date" value={start} onChange={(e) => onStart(e.target.value)} style={{ width: 170 }} />
        </div>
      ) : (
        <p className="small muted">Les éléments seront créés sans dates (les jalons et dépendances sont conservés).</p>
      )}
    </div>
  );
}

/** MOD-32 : « + Groupe » → « Depuis un modèle… ». */
export function GroupFromTemplateDialog({ boardId, onClose }: { boardId: number; onClose: () => void }) {
  const qc = useQueryClient();
  const onError = useErrorToast();
  const [template, setTemplate] = useState<Template | null>(null);
  const [keep, setKeep] = useState(true);
  const [start, setStart] = useState(todayIso());
  async function save() {
    if (!template) return;
    try {
      await api(`/boards/${boardId}/groups/from-template`, {
        method: "POST", body: { template_id: template.id, keep_dates: keep, start_date: keep ? start || null : null },
      });
      await qc.invalidateQueries({ queryKey: ["board", boardId] });
      onClose();
    } catch (e) { onError(e); }
  }
  return (
    <Modal title="Ajouter un groupe depuis un modèle" onClose={onClose}
      footer={<><button onClick={onClose}>Annuler</button><button className="primary" disabled={!template || (keep && !start)} onClick={save}>Ajouter le groupe</button></>}>
      <TemplatePicker kind="group" value={template} onChange={setTemplate} />
      {template && <DatesChoice keep={keep} onKeep={setKeep} start={start} onStart={setStart} />}
      {template && (
        <p className="small muted">
          Les colonnes du modèle absentes du projet y seront ajoutées.
        </p>
      )}
    </Modal>
  );
}

/** MOD-42 : section « Modèles » d'un portefeuille. Les gestionnaires voient en plus les propositions
 *  en attente (Approuver / Refuser avec motif) et peuvent renommer ou supprimer (MOD-23). */
export function PortfolioTemplatesSection({ portfolioId, isManager }: { portfolioId: number; isManager: boolean }) {
  const qc = useQueryClient();
  const onError = useErrorToast();
  const list = useQuery({
    queryKey: ["templates", "portfolio", portfolioId],
    queryFn: () => api<Template[]>(`/portfolios/${portfolioId}/templates`),
  });
  const run = async (fn: () => Promise<unknown>) => {
    try { await fn(); } catch (e) { onError(e); }
    await qc.invalidateQueries({ queryKey: ["templates"] });
  };
  const decide = (t: Template, approve: boolean) => {
    let note = "";
    if (!approve) {
      const answer = prompt(`Refuser le modèle « ${t.name} ». Motif (facultatif) :`, "");
      if (answer === null) return;
      note = answer;
    }
    void run(() => api(`/templates/${t.id}/decision`, { method: "POST", body: { approve, note } }));
  };
  const rename = (t: Template) => {
    const name = prompt("Nouveau nom du modèle :", t.name);
    if (name && name.trim() && name.trim() !== t.name) void run(() => api(`/templates/${t.id}`, { method: "PATCH", body: { name: name.trim() } }));
  };
  const remove = (t: Template) => {
    if (confirm(`Supprimer le modèle « ${t.name} » du portefeuille ?`)) void run(() => api(`/templates/${t.id}`, { method: "DELETE" }));
  };
  const all = list.data ?? [];
  const pending = all.filter((t) => t.status === "pending");
  const approved = all.filter((t) => t.status === "approved");
  return (
    <>
      {isManager && pending.length > 0 && (
        <div className="card" style={{ marginBottom: 18, borderColor: "var(--amber)" }}>
          <h3>Modèles proposés ({pending.length})</h3>
          {pending.map((t) => (
            <div key={t.id} className="member-row">
              <span className="badge">{t.kind === "group" ? "Groupe" : "Projet"}</span>
              <div className="grow">
                <strong>{t.name}</strong>
                <div className="small muted">Proposé par {t.author?.name ?? "—"}{t.description ? ` · ${t.description}` : ""}</div>
              </div>
              <button className="primary" onClick={() => decide(t, true)}>Approuver</button>
              <button onClick={() => decide(t, false)}>Refuser</button>
            </div>
          ))}
        </div>
      )}
      <div className="spacer" />
      <h2 style={{ marginBottom: 10 }}>Modèles</h2>
      <div className="card">
        {approved.length === 0 && <p className="muted small">Aucun modèle partagé dans ce portefeuille.</p>}
        {approved.map((t) => (
          <div key={t.id} className="member-row">
            <span className="badge">{t.kind === "group" ? "Groupe" : "Projet"}</span>
            <div className="grow">
              <strong>{t.name}</strong>
              <div className="small muted">{t.description || "Sans description"} · proposé par {t.author?.name ?? "—"}</div>
            </div>
            {isManager && <button className="ghost" onClick={() => rename(t)}>Renommer</button>}
            {isManager && <button className="ghost danger" onClick={() => remove(t)} title="Supprimer">🗑</button>}
          </div>
        ))}
      </div>
    </>
  );
}
