import { COULEURS } from "../../palette";
import { useRef, useState } from "react";
import { addDays, formatDate, formatDays, type Board, type Item, type Timeline } from "../../api";
import type { BoardActions } from "./actions";
import { isDone } from "./cells";
import { childrenOf, dependencyColumn, itemLoad, timelineColumn, timelineOf } from "./planning";
import { Markers, ScaleHeader, makeScale, widthOf, xOf, type Scale } from "./Timeline";

const ROW_H = 32;
const LABEL_W = 260;

type Row =
  | { kind: "group"; id: string; title: string; color: string }
  | { kind: "item"; id: string; item: Item; color: string; sub: boolean };

type Drag = { id: number; mode: "move" | "start" | "end"; x0: number; delta: number };

/** DEP-40 : Gantt du projet, avec flèches de dépendance ; déplacer ou étirer une barre
 *  modifie les dates et passe par la fenêtre d'impact (DEP-50). */
export default function GanttView({ board, items, actions, readOnly }: {
  board: Board; items: Item[]; actions: BoardActions; readOnly: boolean;
}) {
  const tlCol = timelineColumn(board);
  const depCol = dependencyColumn(board);
  const [drag, setDrag] = useState<Drag | null>(null);
  const dragRef = useRef<Drag | null>(null);

  if (!tlCol) return <div className="empty">Ajoutez une colonne « Chronologie » pour utiliser le Gantt.</div>;

  const children = childrenOf(board);
  const visible = new Set(items.map((i) => i.id));
  const rows: Row[] = [];
  for (const g of board.groups) {
    const tasks = items.filter((i) => i.group_id === g.id && i.parent_id == null).sort((a, b) => a.position - b.position);
    if (!tasks.length) continue;
    rows.push({ kind: "group", id: `g${g.id}`, title: g.title, color: g.color });
    for (const t of tasks) {
      rows.push({ kind: "item", id: `i${t.id}`, item: t, color: g.color, sub: false });
      for (const s of children.get(t.id) ?? []) {
        if (visible.has(s.id) && timelineOf(s, board)) rows.push({ kind: "item", id: `i${s.id}`, item: s, color: g.color, sub: true });
      }
    }
  }
  const dates = items.flatMap((i) => {
    const t = timelineOf(i, board);
    return t ? [t.start, t.end] : [];
  });
  if (board.end_date) dates.push(board.end_date);
  const scale = makeScale(dates, Math.max(600, window.innerWidth - 620), 6, 36);
  if (!scale) {
    return <div className="empty">Aucun élément daté : renseignez la colonne « {tlCol.title} » dans la vue Tableau.</div>;
  }

  const rowIndex = new Map<number, number>();
  rows.forEach((r, i) => r.kind === "item" && rowIndex.set(r.item.id, i));
  const height = rows.length * ROW_H;

  const shown = (item: Item): Timeline | null => {
    const t = timelineOf(item, board);
    if (!t || !drag || drag.id !== item.id) return t;
    if (drag.mode === "move") return { start: addDays(t.start, drag.delta), end: addDays(t.end, drag.delta) };
    if (drag.mode === "start") {
      const start = addDays(t.start, drag.delta);
      return { start: start > t.end ? t.end : start, end: t.end };
    }
    const end = addDays(t.end, drag.delta);
    return { start: t.start, end: end < t.start ? t.start : end };
  };

  function begin(e: React.PointerEvent, item: Item, mode: Drag["mode"]) {
    if (readOnly) return;
    e.preventDefault();
    e.stopPropagation();
    const d = { id: item.id, mode, x0: e.clientX, delta: 0 };
    dragRef.current = d;
    setDrag(d);
    const onMove = (ev: PointerEvent) => {
      const cur = dragRef.current;
      if (!cur) return;
      const delta = Math.round((ev.clientX - cur.x0) / scale!.dayW);
      if (delta !== cur.delta) {
        dragRef.current = { ...cur, delta };
        setDrag(dragRef.current);
      }
    };
    const onUp = () => {
      window.removeEventListener("pointermove", onMove);
      window.removeEventListener("pointerup", onUp);
      const cur = dragRef.current;
      dragRef.current = null;
      setDrag(null);
      if (!cur || cur.delta === 0) return;
      const t = timelineOf(item, board)!;
      let next: Timeline;
      if (cur.mode === "move") next = { start: addDays(t.start, cur.delta), end: addDays(t.end, cur.delta) };
      else if (cur.mode === "start") next = { start: [addDays(t.start, cur.delta), t.end].sort()[0]!, end: t.end };
      else next = { start: t.start, end: [addDays(t.end, cur.delta), t.start].sort()[1]! };
      actions.patchValues(item, { [String(tlCol!.id)]: next });
    };
    window.addEventListener("pointermove", onMove);
    window.addEventListener("pointerup", onUp);
  }

  // Flèches fin → début (DEP-21)
  const arrows: { d: string; key: string }[] = [];
  if (depCol) {
    for (const r of rows) {
      if (r.kind !== "item" || r.sub) continue;
      const to = shown(r.item);
      const targets = (r.item.values[String(depCol.id)] as number[] | undefined) ?? [];
      for (const pid of targets) {
        const pred = board.items.find((i) => i.id === pid);
        const from = pred ? shown(pred) : null;
        const pi = rowIndex.get(pid);
        if (!to || !from || pi === undefined) continue;
        const x1 = xOf(scale, from.end) + scale.dayW;
        const y1 = pi * ROW_H + ROW_H / 2;
        const x2 = xOf(scale, to.start);
        const y2 = rowIndex.get(r.item.id)! * ROW_H + ROW_H / 2;
        const mid = Math.max(x1 + 6, Math.min(x2 - 6, x1 + 12));
        arrows.push({ key: `${pid}-${r.item.id}`, d: `M${x1},${y1} H${mid} V${y2} H${x2 - 1}` });
      }
    }
  }
  const planned = board.columns.find((c) => c.settings.role === "load_planned");

  return (
    <div className="gantt-project">
      <div className="gp-legend small muted">
        {readOnly ? "Lecture seule." : "Glissez une barre pour la déplacer, ses bords pour changer le début ou la fin."}
        {" "}◆ jalon · flèche = « dépend de » · ligne bleue = aujourd'hui{board.end_date ? " · ligne rouge = fin prévue du projet" : ""}
      </div>
      <div className="gp-scroll">
        <div className="gp-grid" style={{ gridTemplateColumns: `${LABEL_W}px ${scale.days * scale.dayW}px` }}>
          <div className="gp-corner">Élément</div>
          <ScaleHeader scale={scale} />
          <div className="gp-labels">
            {rows.map((r) => r.kind === "group"
              ? <div key={r.id} className="gp-row gp-group" style={{ color: r.color }}>{r.title}</div>
              : (
                <div key={r.id} className={`gp-row${r.sub ? " sub" : ""}`} title={r.item.name}>
                  {r.sub && <span className="sub-mark">↳</span>}
                  {r.item.is_milestone && <span className="milestone">◆</span>}
                  <span className="ellipsis">{r.item.name}</span>
                  {planned && !r.item.is_milestone && !r.sub && (
                    <span className="small muted" style={{ marginLeft: "auto" }}>
                      {formatDays(itemLoad(r.item, planned, children.get(r.item.id) ?? [])) || ""}
                    </span>
                  )}
                </div>
              ))}
          </div>
          <div className="gp-canvas" style={{ height }}>
            <WeekBands scale={scale} height={height} />
            <Markers scale={scale} height={height}
              lines={board.end_date ? [{ iso: board.end_date, color: "var(--danger)", label: "Fin prévue du projet" }] : []} />
            <svg className="gp-arrows" width={scale.days * scale.dayW} height={height}>
              <defs>
                <marker id="gp-head" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" orient="auto">
                  <path d="M0,0 L8,4 L0,8 z" fill={COULEURS.fleche} />
                </marker>
              </defs>
              {arrows.map((a) => <path key={a.key} d={a.d} fill="none" stroke={COULEURS.fleche} strokeWidth={1.5} markerEnd="url(#gp-head)" />)}
            </svg>
            {rows.map((r, idx) => {
              if (r.kind !== "item") return null;
              const t = shown(r.item);
              if (!t) return <div key={r.id} className="gp-nodate" style={{ top: idx * ROW_H + 8 }}>sans dates</div>;
              const done = isDone(board, r.item);
              const moving = drag?.id === r.item.id;
              if (r.item.is_milestone) {
                return (
                  <div key={r.id} className={`gp-milestone${moving ? " moving" : ""}${readOnly ? "" : " draggable"}`}
                    style={{ left: xOf(scale, t.end) + scale.dayW / 2 - 8, top: idx * ROW_H + 8 }}
                    title={`◆ ${r.item.name} : ${formatDate(t.end)}`}
                    onPointerDown={(e) => begin(e, r.item, "move")} />
                );
              }
              return (
                <div key={r.id}
                  className={`gp-bar${r.sub ? " sub" : ""}${done ? " done" : ""}${moving ? " moving" : ""}${readOnly ? "" : " draggable"}`}
                  style={{ left: xOf(scale, t.start), width: widthOf(scale, t), top: idx * ROW_H + (r.sub ? 10 : 6), background: r.color }}
                  title={`${r.item.name} : ${formatDate(t.start)} → ${formatDate(t.end)}`}
                  onPointerDown={(e) => !r.sub && begin(e, r.item, "move")}>
                  {!readOnly && !r.sub && <span className="gp-handle start" onPointerDown={(e) => begin(e, r.item, "start")} />}
                  <span className="gp-bar-label">{moving ? `${formatDate(t.start)} → ${formatDate(t.end)}` : r.item.name}</span>
                  {!readOnly && !r.sub && <span className="gp-handle end" onPointerDown={(e) => begin(e, r.item, "end")} />}
                </div>
              );
            })}
          </div>
        </div>
      </div>
      {board.planning_end && board.end_date && board.planning_end > board.end_date && (
        <p className="warning-line">⚠ Le planning ({formatDate(board.planning_end)}) dépasse la fin prévue du projet ({formatDate(board.end_date)}).</p>
      )}
    </div>
  );
}

/** Bandes grisées des week-ends, pour la lecture. */
function WeekBands({ scale, height }: { scale: Scale; height: number }) {
  const bands = [];
  for (let d = 0; d < scale.days; d++) {
    const day = new Date(addDays(scale.from, d) + "T00:00:00Z").getUTCDay();
    if (day === 6) bands.push(<div key={d} className="gp-weekend" style={{ left: d * scale.dayW, width: scale.dayW * 2, height }} />);
  }
  return <>{bands}</>;
}
