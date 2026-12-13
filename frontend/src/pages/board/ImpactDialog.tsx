import { METEO } from "../../palette";
import { daysBetween, formatDate, type Board, type Timeline } from "../../api";
import { Modal } from "../../components/ui";
import type { PendingImpact } from "./actions";
import { timelineOf } from "./planning";
import { Markers, ScaleHeader, makeScale, widthOf, xOf } from "./Timeline";

const ROW_H = 26;
const LABEL_W = 200;

const span = (t: Timeline | null) =>
  !t ? "sans dates" : t.start === t.end ? formatDate(t.end) : `${formatDate(t.start)} → ${formatDate(t.end)}`;

const signed = (n: number) => `${n > 0 ? "+" : ""}${n} jour${Math.abs(n) > 1 ? "s" : ""}`;

/** DEP-50 à DEP-55 : fenêtre « Impact sur le planning », avant d'enregistrer. */
export default function ImpactDialog({ board, pending, onApply, onCancel }: {
  board: Board; pending: PendingImpact; onApply: () => void; onCancel: () => void;
}) {
  const imp = pending.impact;
  const shifted = new Map(imp.shifts.map((s) => [s.item_id, s]));
  const milestones = imp.shifts.filter((s) => s.is_milestone);

  // DEP-54 : impact sur la fin du planning et sur la fin prévue du projet
  const before = imp.planning_end_before;
  const after = imp.planning_end_after;
  const endDelta = before && after ? daysBetween(before, after) : 0;
  const overrun = imp.project_end_date && after && after > imp.project_end_date
    ? daysBetween(imp.project_end_date, after) : 0;
  const wasOverrun = imp.project_end_date && before && before > imp.project_end_date;

  // DEP-53 : chronologie globale (tâches et jalons datés), avant en grisé, après en couleur
  const groupColor = new Map(board.groups.map((g) => [g.id, g.color]));
  const groupPos = new Map(board.groups.map((g) => [g.id, g.position]));
  const rows = board.items
    .filter((i) => i.parent_id == null)
    .map((i) => {
      const current = timelineOf(i, board);
      const next = i.id === imp.item_id ? imp.new : shifted.get(i.id)?.new ?? current;
      return { item: i, old: i.id === imp.item_id ? imp.old : current, next };
    })
    .filter((r) => r.old || r.next)
    .sort((a, b) => (groupPos.get(a.item.group_id)! - groupPos.get(b.item.group_id)!) || a.item.position - b.item.position);
  const dates = rows.flatMap((r) => [r.old, r.next].flatMap((t) => (t ? [t.start, t.end] : [])));
  if (imp.project_end_date) dates.push(imp.project_end_date);
  const scale = makeScale(dates, 640, 3, 24);
  const height = rows.length * ROW_H;

  return (
    <Modal title="Impact sur le planning" onClose={onCancel} wide
      footer={<>
        <button onClick={onCancel}>Annuler</button>
        <button className="primary" onClick={onApply}>
          Appliquer ({imp.shifts.filter((s) => s.item_id !== imp.item_id).length} élément(s) décalé(s))
        </button>
      </>}>
      {/* DEP-51 : la modification demandée */}
      <div className="impact-change">
        <div className="small muted">Modification demandée</div>
        <strong>{imp.item_name}</strong> : <span className="muted">{span(imp.old)}</span>
        <span className="arrow">⟹</span><strong>{span(imp.new)}</strong>
        {shifted.has(imp.item_id) && <div className="small muted">Ses dates sont recalées après ses prédécesseurs (nouvelle dépendance).</div>}
      </div>

      {/* DEP-54 : impact sur la durée du projet */}
      <div className={`impact-end ${overrun ? "bad" : endDelta > 0 ? "warn" : "ok"}`}>
        {endDelta === 0 ? (
          <div className="impact-end-main">✓ Pas d'impact sur la fin du projet</div>
        ) : (
          <div className="impact-end-main">
            Fin du planning : {formatDate(before)} → <strong>{formatDate(after)}</strong>{" "}
            <span className="impact-delta">{signed(endDelta)}</span>
          </div>
        )}
        {imp.project_end_date && overrun > 0 && (
          <div>
            ⚠ Dépasse la <strong>fin prévue du projet</strong> ({formatDate(imp.project_end_date)}) de{" "}
            <strong>{overrun} jour{overrun > 1 ? "s" : ""}</strong>{wasOverrun ? " (déjà dépassée avant cette modification)" : ""}.
          </div>
        )}
        {imp.project_end_date && !overrun && (
          <div className="small">Fin prévue du projet : {formatDate(imp.project_end_date)} — respectée.</div>
        )}
        {milestones.length > 0 && (
          <div className="small">◆ {milestones.length} jalon{milestones.length > 1 ? "s" : ""} décalé{milestones.length > 1 ? "s" : ""}</div>
        )}
      </div>

      {/* DEP-52 : éléments décalés, jalons en premier ; UI-06 : défile latéralement sur téléphone */}
      <div className="table-wrap impact-list">
      <table className="list">
        <thead><tr><th>Élément décalé</th><th>Avant</th><th>Après</th><th>Décalage</th></tr></thead>
        <tbody>
          {imp.shifts.map((s) => (
            <tr key={s.item_id} className={s.is_milestone ? "milestone-row" : ""}>
              <td>{s.is_milestone && <span className="milestone">◆ </span>}{s.name}{s.item_id === imp.item_id ? " (élément modifié)" : ""}</td>
              <td className="muted">{span(s.old)}</td>
              <td><strong>{span(s.new)}</strong></td>
              <td className="impact-delta">{signed(s.delta_days)}</td>
            </tr>
          ))}
        </tbody>
      </table>
      </div>

      {/* DEP-53 : chronologie globale du projet */}
      {scale && (
        <div className="impact-timeline">
          <div className="small muted" style={{ marginBottom: 6 }}>
            Chronologie du projet — en grisé : position actuelle ; en couleur : après la modification.
          </div>
          <div className="gp-scroll">
            <div className="gp-grid" style={{ gridTemplateColumns: `${LABEL_W}px ${scale.days * scale.dayW}px` }}>
              <div className="gp-corner" />
              <ScaleHeader scale={scale} />
              <div className="gp-labels">
                {rows.map((r) => {
                  const changed = r.item.id === imp.item_id || shifted.has(r.item.id);
                  return (
                    <div key={r.item.id} className={`gp-row small${r.item.id === imp.item_id ? " edited" : changed ? " shifted" : ""}`}
                      style={{ height: ROW_H }} title={r.item.name}>
                      {r.item.is_milestone && <span className="milestone">◆</span>}
                      <span className="ellipsis">{r.item.name}</span>
                    </div>
                  );
                })}
              </div>
              <div className="gp-canvas" style={{ height }}>
                <Markers scale={scale} height={height} lines={[
                  ...(imp.project_end_date ? [{ iso: imp.project_end_date, color: "var(--danger)", label: "Fin prévue du projet" }] : []),
                  ...(after && endDelta ? [{ iso: after, color: METEO.amber, label: "Nouvelle fin du planning", dashed: true }] : []),
                ]} />
                {rows.map((r, idx) => {
                  const changed = r.item.id === imp.item_id || shifted.has(r.item.id);
                  const color = r.item.id === imp.item_id ? "var(--primary)" : groupColor.get(r.item.group_id);
                  const bar = (t: Timeline, ghost: boolean) => r.item.is_milestone
                    ? <div className={`gp-milestone small${ghost ? " ghost" : changed ? " highlight" : ""}`}
                        style={{ left: xOf(scale, t.end) + scale.dayW / 2 - 6, top: idx * ROW_H + 7 }} />
                    : <div className={`gp-bar thin${ghost ? " ghost" : ""}${!ghost && changed ? " highlight" : ""}`}
                        style={{ left: xOf(scale, t.start), width: widthOf(scale, t), top: idx * ROW_H + 7, background: ghost ? undefined : color }} />;
                  return (
                    <div key={r.item.id}>
                      {changed && r.old && bar(r.old, true)}
                      {r.next && bar(r.next, false)}
                    </div>
                  );
                })}
              </div>
            </div>
          </div>
        </div>
      )}
    </Modal>
  );
}
