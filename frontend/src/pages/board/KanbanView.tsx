import { foncee, pale, SANS_STATUT } from "../../palette";
import { DndContext, PointerSensor, useDraggable, useDroppable, useSensor, useSensors, type DragEndEvent } from "@dnd-kit/core";
import { formatDate, todayIso, type Board, type Item } from "../../api";
import { Avatar } from "../../components/ui";
import { isDone, statusLabels } from "./cells";
import type { BoardActions } from "./actions";

const NONE = "__none__";

/** UI-40 à UI-42 : une colonne par étiquette de la première colonne statut. */
export default function KanbanView({ board, items, actions, readOnly }: {
  board: Board; items: Item[]; actions: BoardActions; readOnly: boolean;
}) {
  const statusCol = board.columns.find((c) => c.type === "status");
  const sensors = useSensors(useSensor(PointerSensor, { activationConstraint: { distance: 5 } }));
  if (!statusCol) return <div className="empty">Ajoutez une colonne de type « Statut » pour utiliser le Kanban.</div>;

  const key = String(statusCol.id);
  const lanes = [...statusLabels(statusCol).map((l) => ({ id: l.id, label: l.label, color: l.color })),
    { id: NONE, label: "Sans statut", color: SANS_STATUT }];
  const laneOf = (item: Item) => {
    const v = item.values[key];
    return lanes.some((l) => l.id === v) ? (v as string) : NONE;
  };

  function onDragEnd(e: DragEndEvent) {
    if (!e.over) return;
    const item = items.find((i) => i.id === e.active.id);
    const lane = String(e.over.id);
    if (!item || laneOf(item) === lane) return;
    actions.setValue(item, statusCol!.id, lane === NONE ? null : lane);
  }

  return (
    <DndContext sensors={sensors} onDragEnd={onDragEnd}>
      <div className="kanban">
        {lanes.map((lane) => {
          const laneItems = items.filter((i) => laneOf(i) === lane.id);
          return (
            <Lane key={lane.id} id={lane.id}>
              <div className="kanban-col-head" style={{ background: pale(lane.color), color: foncee(lane.color), borderTopColor: lane.color }}>
                <span>{lane.label}</span><span>{laneItems.length}</span>
              </div>
              {laneItems.map((item) => (
                <Card key={item.id} board={board} item={item} disabled={readOnly} />
              ))}
            </Lane>
          );
        })}
      </div>
    </DndContext>
  );
}

function Lane({ id, children }: { id: string; children: React.ReactNode }) {
  const { setNodeRef, isOver } = useDroppable({ id });
  return <div ref={setNodeRef} className={`kanban-col${isOver ? " over" : ""}`}>{children}</div>;
}

function Card({ board, item, disabled }: { board: Board; item: Item; disabled: boolean }) {
  const { attributes, listeners, setNodeRef, transform, isDragging } = useDraggable({ id: item.id, disabled });
  const group = board.groups.find((g) => g.id === item.group_id);
  const personCol = board.columns.find((c) => c.type === "person");
  const dateCol = board.columns.find((c) => c.type === "date");
  const tlCol = board.columns.find((c) => c.type === "timeline");
  const person = personCol ? board.members.find((m) => m.id === item.values[String(personCol.id)]) : undefined;
  const due = tlCol
    ? (item.values[String(tlCol.id)] as { end?: string } | undefined)?.end
    : dateCol ? (item.values[String(dateCol.id)] as string | undefined) : undefined;
  const subs = board.items.filter((i) => i.parent_id === item.id);  // SUB-23
  const subsDone = subs.filter((i) => isDone(board, i)).length;
  const late = !!due && due < todayIso() && !isDone(board, item);
  return (
    <div ref={setNodeRef} {...listeners} {...attributes}
      className={`kanban-card${isDragging ? " dragging" : ""}`}
      style={{ transform: transform ? `translate(${transform.x}px, ${transform.y}px)` : undefined, cursor: disabled ? "default" : undefined, zIndex: isDragging ? 10 : undefined, position: "relative" }}>
      <div>{item.is_milestone && <span className="milestone">◆ </span>}{item.name}</div>
      <div className="meta">
        <span className="row" style={{ gap: 4 }}>
          {group && <span className="dot" style={{ background: group.color, width: 8, height: 8 }} />}
          {group?.title}
        </span>
        <span className="row" style={{ gap: 6 }}>
          {subs.length > 0 && <span className="sub-count" title="Sous-éléments terminés / total">{subsDone}/{subs.length}</span>}
          {due && <span style={late ? { color: "var(--danger)", fontWeight: 600 } : undefined}>{formatDate(due)}</span>}
          {person && <Avatar user={person} />}
        </span>
      </div>
    </div>
  );
}
