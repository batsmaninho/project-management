// MOD-41 : page « Mes modèles » (modèles personnels et propositions aux portefeuilles).
import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { api, formatDate, TEMPLATE_KIND_LABEL, type MyTemplates, type Template } from "../api";
import { EditableText } from "../components/Editable";
import { Modal, useErrorToast, useToast } from "../components/ui";
import { usePortfolios } from "../hooks";

const STATUS_LABEL = { pending: "En attente", approved: "Approuvé", rejected: "Refusé" } as const;

export default function TemplatesPage() {
  const qc = useQueryClient();
  const onError = useErrorToast();
  const data = useQuery({ queryKey: ["templates", "mine"], queryFn: () => api<MyTemplates>("/templates/mine") });
  const [dialog, setDialog] = useState<React.ReactNode>(null);
  const run = async (fn: () => Promise<unknown>) => {
    try { await fn(); } catch (e) { onError(e); }
    await qc.invalidateQueries({ queryKey: ["templates"] });
  };
  const update = (t: Template, patch: { name?: string; description?: string }) =>
    run(() => api(`/templates/${t.id}`, { method: "PATCH", body: patch }));
  const remove = (t: Template) => {
    if (confirm(`Supprimer définitivement le modèle « ${t.name} » ?`)) void run(() => api(`/templates/${t.id}`, { method: "DELETE" }));
  };
  if (!data.data) return null;
  const { templates, proposals } = data.data;
  return (
    <div>
      <div className="page-head">
        <div>
          <h1>📋 Mes modèles</h1>
          <p className="muted small">
            Vos modèles personnels, visibles de vous seul. Pour en créer un, utilisez « Enregistrer comme modèle »
            dans le menu « ⋯ » d'un groupe ou d'un projet.
          </p>
        </div>
      </div>
      <div className="card" style={{ marginBottom: 18 }}>
        {templates.length === 0 && <p className="muted">Aucun modèle pour l'instant.</p>}
        {templates.length > 0 && (
          <table className="list">
            <thead><tr><th>Type</th><th>Nom</th><th>Description</th><th>Créé le</th><th /></tr></thead>
            <tbody>
              {templates.map((t) => (
                <tr key={t.id}>
                  <td><span className="badge">{TEMPLATE_KIND_LABEL[t.kind]}</span></td>
                  <td><strong><EditableText value={t.name} onSave={(name) => update(t, { name })} /></strong></td>
                  <td className="small"><EditableText value={t.description || "—"} onSave={(d) => update(t, { description: d === "—" ? "" : d })} /></td>
                  <td className="small muted">{formatDate(t.created_at)}</td>
                  <td style={{ whiteSpace: "nowrap", textAlign: "right" }}>
                    <button onClick={() => setDialog(<ProposeDialog template={t} onClose={() => setDialog(null)} />)}>Proposer à un portefeuille</button>{" "}
                    <button className="ghost danger" onClick={() => remove(t)} title="Supprimer">🗑</button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      <h3>Mes propositions aux portefeuilles</h3>
      <div className="card">
        {proposals.length === 0 && <p className="muted">Aucune proposition.</p>}
        {proposals.map((t) => (
          <div key={t.id} className="member-row">
            <span className="badge">{TEMPLATE_KIND_LABEL[t.kind]}</span>
            <div className="grow">
              <strong>{t.name}</strong>
              <div className="small muted">📊 {t.portfolio_name} · proposé le {formatDate(t.created_at)}</div>
              {t.status === "rejected" && t.note && <div className="small">Motif du refus : {t.note}</div>}
            </div>
            {t.status && <span className={`badge ${t.status}`}>{STATUS_LABEL[t.status]}</span>}
          </div>
        ))}
      </div>
      {dialog}
    </div>
  );
}

/** MOD-24, MOD-25 : proposer plus tard (ou à nouveau) un modèle personnel. */
function ProposeDialog({ template, onClose }: { template: Template; onClose: () => void }) {
  const qc = useQueryClient();
  const onError = useErrorToast();
  const toast = useToast();
  const portfolios = (usePortfolios().data ?? []).filter((p) => p.role !== "viewer");
  const [portfolioId, setPortfolioId] = useState("");
  const chosen = portfolios.find((p) => String(p.id) === portfolioId);
  async function save() {
    try {
      await api(`/templates/${template.id}/propose`, { method: "POST", body: { portfolio_id: Number(portfolioId) } });
      await qc.invalidateQueries({ queryKey: ["templates"] });
      toast(chosen?.role === "manager" ? "Modèle ajouté au portefeuille." : "Proposition envoyée au gestionnaire du portefeuille.");
      onClose();
    } catch (e) { onError(e); }
  }
  return (
    <Modal title={`Proposer « ${template.name} »`} onClose={onClose}
      footer={<><button onClick={onClose}>Annuler</button><button className="primary" disabled={!portfolioId} onClick={save}>Proposer</button></>}>
      {portfolios.length === 0 ? (
        <p className="muted">Vous n'êtes contributeur ou gestionnaire d'aucun portefeuille.</p>
      ) : (
        <div className="field">
          <label>Portefeuille</label>
          <select autoFocus value={portfolioId} onChange={(e) => setPortfolioId(e.target.value)}>
            <option value="">Choisir un portefeuille…</option>
            {portfolios.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
          </select>
        </div>
      )}
      <p className="small muted">
        Une copie du modèle est envoyée au portefeuille ; votre modèle personnel reste inchangé.
        {chosen && (chosen.role === "manager" ? " Vous gérez ce portefeuille : elle y sera ajoutée directement." : " Un gestionnaire devra l'approuver.")}
      </p>
    </Modal>
  );
}
