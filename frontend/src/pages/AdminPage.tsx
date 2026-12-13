import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { api, type PortfolioSummary, type User, type UserBrief } from "../api";
import { Avatar, Modal, UserSearch, useErrorToast, useToast } from "../components/ui";

/** UI-72 : comptes et portefeuilles ; accès au journal de la plateforme (UI-75). */
export default function AdminPage() {
  const qc = useQueryClient();
  const navigate = useNavigate();
  const onError = useErrorToast();
  const toast = useToast();
  const users = useQuery({ queryKey: ["admin-users"], queryFn: () => api<User[]>("/admin/users") });
  const portfolios = useQuery({ queryKey: ["admin-portfolios"], queryFn: () => api<PortfolioSummary[]>("/admin/portfolios") });
  const [dialog, setDialog] = useState<React.ReactNode>(null);
  const close = () => setDialog(null);

  /** Renvoie false si le serveur a refusé : la fenêtre reste alors ouverte avec la saisie. */
  async function run(fn: () => Promise<unknown>, msg?: string): Promise<boolean> {
    try {
      await fn();
      await qc.invalidateQueries();
      if (msg) toast(msg);
      return true;
    } catch (e) { onError(e); return false; }
  }

  return (
    <div>
      <div className="page-head">
        <h1>Administration</h1>
        <button onClick={() => navigate("/admin/audit")}>🕘 Journal de la plateforme</button>
      </div>

      <div className="page-head">
        <h2>Comptes</h2>
        <button className="primary" onClick={() => setDialog(<NewUserDialog onClose={close} onSave={(body) => run(() => api("/admin/users", { method: "POST", body }), "Compte créé")} />)}>＋ Nouveau compte</button>
      </div>
      <div className="table-wrap">
        <table className="list">
          <thead><tr><th>Nom</th><th>E-mail</th><th>Administrateur</th><th>État</th><th /></tr></thead>
          <tbody>
            {users.data?.map((u) => (
              <tr key={u.id}>
                <td><span className="row"><Avatar user={u} /> {u.name}</span></td>
                <td>{u.email}</td>
                <td>
                  <input type="checkbox" style={{ width: "auto" }} checked={u.is_superadmin}
                    onChange={(e) => run(() => api(`/admin/users/${u.id}`, { method: "PATCH", body: { is_superadmin: e.target.checked } }))} />
                </td>
                <td>{u.is_active ? <span className="badge approved">Actif</span> : <span className="badge rejected">Désactivé</span>}</td>
                <td style={{ textAlign: "right" }}>
                  <button className="ghost" onClick={() => {
                    const pwd = prompt(`Nouveau mot de passe pour ${u.name} (10 caractères minimum) :`);
                    if (pwd) run(() => api(`/admin/users/${u.id}`, { method: "PATCH", body: { password: pwd } }), "Mot de passe modifié");
                  }}>Mot de passe</button>
                  <button className="ghost" onClick={() => run(() => api(`/admin/users/${u.id}`, { method: "PATCH", body: { is_active: !u.is_active } }))}>
                    {u.is_active ? "Désactiver" : "Réactiver"}
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="spacer" />
      <div className="page-head">
        <h2>Portefeuilles</h2>
        <button className="primary" onClick={() => setDialog(<NewPortfolioDialog onClose={close} onSave={(body) => run(() => api("/portfolios", { method: "POST", body }), "Portefeuille créé")} />)}>＋ Nouveau portefeuille</button>
      </div>
      <div className="table-wrap">
        <table className="list">
          <thead><tr><th>Nom</th><th>Service</th><th>Description</th><th /></tr></thead>
          <tbody>
            {portfolios.data?.map((p) => (
              <tr key={p.id}>
                <td>{p.name}</td><td>{p.service}</td><td className="muted">{p.description}</td>
                <td style={{ textAlign: "right" }}>
                  <button className="ghost danger" onClick={() => {
                    if (confirm(`Supprimer le portefeuille « ${p.name} » ? Ses projets redeviendront des projets locaux.`))
                      run(() => api(`/portfolios/${p.id}`, { method: "DELETE" }), "Portefeuille supprimé");
                  }}>Supprimer</button>
                </td>
              </tr>
            ))}
            {portfolios.data?.length === 0 && <tr><td colSpan={4} className="muted">Aucun portefeuille</td></tr>}
          </tbody>
        </table>
      </div>
      {dialog}
    </div>
  );
}

function NewUserDialog({ onClose, onSave }: { onClose: () => void; onSave: (b: object) => Promise<boolean> }) {
  const [f, setF] = useState({ name: "", email: "", password: "", is_superadmin: false });
  return (
    <Modal title="Nouveau compte" onClose={onClose}
      footer={<><button onClick={onClose}>Annuler</button>
        <button className="primary" disabled={!f.name || !f.email || f.password.length < 10} onClick={async () => { if (await onSave(f)) onClose(); }}>Créer</button></>}>
      <div className="field"><label>Nom</label><input autoFocus value={f.name} onChange={(e) => setF({ ...f, name: e.target.value })} /></div>
      <div className="field"><label>E-mail</label><input type="email" value={f.email} onChange={(e) => setF({ ...f, email: e.target.value })} /></div>
      <div className="field"><label>Mot de passe provisoire (10 caractères minimum)</label><input value={f.password} onChange={(e) => setF({ ...f, password: e.target.value })} /></div>
      <label className="row" style={{ color: "var(--text)", fontSize: 14 }}>
        <input type="checkbox" style={{ width: "auto" }} checked={f.is_superadmin} onChange={(e) => setF({ ...f, is_superadmin: e.target.checked })} /> Administrateur de la plateforme
      </label>
    </Modal>
  );
}

function NewPortfolioDialog({ onClose, onSave }: { onClose: () => void; onSave: (b: object) => Promise<boolean> }) {
  const [f, setF] = useState({ name: "", service: "", description: "" });
  const [manager, setManager] = useState<UserBrief | null>(null);
  return (
    <Modal title="Nouveau portefeuille" onClose={onClose}
      footer={<><button onClick={onClose}>Annuler</button>
        <button className="primary" disabled={!f.name || !manager} onClick={async () => { if (await onSave({ ...f, manager_id: manager!.id })) onClose(); }}>Créer</button></>}>
      <div className="field"><label>Nom</label><input autoFocus value={f.name} onChange={(e) => setF({ ...f, name: e.target.value })} placeholder="Ex. : Portefeuille DSI" /></div>
      <div className="field"><label>Service</label><input value={f.service} onChange={(e) => setF({ ...f, service: e.target.value })} /></div>
      <div className="field"><label>Description</label><textarea rows={2} value={f.description} onChange={(e) => setF({ ...f, description: e.target.value })} /></div>
      <div className="field">
        <label>Premier gestionnaire</label>
        {manager
          ? <div className="row"><Avatar user={manager} /> {manager.name} <button className="ghost" onClick={() => setManager(null)}>Changer</button></div>
          : <UserSearch onPick={setManager} />}
      </div>
    </Modal>
  );
}
