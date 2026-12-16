import { foncee, pale } from "../../palette";
import { useState } from "react";
import { daysBetween, formatDate, formatDays, todayIso, type Board, type Column, type Item, type Timeline } from "../../api";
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

/** PORT-11, DEP-05 : non terminé, avec une date dépassée (colonne date ou fin de chronologie). */
export function isOverdue(board: Board, item: Item, today = todayIso()): boolean {
  if (isDone(board, item)) return false;
  return board.columns.some((c) => {
    const v = item.values[String(c.id)];
    const end = c.type === "date" ? v : c.type === "timeline" ? (v as Timeline | null)?.end : null;
    return typeof end === "string" && end < today;
  });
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
        <div className={`cell status${readOnly ? " readonly" : ""}`} onClick={open}>
          {label && <StatusBadge color={label.color} label={label.label} />}
        </div>
        {editing && (
          <Popover onClose={close} style={{ top: 40, left: "50%", transform: "translateX(-50%)" }}>
            {statusLabels(column).map((l) => (
              <button key={l.id} className="opt label-opt" onClick={() => { close(); onChange(l.id); }}>
                <StatusBadge color={l.color} label={l.label || " "} />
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
    : <>{formatDate(value.start)} → {formatDate(value.end)}<span className="duration">{days} j</span></>;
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

/** DEP-42 : groupe de l'élément, puis groupes précédents (N-1, N-2…), puis groupes suivants. */
export function dependencyGroups(board: Board, item: Item, query: string) {
  const groups = [...board.groups].sort((a, b) => a.position - b.position);
  const here = Math.max(0, groups.findIndex((g) => g.id === item.group_id));
  const ordered = [groups[here], ...groups.slice(0, here).reverse(), ...groups.slice(here + 1)].filter(Boolean);
  const q = query.trim().toLowerCase();
  return ordered
    .map((g) => ({
      group: g,
      items: board.items
        .filter((i) => i.group_id === g.id && i.parent_id == null && i.id !== item.id && i.name.toLowerCase().includes(q))
        .sort((a, b) => a.position - b.position),
    }))
    .filter((g) => g.items.length > 0);
}

/** Met en évidence le texte recherché dans le nom (DEP-42). */
function Highlight({ text, query }: { text: string; query: string }) {
  const q = query.trim();
  const at = q ? text.toLowerCase().indexOf(q.toLowerCase()) : -1;
  if (at < 0) return <>{text}</>;
  return <>{text.slice(0, at)}<mark>{text.slice(at, at + q.length)}</mark>{text.slice(at + q.length)}</>;
}

/** DEP-20, DEP-41 à DEP-43 : choix des éléments dont celui-ci dépend. */
function DependencyCell({ board, item, value, readOnly, onChange }: {
  board: Board; item: Item; value: number[]; readOnly: boolean; onChange: (v: unknown) => void;
}) {
  const [editing, setEditing] = useState(false);
  const [query, setQuery] = useState("");
  const [selected, setSelected] = useState<number[]>(value);
  const [active, setActive] = useState<number | null>(null);
  const names = new Map(board.items.map((i) => [i.id, i]));
  const sections = editing ? dependencyGroups(board, item, query) : [];
  const flat = sections.flatMap((s) => s.items.map((i) => i.id));
  const toggle = (id: number) => setSelected((sel) => (sel.includes(id) ? sel.filter((x) => x !== id) : [...sel, id]));
  const close = () => setEditing(false);
  const save = () => {
    setEditing(false);
    const same = selected.length === value.length && selected.every((x) => value.includes(x));
    if (!same) onChange(selected.length ? selected : null);
  };
  const move = (step: number) => {
    if (!flat.length) return;
    const at = active == null ? -1 : flat.indexOf(active);
    const next = flat[(at + step + flat.length) % flat.length];
    setActive(next);
    document.getElementById(`dep-opt-${item.id}-${next}`)?.scrollIntoView({ block: "nearest" });
  };
  const onKey = (e: React.KeyboardEvent) => {
    if (e.key === "ArrowDown") { e.preventDefault(); move(1); }
    else if (e.key === "ArrowUp") { e.preventDefault(); move(-1); }
    else if (e.key === "Enter") { e.preventDefault(); if (active != null) toggle(active); }
    else if (e.key === "Escape") { e.preventDefault(); close(); }
  };
  return (
    <div className="cell-wrap">
      <div className={`cell deps${readOnly ? " readonly" : ""}`} onClick={() => {
        if (!readOnly) { setSelected(value); setQuery(""); setActive(null); setEditing(true); }
      }}>
        {value.map((id) => {
          const target = names.get(id);
          return target ? <span key={id} className="chip" title={target.name}>{target.is_milestone ? "◆ " : ""}{target.name}</span> : null;
        })}
      </div>
      {editing && (
        <Popover onClose={close} className="dep-popover" style={{ top: 40, right: 0, width: 320 }}>
          <input autoFocus placeholder="Rechercher un élément" value={query}
            onChange={(e) => { setQuery(e.target.value); setActive(null); }} onKeyDown={onKey} />
          <div className="dep-list" role="listbox" aria-multiselectable="true" onMouseLeave={() => setActive(null)}>
            {sections.map(({ group, items }) => (
              <div key={group.id}>
                <div className="dep-group" style={{ borderLeftColor: group.color, color: group.color }}>
                  {group.title}{group.id === item.group_id ? " · groupe actuel" : ""}
                </div>
                {items.map((c) => {
                  const isSel = selected.includes(c.id);
                  return (
                    <div key={c.id} id={`dep-opt-${item.id}-${c.id}`} role="option" aria-selected={isSel}
                      className={`dep-opt${isSel ? " selected" : ""}${active === c.id ? " active" : ""}`}
                      onMouseEnter={() => setActive(c.id)} onClick={() => toggle(c.id)}>
                      <span className="dep-name">{c.is_milestone ? "◆ " : ""}<Highlight text={c.name} query={query} /></span>
                      {isSel && <span className="dep-check">✓</span>}
                    </div>
                  );
                })}
              </div>
            ))}
            {!sections.length && <div className="small muted" style={{ padding: 8 }}>Aucun élément</div>}
          </div>
          <p className="small muted" style={{ margin: "6px 2px" }}>
            {selected.length === 0 ? "Aucun élément sélectionné" : selected.length === 1 ? "1 élément sélectionné" : `${selected.length} éléments sélectionnés`}
            {" "}· doivent être finis avant que « {item.name} » commence.
          </p>
          <div className="row" style={{ justifyContent: "flex-end" }}>
            <button onClick={close}>Annuler</button>
            <button className="primary" onClick={save}>Valider</button>
          </div>
        </Popover>
      )}
    </div>
  );
}

/** UI-32 : statut en badge — fond pâle, point et texte dans la couleur de l'étiquette. */
export function StatusBadge({ color, label }: { color: string; label: string }) {
  return (
    <span className="status-badge" style={{ background: pale(color), color: foncee(color), "--c": color } as React.CSSProperties}>
      {label}
    </span>
  );
}
