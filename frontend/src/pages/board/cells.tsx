import { useState } from "react";
import { daysBetween, formatDate, formatDays, formatShortDate, todayIso, type Board, type Column, type Item, type Timeline } from "../../api";
import { Avatar, Popover } from "../../components/ui";
import { isLoadColumn, itemLoad } from "./planning";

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
export function Cell({ board, column, item, readOnly, onChange, subItems = [] }: {
  board: Board; column: Column; item: Item; readOnly: boolean; onChange: (value: unknown) => void;
  subItems?: Item[];
}) {
  const [editing, setEditing] = useState(false);
  const raw = item.values[String(column.id)];
  const open = () => !readOnly && setEditing(true);
  const close = () => setEditing(false);

  if (isLoadColumn(column)) {
    if (item.is_milestone) return <div className="cell readonly muted">—</div>;  // DEP-11
    if (subItems.length) {  // CHG-10 : somme des sous-éléments, non modifiable
      return (
        <div className="cell readonly computed" title="Somme des sous-éléments">
          {formatDays(itemLoad(item, column, subItems))}
        </div>
      );
    }
  }

  if (column.type === "timeline") {
    return <TimelineCell board={board} item={item} value={raw as Timeline | undefined} readOnly={readOnly} onChange={onChange} />;
  }

  if (column.type === "dependency") {
    if (item.parent_id != null) return <div className="cell readonly" />;  // DEP-22
    return <DependencyCell board={board} item={item} value={(raw as number[] | undefined) ?? []} readOnly={readOnly} onChange={onChange} />;
  }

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
    const text = raw == null ? "" : isLoadColumn(column) ? formatDays(Number(raw)) : Number(raw).toLocaleString("fr-FR");
    return <div className={`cell${readOnly ? " readonly" : ""}`} onClick={open}>{text}</div>;
  }
  return <div className={`cell${readOnly ? " readonly" : ""}`} style={{ justifyContent: "flex-start" }} onClick={open}>{raw == null ? "" : String(raw)}</div>;
}

/** DEP-01, DEP-10 : début et fin ; un jalon n'a qu'une date. */
function TimelineCell({ board, item, value, readOnly, onChange }: {
  board: Board; item: Item; value: Timeline | undefined; readOnly: boolean; onChange: (v: unknown) => void;
}) {
  const [editing, setEditing] = useState(false);
  const [start, setStart] = useState(value?.start ?? "");
  const [end, setEnd] = useState(value?.end ?? "");
  const late = !!value && value.end < todayIso() && !isDone(board, item);
  const openEditor = () => {
    if (readOnly) return;
    setStart(value?.start ?? ""); setEnd(value?.end ?? ""); setEditing(true);
  };
  const milestone = item.is_milestone;
  const valid = milestone ? !!end : !!start && !!end && start <= end;
  // DEP-01 : toujours début → fin et durée (un jalon n'a qu'une date)
  const days = value ? daysBetween(value.start, value.end) + 1 : 0;
  const label = !value ? (readOnly ? "" : <span className="placeholder">{milestone ? "◆ Date" : "Début → Fin"}</span>) : milestone
    ? `◆ ${formatDate(value.end)}`
    : <>{formatShortDate(value.start)} → {formatShortDate(value.end)}<span className="duration">{days} j</span></>;
  return (
    <div className="cell-wrap">
      <div className={`cell timeline${value ? " filled" : ""}${milestone ? " milestone-cell" : ""}${late ? " late" : ""}${readOnly ? " readonly" : ""}`}
        onClick={openEditor}
        title={value ? `Début ${formatDate(value.start)} → fin ${formatDate(value.end)} (${days} jour${days > 1 ? "s" : ""})` : readOnly ? undefined : "Cliquer pour saisir le début et la fin"}>
        {label}
      </div>
      {editing && (
        <Popover onClose={() => setEditing(false)} style={{ top: 40, left: "50%", transform: "translateX(-50%)", width: 230 }}>
          {!milestone && (
            <div className="field"><label>Début</label>
              <input type="date" autoFocus value={start} onChange={(e) => setStart(e.target.value)} /></div>
          )}
          <div className="field"><label>{milestone ? "Date du jalon" : "Fin"}</label>
            <input type="date" value={end} onChange={(e) => setEnd(e.target.value)} /></div>
          {!milestone && start && end && start > end && <p className="small danger">Le début doit précéder la fin.</p>}
          <div className="row" style={{ justifyContent: "space-between" }}>
            <button className="ghost" onClick={() => { setEditing(false); onChange(null); }}>Effacer</button>
            <button className="primary" disabled={!valid} onClick={() => {
              setEditing(false);
              const next = { start: milestone ? end : start, end };
              if (next.start !== value?.start || next.end !== value?.end) onChange(next);
            }}>Valider</button>
          </div>
        </Popover>
      )}
    </div>
  );
}

/** DEP-20, DEP-41 : liste de recherche des tâches et jalons du projet. */
function DependencyCell({ board, item, value, readOnly, onChange }: {
  board: Board; item: Item; value: number[]; readOnly: boolean; onChange: (v: unknown) => void;
}) {
  const [editing, setEditing] = useState(false);
  const [query, setQuery] = useState("");
  const [selected, setSelected] = useState<number[]>(value);
  const names = new Map(board.items.map((i) => [i.id, i]));
  const candidates = board.items.filter((i) => i.parent_id == null && i.id !== item.id
    && i.name.toLowerCase().includes(query.trim().toLowerCase()));
  return (
    <div className="cell-wrap">
      <div className={`cell deps${readOnly ? " readonly" : ""}`} onClick={() => { if (!readOnly) { setSelected(value); setQuery(""); setEditing(true); } }}>
        {value.map((id) => {
          const target = names.get(id);
          return target ? <span key={id} className="chip" title={target.name}>{target.is_milestone ? "◆ " : ""}{target.name}</span> : null;
        })}
      </div>
      {editing && (
        <Popover onClose={() => setEditing(false)} style={{ top: 40, left: "50%", transform: "translateX(-50%)", width: 280 }}>
          <input autoFocus placeholder="Rechercher un élément" value={query} onChange={(e) => setQuery(e.target.value)} />
          <div style={{ maxHeight: 220, overflowY: "auto", margin: "6px 0" }}>
            {candidates.map((c) => (
              <label key={c.id} className="opt row" style={{ margin: 0 }}>
                <input type="checkbox" style={{ width: "auto" }} checked={selected.includes(c.id)}
                  onChange={(e) => setSelected(e.target.checked ? [...selected, c.id] : selected.filter((x) => x !== c.id))} />
                {c.is_milestone ? "◆ " : ""}{c.name}
              </label>
            ))}
            {!candidates.length && <div className="small muted" style={{ padding: 6 }}>Aucun élément</div>}
          </div>
          <p className="small muted">Doit être fini avant que « {item.name} » commence.</p>
          <div className="row" style={{ justifyContent: "flex-end" }}>
            <button onClick={() => setEditing(false)}>Annuler</button>
            <button className="primary" onClick={() => {
              setEditing(false);
              const same = selected.length === value.length && selected.every((x) => value.includes(x));
              if (!same) onChange(selected.length ? selected : null);
            }}>Valider</button>
          </div>
        </Popover>
      )}
    </div>
  );
}
