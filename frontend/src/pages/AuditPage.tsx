import { useParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { api, type AuditEntry } from "../api";

const ACTIONS: Record<string, string> = {
  create: "Création", update: "Modification", delete: "Suppression", login: "Connexion",
  add_member: "Ajout de membre", set_role: "Changement de rôle", remove_member: "Retrait de membre",
  portfolio_request: "Demande de rattachement", portfolio_decision: "Décision de rattachement",
  portfolio_leave: "Retrait du portefeuille", assessment: "Évaluation du portefeuille",
};
const ENTITIES: Record<string, string> = {
  workspace: "Espace", board: "Projet", column: "Colonne", group: "Groupe", item: "Élément", user: "Compte", portfolio: "Portefeuille",
};

/** UI-71 : journal d'audit d'un espace (AUD-02). */
export default function AuditPage() {
  const id = Number(useParams().id);
  const logs = useQuery({ queryKey: ["audit", id], queryFn: () => api<AuditEntry[]>(`/workspaces/${id}/audit?limit=300`) });
  if (logs.isError) return <div className="empty">Journal inaccessible (réservé aux propriétaires de l'espace).</div>;
  return (
    <div>
      <div className="page-head"><h1>Journal de l'espace</h1></div>
      <div className="table-wrap">
        <table className="list">
          <thead><tr><th>Date</th><th>Qui</th><th>Action</th><th>Objet</th><th>Détail</th></tr></thead>
          <tbody>
            {logs.data?.map((l) => (
              <tr key={l.id}>
                <td className="small">{new Date(l.at).toLocaleString("fr-FR")}</td>
                <td>{l.user?.name ?? "—"}</td>
                <td>{ACTIONS[l.action] ?? l.action}</td>
                <td>{ENTITIES[l.entity] ?? l.entity} {l.entity_id ? `#${l.entity_id}` : ""}</td>
                <td className="small muted" style={{ whiteSpace: "normal", maxWidth: 420 }}>
                  {Object.entries(l.details).map(([k, v]) => `${k} : ${typeof v === "object" ? JSON.stringify(v) : String(v)}`).join(" · ")}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
