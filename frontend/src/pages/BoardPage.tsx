import { useMemo, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { api, LINK_LABEL, PHASE_LABEL, todayIso, type Board } from "../api";
import { EditableText } from "../components/Editable";
import { Avatar, Popover, Progress, useErrorToast, WeatherDots } from "../components/ui";
import { DuplicateProjectDialog, SaveTemplateDialog } from "../components/templates";
import { useBoardActions } from "./board/actions";
import { isDone } from "./board/cells";
import KanbanView from "./board/KanbanView";
import ProjectSheet from "./board/ProjectSheet";
import GanttView from "./board/GanttView";
import ImpactDialog from "./board/ImpactDialog";
import TableView from "./board/TableView";

type Tab = "table" | "kanban" | "gantt" | "sheet";

export default function BoardPage() {
  const id = Number(useParams().id);
  const navigate = useNavigate();
  const qc = useQueryClient();
  const onError = useErrorToast();
  const board = useQuery({ queryKey: ["board", id], queryFn: () => api<Board>(`/boards/${id}`) });
  const actions = useBoardActions(id);
  const [tab, setTab] = useState<Tab>("table");
  const [search, setSearch] = useState("");
  const [menu, setMenu] = useState(false);
  const [dialog, setDialog] = useState<React.ReactNode>(null);

  const b = board.data;
  const stats = useMemo(() => {
    if (!b) return { progress: 0, overdue: 0, late: false };
    // SUB-06 : tâches seulement ; DEP-05 : fin de chronologie
    const tasks = b.items.filter((i) => i.parent_id == null);
    const dateCols = b.columns.filter((c) => c.type === "date").map((c) => String(c.id));
    const tlCols = b.columns.filter((c) => c.type === "timeline").map((c) => String(c.id));
    const today = todayIso();
    const done = tasks.filter((i) => isDone(b, i)).length;
    const overdue = tasks.filter((i) => !isDone(b, i) && [
      ...dateCols.map((k) => i.values[k]),
      ...tlCols.map((k) => (i.values[k] as { end?: string } | undefined)?.end),
    ].some((v) => typeof v === "string" && v < today)).length;
    return {
      progress: b.phase === "done" && !tasks.length ? 1 : tasks.length ? done / tasks.length : 0,
      overdue,
      late: !!b.end_date && b.end_date < today && b.phase !== "done",
    };
  }, [b]);

  if (board.isError) return <div className="empty">Projet introuvable ou accès refusé.</div>;
  if (!b) return null;

  const readOnly = b.role === "viewer";
  const manager = b.members.find((m) => m.id === b.manager_id);
  // SUB-22 : la recherche trouve aussi les sous-éléments ; leur tâche s'affiche dépliée
  const q = search.trim().toLowerCase();
  const matches = q ? b.items.filter((i) => i.name.toLowerCase().includes(q)) : b.items;
  const forceOpen = new Set(q ? matches.filter((i) => i.parent_id != null).map((i) => i.parent_id!) : []);
  const items = q ? b.items.filter((i) => matches.includes(i) || forceOpen.has(i.id)) : b.items;
  const tasks = items.filter((i) => i.parent_id == null);

  function addItem() {
    const group = b!.groups[0];
    if (group) actions.addItem(group.id, "Nouvel élément");
  }

  return (
    <div>
      <div className="page-head">
        <div>
          <h1><EditableText value={b.name} disabled={readOnly} onSave={(name) => actions.updateBoard({ name })} inputStyle={{ fontSize: 22, width: 420 }} /></h1>
          <div className="row wrap" style={{ marginTop: 8, gap: 14 }}>
            <WeatherDots weather={b.weather} labels />
            <span className="badge">{PHASE_LABEL[b.phase]}</span>
            {b.portfolio_name
              ? <span className={`badge ${b.portfolio_status ?? ""}`} title={b.portfolio_status ? LINK_LABEL[b.portfolio_status] : ""}>
                  📊 {b.portfolio_name}{b.portfolio_status !== "approved" && b.portfolio_status ? ` — ${LINK_LABEL[b.portfolio_status]}` : ""}
                </span>
              : <span className="badge">Projet local</span>}
            {manager && <span className="row small muted" style={{ gap: 6 }}><Avatar user={manager} /> {manager.name}</span>}
            <span style={{ width: 160 }}><Progress value={stats.progress} /></span>
          </div>
        </div>
        {!readOnly && (
          <span className="row" style={{ gap: 6, position: "relative" }}>
          {/* DUP-10, MOD-01 : menu du projet */}
          <button className="ghost" title="Options du projet" onClick={() => setMenu(true)}>⋯</button>
          {menu && (
            <Popover onClose={() => setMenu(false)} style={{ top: 36, right: 0, width: 240 }}>
              <button className="opt" onClick={() => { setMenu(false); setDialog(<DuplicateProjectDialog board={b} onClose={() => setDialog(null)} />); }}>
                ⧉ Dupliquer le projet
              </button>
              <button className="opt" onClick={() => {
                setMenu(false);
                setDialog(<SaveTemplateDialog kind="project" path={`/boards/${b.id}/template`} defaultName={b.name} onClose={() => setDialog(null)} />);
              }}>📋 Enregistrer comme modèle</button>
            </Popover>
          )}
          <button className="ghost danger" onClick={async () => {
            if (!confirm(`Supprimer définitivement le projet « ${b.name} » ?`)) return;
            try {
              await api(`/boards/${b.id}`, { method: "DELETE" });
            } catch (e) {
              onError(e);
              return;
            }
            qc.removeQueries({ queryKey: ["board", b.id] });
            await qc.invalidateQueries({ queryKey: ["workspaces"] });
            await qc.invalidateQueries({ queryKey: ["portfolio"] });
            navigate("/");
          }}>Supprimer le projet</button>
          </span>
        )}
      </div>
      {dialog}

      <div className="tabs">
        <button className={tab === "table" ? "active" : ""} onClick={() => setTab("table")}>Tableau</button>
        <button className={tab === "kanban" ? "active" : ""} onClick={() => setTab("kanban")}>Kanban</button>
        <button className={tab === "gantt" ? "active" : ""} onClick={() => setTab("gantt")}>Gantt</button>
        <button className={tab === "sheet" ? "active" : ""} onClick={() => setTab("sheet")}>Fiche projet</button>
      </div>

      {tab !== "sheet" && (
        <div className="toolbar">
          {!readOnly && <button className="primary" onClick={addItem}>＋ Nouvel élément</button>}
          <input placeholder="🔍 Rechercher" value={search} onChange={(e) => setSearch(e.target.value)} />
          <a href={`/api/boards/${b.id}/export.xlsx`}><button>⤓ Export Excel</button></a>
          {readOnly && <span className="badge">Lecture seule</span>}
        </div>
      )}

      {tab === "table" && <TableView board={b} items={items} actions={actions} readOnly={readOnly} forceOpen={forceOpen} searching={!!q} />}
      {tab === "kanban" && <KanbanView board={b} items={tasks} actions={actions} readOnly={readOnly} />}
      {tab === "gantt" && <GanttView board={b} items={items} actions={actions} readOnly={readOnly} />}
      {actions.impact && (
        <ImpactDialog board={b} pending={actions.impact} onApply={actions.applyImpact} onCancel={actions.cancelImpact} />
      )}
      {tab === "sheet" && <ProjectSheet board={b} actions={actions} readOnly={readOnly} stats={stats} />}
    </div>
  );
}
