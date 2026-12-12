import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { api, todayIso, type Template, type UserBrief, type Workspace } from "../api";
import { usePortfolios } from "../hooks";
import { DatesChoice, TemplatePicker } from "./templates";
import { Avatar, Modal, UserSearch, useErrorToast } from "./ui";

export function NewWorkspaceDialog({ onClose }: { onClose: () => void }) {
  const qc = useQueryClient();
  const onError = useErrorToast();
  const [name, setName] = useState("");
  async function save() {
    try {
      await api("/workspaces", { method: "POST", body: { name } });
      await qc.invalidateQueries({ queryKey: ["workspaces"] });
      onClose();
    } catch (e) { onError(e); }
  }
  return (
    <Modal title="Nouvel espace de travail" onClose={onClose}
      footer={<><button onClick={onClose}>Annuler</button><button className="primary" disabled={!name.trim()} onClick={save}>Créer</button></>}>
      <div className="field">
        <label>Nom de l'espace</label>
        <input autoFocus value={name} onChange={(e) => setName(e.target.value)} placeholder="Ex. : DSI, Direction des opérations" onKeyDown={(e) => e.key === "Enter" && name.trim() && save()} />
      </div>
      <p className="small muted">Vous en serez propriétaire et pourrez y inviter des collègues.</p>
    </Modal>
  );
}

/** UI-74 / ESP-08 : renommer un espace (propriétaires). */
export function RenameWorkspaceDialog({ ws, onClose }: { ws: Workspace; onClose: () => void }) {
  const qc = useQueryClient();
  const onError = useErrorToast();
  const [name, setName] = useState(ws.name);
  const ok = !!name.trim() && name.trim() !== ws.name;
  async function save() {
    try {
      await api(`/workspaces/${ws.id}`, { method: "PATCH", body: { name: name.trim() } });
      await qc.invalidateQueries({ queryKey: ["workspaces"] });
      onClose();
    } catch (e) { onError(e); }
  }
  return (
    <Modal title="Renommer l'espace" onClose={onClose}
      footer={<><button onClick={onClose}>Annuler</button><button className="primary" disabled={!ok} onClick={save}>Renommer</button></>}>
      <div className="field">
        <label>Nom de l'espace</label>
        <input autoFocus value={name} onChange={(e) => setName(e.target.value)} onFocus={(e) => e.target.select()}
          onKeyDown={(e) => e.key === "Enter" && ok && save()} />
      </div>
    </Modal>
  );
}

/** UI-73 / ESP-09 : supprimer un espace et ses projets, après avoir retapé son nom. */
export function DeleteWorkspaceDialog({ ws, onClose }: { ws: Workspace; onClose: () => void }) {
  const qc = useQueryClient();
  const navigate = useNavigate();
  const onError = useErrorToast();
  const [typed, setTyped] = useState("");
  const [busy, setBusy] = useState(false);
  const ok = typed === ws.name && !busy;
  const n = ws.boards.length;
  async function remove() {
    setBusy(true);
    try {
      await api(`/workspaces/${ws.id}`, { method: "DELETE" });
    } catch (e) {
      setBusy(false);
      onError(e);
      return;
    }
    for (const b of ws.boards) qc.removeQueries({ queryKey: ["board", b.id] });
    await qc.invalidateQueries({ queryKey: ["workspaces"] });
    await qc.invalidateQueries({ queryKey: ["portfolio"] });
    await qc.invalidateQueries({ queryKey: ["portfolios"] });
    onClose();
    navigate("/");
  }
  return (
    <Modal title="Supprimer l'espace" onClose={onClose}
      footer={<><button onClick={onClose}>Annuler</button><button className="primary danger-bg" disabled={!ok} onClick={remove}>Supprimer définitivement</button></>}>
      <p>
        L'espace <strong>« {ws.name} »</strong>, ses membres et{" "}
        <strong>{n === 0 ? "aucun projet" : n === 1 ? "son projet" : `ses ${n} projets`}</strong>{" "}
        seront supprimés définitivement{n > 0 ? ", et retirés des portefeuilles" : ""}. Cette action est irréversible.
      </p>
      {n > 0 && (
        <ul className="small">
          {ws.boards.map((b) => <li key={b.id}>{b.name}</li>)}
        </ul>
      )}
      <div className="field">
        <label>Pour confirmer, tapez le nom de l'espace : <strong>{ws.name}</strong></label>
        <input autoFocus value={typed} onChange={(e) => setTyped(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && ok && remove()} />
      </div>
    </Modal>
  );
}

/** UI-15 : nom du projet + portefeuille facultatif (PORT-32). */
export function NewProjectDialog({ workspaceId, onClose }: { workspaceId: number; onClose: () => void }) {
  const qc = useQueryClient();
  const navigate = useNavigate();
  const onError = useErrorToast();
  const portfolios = usePortfolios();
  const choices = (portfolios.data ?? []).filter((p) => p.role !== "viewer");
  const [name, setName] = useState("");
  const [portfolioId, setPortfolioId] = useState<string>("");
  // MOD-30, MOD-31 : partir d'un projet vide ou d'un modèle
  const [fromTemplate, setFromTemplate] = useState(false);
  const [template, setTemplate] = useState<Template | null>(null);
  const [keepDates, setKeepDates] = useState(true);
  const [start, setStart] = useState(todayIso());
  const pickTemplate = (t: Template) => {
    setTemplate(t);
    // MOD-31 : un modèle de portefeuille présélectionne ce portefeuille (si l'on peut s'y rattacher)
    if (t.portfolio_id && choices.some((p) => p.id === t.portfolio_id)) setPortfolioId(String(t.portfolio_id));
  };
  const useTemplate = fromTemplate && !!template;
  async function save() {
    try {
      const board = await api<{ id: number }>(`/workspaces/${workspaceId}/boards`, {
        method: "POST",
        body: {
          name, portfolio_id: portfolioId ? Number(portfolioId) : null,
          ...(useTemplate ? { template_id: template!.id, keep_dates: keepDates, start_date: keepDates ? start || null : null } : {}),
        },
      });
      await qc.invalidateQueries();
      onClose();
      navigate(`/boards/${board.id}`);
    } catch (e) { onError(e); }
  }
  const chosen = choices.find((p) => String(p.id) === portfolioId);
  return (
    <Modal title="Nouveau projet" onClose={onClose}
      footer={<><button onClick={onClose}>Annuler</button><button className="primary"
        disabled={!name.trim() || (fromTemplate && (!template || (keepDates && !start)))} onClick={save}>Créer le projet</button></>}>
      <div className="field">
        <label>Partir de</label>
        <div className="seg">
          <button type="button" className={fromTemplate ? "" : "active"} onClick={() => setFromTemplate(false)}>Projet vide</button>
          <button type="button" className={fromTemplate ? "active" : ""} onClick={() => setFromTemplate(true)}>Un modèle</button>
        </div>
      </div>
      {fromTemplate && <TemplatePicker kind="project" value={template} onChange={pickTemplate} />}
      {useTemplate && <DatesChoice keep={keepDates} onKeep={setKeepDates} start={start} onStart={setStart} />}
      <div className="field">
        <label>Nom du projet</label>
        <input autoFocus value={name} onChange={(e) => setName(e.target.value)} />
      </div>
      <div className="field">
        <label>Portefeuille</label>
        <select value={portfolioId} onChange={(e) => setPortfolioId(e.target.value)}>
          <option value="">Aucun — projet local</option>
          {choices.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
        </select>
      </div>
      <p className="small muted">
        Vous serez chef de projet.{" "}
        {chosen && (chosen.role === "manager"
          ? "Vous gérez ce portefeuille : le rattachement sera approuvé directement."
          : "Le rattachement sera soumis à l'approbation du gestionnaire du portefeuille.")}
        {!portfolioId && " Un projet local n'est visible que des membres de l'espace ; vous pourrez le rattacher plus tard."}
      </p>
    </Modal>
  );
}

/** Gestion des membres d'un espace (UI-70) ou d'un portefeuille (UI-66). */
export function MembersDialog<R extends string>({ title, path, roles, canManage, onClose, invalidate }: {
  title: string;
  path: string; // ex. /workspaces/3/members
  roles: Record<R, string>;
  canManage: boolean;
  onClose: () => void;
  invalidate?: string[][];
}) {
  const qc = useQueryClient();
  const onError = useErrorToast();
  const members = useQuery({ queryKey: ["members", path], queryFn: () => api<{ user: UserBrief; role: R }[]>(path) });
  const defaultRole = Object.keys(roles)[1] as R;

  async function run(fn: () => Promise<unknown>) {
    try {
      await fn();
      await qc.invalidateQueries({ queryKey: ["members", path] });
      for (const key of invalidate ?? []) await qc.invalidateQueries({ queryKey: key });
    } catch (e) { onError(e); }
  }
  const setRole = (userId: number, role: R) => run(() => api(path, { method: "PUT", body: { user_id: userId, role } }));
  const remove = (userId: number) => run(() => api(`${path}/${userId}`, { method: "DELETE" }));

  return (
    <Modal title={title} onClose={onClose} footer={<button onClick={onClose}>Fermer</button>}>
      {canManage && (
        <div className="field">
          <label>Ajouter une personne</label>
          <UserSearch exclude={members.data?.map((m) => m.user.id)} onPick={(u) => setRole(u.id, defaultRole)} />
        </div>
      )}
      {members.data?.map((m) => (
        <div key={m.user.id} className="member-row">
          <Avatar user={m.user} />
          <div className="grow">
            <div>{m.user.name}</div>
            <div className="small muted">{m.user.email}</div>
          </div>
          {canManage ? (
            <>
              <select value={m.role} onChange={(e) => setRole(m.user.id, e.target.value as R)}>
                {(Object.keys(roles) as R[]).map((r) => <option key={r} value={r}>{roles[r]}</option>)}
              </select>
              <button className="ghost danger" title="Retirer" onClick={() => remove(m.user.id)}>✕</button>
            </>
          ) : (
            <span className="badge">{roles[m.role]}</span>
          )}
        </div>
      ))}
    </Modal>
  );
}
