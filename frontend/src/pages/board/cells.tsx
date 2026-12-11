import { useState } from "react";
import { formatDate, todayIso, type Board, type Column, type Item } from "../../api";
import { Avatar, Popover } from "../../components/ui";

export function statusLabels(col: Column) {
  return col.settings.labels ?? [];
}

/** L'élément est-il terminé (d'après la première colonne statut) ? */
export function isDone(board: Board, item: Item): boolean {
  const col = board.columns.find((c) => c.type === "status");
  if (!col) return false;
  const label = statusLabels(col).find((l) => l.id === item.values[String(col.id)]);
  return !!label?.done;
}

/** UI-32 : cellule modifiable selon le type de colonne. */
export function Cell({ board, column, item, readOnly, onChange }: {
  board: Board; column: Column; item: Item; readOnly: boolean; onChange: (value: unknown) => void;
}) {
  const [editing, setEditing] = useState(false);
  const raw = item.values[String(column.id)];
  const open = () => !readOnly && setEditing(true);
  const close = () => setEditing(false);

  if (column.type === "status") {
    const label = statusLabels(column).find((l) => l.id === raw);
    return (
      <div className="cell-wrap">
        <div className={`cell status${readOnly ? " readonly" : ""}`} style={{ background: label?.color ?? "#c4c4c4" }} onClick={open}>
          {label?.label ?? ""}
        </div>
        {editing && (
          <Popover onClose={close} style={{ top: 40, left: "50%", transform: "translateX(-50%)" }}>
            {statusLabels(column).map((l) => (
              <button key={l.id} className="opt label-opt" style={{ background: l.color }} onClick={() => { close(); onChange(l.id); }}>
                {l.label || " "}
              </button>
            ))}
            <button className="opt" onClick={() => { close(); onChange(null); }}>Effacer</button>
          </Popover>
        )}
      </div>
    );
  }

  if (column.type === "person") {
    const person = board.members.find((m) => m.id === raw);
    return (
      <div className="cell-wrap">
        <div className={`cell${readOnly ? " readonly" : ""}`} onClick={open}>
          {person ? <Avatar user={person} /> : <span className="muted">—</span>}
        </div>
        {editing && (
          <Popover onClose={close} style={{ top: 40, left: "50%", transform: "translateX(-50%)", maxHeight: 260, overflowY: "auto" }}>
            {board.members.map((m) => (
              <button key={m.id} className="opt row" onClick={() => { close(); onChange(m.id); }}>
                <Avatar user={m} /> {m.name}
              </button>
            ))}
            <button className="opt" onClick={() => { close(); onChange(null); }}>Personne</button>
          </Popover>
        )}
      </div>
    );
  }

  if (editing) {
    const type = column.type === "date" ? "date" : column.type === "number" ? "number" : "text";
    return (
      <input
        autoFocus type={type} defaultValue={raw == null ? "" : String(raw)}
        onBlur={(e) => { close(); commit(e.currentTarget.value); }}
        onKeyDown={(e) => {
          if (e.key === "Enter") { close(); commit(e.currentTarget.value); }
          if (e.key === "Escape") close();
        }}
      />
    );
  }

  function commit(v: string) {
    const current = raw == null ? "" : String(raw);
    if (v === current) return;
    if (v === "") return onChange(null);
    onChange(column.type === "number" ? Number(v) : v);
  }

  if (column.type === "date") {
    const late = typeof raw === "string" && raw < todayIso() && !isDone(board, item);
    return <div className={`cell${late ? " late" : ""}${readOnly ? " readonly" : ""}`} onClick={open}>{formatDate(raw as string)}</div>;
  }
  if (column.type === "number") {
    return <div className={`cell${readOnly ? " readonly" : ""}`} onClick={open}>{raw == null ? "" : Number(raw).toLocaleString("fr-FR")}</div>;
  }
  return <div className={`cell${readOnly ? " readonly" : ""}`} style={{ justifyContent: "flex-start" }} onClick={open}>{raw == null ? "" : String(raw)}</div>;
}
