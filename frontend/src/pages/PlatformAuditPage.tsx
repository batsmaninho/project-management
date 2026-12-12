import { useState } from "react";
import { Link } from "react-router-dom";
import { useInfiniteQuery } from "@tanstack/react-query";
import { api, type AuditEntry } from "../api";
import { AuditTable } from "./AuditPage";

const PAGE = 100;
const CATEGORIES: Record<string, string> = {
  "": "Toutes les catégories", connexions: "Connexions", comptes: "Comptes",
  portefeuilles: "Portefeuilles", espaces: "Espaces supprimés",
};

/** UI-75 : journal de la plateforme, réservé aux administrateurs (AUD-06 à AUD-08). */
export default function PlatformAuditPage() {
  const [category, setCategory] = useState("");
  const logs = useInfiniteQuery({
    queryKey: ["platform-audit", category],
    initialPageParam: null as number | null,
    queryFn: ({ pageParam }) => {
      const q = new URLSearchParams({ limit: String(PAGE) });
      if (category) q.set("category", category);
      if (pageParam) q.set("before_id", String(pageParam));
      return api<AuditEntry[]>(`/admin/audit?${q}`);
    },
    getNextPageParam: (last) => (last.length === PAGE ? last[last.length - 1].id : null),
  });
  if (logs.isError) return <div className="empty">Journal inaccessible (réservé aux administrateurs).</div>;
  const entries = logs.data?.pages.flat() ?? [];
  return (
    <div>
      <div className="page-head">
        <h1>Journal de la plateforme</h1>
        <Link to="/admin">← Administration</Link>
      </div>
      <div className="row" style={{ marginBottom: 12, gap: 12 }}>
        <select value={category} onChange={(e) => setCategory(e.target.value)} style={{ width: 220 }}>
          {Object.entries(CATEGORIES).map(([v, label]) => <option key={v} value={v}>{label}</option>)}
        </select>
        <span className="small muted">Comptes, connexions, portefeuilles et suppressions d'espaces. Le contenu des espaces n'y figure pas.</span>
      </div>
      <AuditTable entries={entries} />
      {logs.hasNextPage && (
        <div style={{ textAlign: "center", marginTop: 12 }}>
          <button onClick={() => logs.fetchNextPage()} disabled={logs.isFetchingNextPage}>
            {logs.isFetchingNextPage ? "Chargement…" : "Entrées plus anciennes"}
          </button>
        </div>
      )}
    </div>
  );
}
