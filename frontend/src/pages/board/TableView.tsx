import { useState } from "react";
import { Fragment } from "react";
import { COLUMN_TYPE_LABEL, formatDays, type Board, type Column, type ColumnType, type Group, type Item, type StatusLabel } from "../../api";
import { EditableText } from "../../components/Editable";
import { Modal, Popover } from "../../components/ui";
import { Cell, isDone } from "./cells";
import type { BoardActions } from "./actions";
import { childrenOf, isLoadColumn, itemLoad } from "./planning";

const GROUP_COLORS = ["#579bfc", "#a25ddc", "#00c875", "#fdab3d", "#e2445c", "#037f4c", "#ff7575", "#66ccff"];

export default function TableView({ board, items, actions, readOnly, forceOpen }: {
  board: Board; items: Item[]; actions: BoardActions; readOnly: boolean; forceOpen: Set<number>;
}) {
  const [dialog, setDialog] = useState<React.ReactNode>(null);
  const [open, setOpen] = useState<Set<number>>(new Set());
  const toggle = (id: number, value?: boolean) => setOpen((prev) => {
    const next = new Set(prev);
    if (value ?? !next.has(id)) next.add(id); else next.delete(id);
    return next;
  });
  const children = childrenOf(board);
  return (
    <div className="board-scroll">
      {board.groups.map((g) => (
        <GroupTable key={g.id} board={board} group={g} items={items.filter((i) => i.group_id === g.id)}
          actions={actions} readOnly={readOnly} openDialog={setDialog} closeDialog={() => setDialog(null)}
          childMap={children} isOpen={(id) => open.has(id) || forceOpen.has(id)} toggle={toggle} />
      ))}
      {!readOnly && (
        <button onClick={() => actions.addGroup(GROUP_COLORS[board.groups.length % GROUP_COLORS.length]!)}>＋ Ajouter un groupe</button>
      )}
      {dialog}
    </div>
  );
}

function GroupTable({ board, group, items, actions, readOnly, openDialog, closeDialog, childMap, isOpen, toggle }: {
  board: Board; group: Group; items: Item[]; actions: BoardActions; readOnly: boolean;
  openDialog: (n: React.ReactNode) => void; closeDialog: () => void;
  childMap: Map<number, Item[]>; isOpen: (id: number) => boolean; toggle: (id: number, value?: boolean) => void;
}) {
  const tasks = items.filter((i) => i.parent_id == null);
  const shown = new Set(items.map((i) => i.id));
  const loadCols = board.columns.filter(isLoadColumn);
  const [collapsed, setCollapsed] = useState(false);
  const [menu, setMenu] = useState(false);
  const [newName, setNewName] = useState("");
  const [addCol, setAddCol] = useState(false);

  return (
    <div className="group">
      <div className="group-title" style={{ color: group.color }}>
        <span className="caret" onClick={() => setCollapsed(!collapsed)}>{collapsed ? "▸" : "▾"}</span>
        <EditableText value={group.title} disabled={readOnly} onSave={(title) => actions.updateGroup(group.id, { title })} />
        <span className="group-count">{tasks.length} élément{tasks.length > 1 ? "s" : ""}</span>
        {!readOnly && <button className="ghost" onClick={() => setMenu(true)} title="Options du groupe">⋯</button>}
        {menu && (
          <Popover onClose={() => setMenu(false)} style={{ top: 30, left: 0, color: "var(--text)", fontWeight: "normal", fontSize: 14, width: 236 }}>
            <div className="menu-label">Couleur du groupe</div>
            <div className="swatches">
              {GROUP_COLORS.map((c) => (
                <button key={c} className={`swatch${c === group.color ? " current" : ""}`} style={{ background: c, "--swatch": c } as React.CSSProperties}
                  title={c === group.color ? "Couleur actuelle" : "Choisir cette couleur"} aria-label="Couleur du groupe"
                  onClick={() => { setMenu(false); if (c !== group.color) actions.updateGroup(group.id, { color: c }); }}>
                  {c === group.color ? "✓" : ""}
                </button>
              ))}
            </div>
            <div className="menu-sep" />
            <button className="opt danger" onClick={() => {
              setMenu(false);
              if (confirm(`Supprimer le groupe « ${group.title} » et ses ${items.length} élément(s) ?`)) actions.deleteGroup(group.id);
            }}>🗑 Supprimer le groupe</button>
          </Popover>
        )}
      </div>
      {!collapsed && (
        <table className="grid">
          <thead>
            <tr>
              <th className="color-bar" style={{ background: group.color }} />
              <th className="name-col">Élément</th>
              {board.columns.map((c) => (
                <th key={c.id} style={{ minWidth: c.width }}>
                  <ColumnHeader column={c} actions={actions} readOnly={readOnly} openDialog={openDialog} closeDialog={closeDialog} />
                </th>
              ))}
              {!readOnly && (
                <th style={{ width: 44, position: "relative" }}>
                  <button className="ghost" title="Ajouter une colonne" onClick={() => setAddCol(true)}>＋</button>
                  {addCol && <AddColumn onClose={() => setAddCol(false)} onAdd={actions.addColumn} />}
                </th>
              )}
            </tr>
          </thead>
          <tbody>
            {tasks.map((item) => {
              const subs = childMap.get(item.id) ?? [];
              const expanded = isOpen(item.id);
              return (
                <Fragment key={item.id}>
                  <tr>
                    <td className="color-bar" style={{ background: group.color }} />
                    <td className="name-col">
                      <ItemName board={board} item={item} actions={actions} readOnly={readOnly} subs={subs}
                        expanded={expanded} onToggle={() => toggle(item.id)} onAddSub={() => toggle(item.id, true)} />
                    </td>
                    {board.columns.map((c) => (
                      <td key={c.id}>
                        <Cell board={board} column={c} item={item} readOnly={readOnly} subItems={subs}
                          onChange={(v) => actions.setValue(item, c.id, v)} />
                      </td>
                    ))}
                    {!readOnly && <td />}
                  </tr>
                  {expanded && (
                    <SubRows board={board} group={group} parent={item} subs={subs.filter((x) => shown.has(x.id))}
                      actions={actions} readOnly={readOnly} />
                  )}
                </Fragment>
              );
            })}
            {!readOnly && (
              <tr className="add-row">
                <td className="color-bar" style={{ background: group.color, opacity: 0.5 }} />
                <td className="name-col" style={{ padding: 0 }}>
                  <input placeholder="＋ Ajouter un élément" value={newName} onChange={(e) => setNewName(e.target.value)}
                    onKeyDown={(e) => {
                      if (e.key === "Enter" && newName.trim()) { actions.addItem(group.id, newName.trim()); setNewName(""); }
                    }} />
                </td>
                <td colSpan={board.columns.length + 1} />
              </tr>
            )}
            {loadCols.length > 0 && (
              <tr className="group-footer">
                <td className="color-bar" style={{ background: "transparent" }} />
                <td className="name-col small muted">Total du groupe</td>
                {board.columns.map((c) => (
                  <td key={c.id} className="small">
                    {isLoadColumn(c) ? <strong>{formatDays(tasks.filter((t) => !t.is_milestone)
                      .reduce((sum, t) => sum + itemLoad(t, c, childMap.get(t.id) ?? []), 0))}</strong> : null}
                  </td>
                ))}
                {!readOnly && <td />}
              </tr>
            )}
          </tbody>
        </table>
      )}
    </div>
  );
}

function ItemName({ board, item, actions, readOnly, subs, expanded, onToggle, onAddSub }: {
  board: Board; item: Item; actions: BoardActions; readOnly: boolean; subs: Item[];
  expanded: boolean; onToggle: () => void; onAddSub: () => void;
}) {
  const [menu, setMenu] = useState(false);
  const done = subs.filter((x) => isDone(board, x)).length;
  return (
    <div className="item-name" style={{ position: "relative" }}>
      <button className={`ghost sub-toggle${subs.length ? "" : " empty"}`} onClick={onToggle}
        title={expanded ? "Replier les sous-éléments" : "Déplier les sous-éléments"}>{expanded ? "▾" : "▸"}</button>
      {item.is_milestone && <span className="milestone" title="Jalon">◆</span>}
      <EditableText value={item.name} disabled={readOnly} onSave={(name) => actions.updateItem(item.id, { name })} />
      {subs.length > 0 && (
        <span className="sub-count" onClick={onToggle} title="Sous-éléments terminés / total">{done}/{subs.length}</span>
      )}
      {!readOnly && <button className="item-menu" onClick={() => setMenu(true)} title="Options">⋯</button>}
      {menu && (
        <Popover onClose={() => setMenu(false)} style={{ top: 34, right: 0 }}>
          {!item.is_milestone && (
            <button className="opt" onClick={() => { setMenu(false); onAddSub(); }}>＋ Ajouter un sous-élément</button>
          )}
          {!subs.length && (
            <button className="opt" onClick={() => { setMenu(false); actions.updateItem(item.id, { is_milestone: !item.is_milestone }); }}>
              {item.is_milestone ? "Ne plus être un jalon" : "◆ Marquer comme jalon"}
            </button>
          )}
          <div className="small muted" style={{ padding: "4px 10px" }}>Déplacer vers</div>
          {board.groups.filter((g) => g.id !== item.group_id).map((g) => (
            <button key={g.id} className="opt" onClick={() => { setMenu(false); actions.updateItem(item.id, { group_id: g.id }); }}>
              <span className="dot" style={{ background: g.color, width: 10, height: 10, marginRight: 6 }} />{g.title}
            </button>
          ))}
          <button className="opt danger" onClick={() => {
            setMenu(false);
            if (!subs.length || confirm(`Supprimer « ${item.name} » et ses ${subs.length} sous-élément(s) ?`)) actions.deleteItem(item.id);
          }}>Supprimer l'élément</button>
        </Popover>
      )}
    </div>
  );
}

/** SUB-21 : sous-éléments en retrait, mêmes cellules, ligne d'ajout. */
function SubRows({ board, group, parent, subs, actions, readOnly }: {
  board: Board; group: Group; parent: Item; subs: Item[]; actions: BoardActions; readOnly: boolean;
}) {
  const [name, setName] = useState("");
  return (
    <>
      {subs.map((sub) => (
        <tr key={sub.id} className="sub-row">
          <td className="color-bar" style={{ background: group.color, opacity: 0.4 }} />
          <td className="name-col">
            <SubName item={sub} actions={actions} readOnly={readOnly} />
          </td>
          {board.columns.map((c) => (
            <td key={c.id}>
              <Cell board={board} column={c} item={sub} readOnly={readOnly} onChange={(v) => actions.setValue(sub, c.id, v)} />
            </td>
          ))}
          {!readOnly && <td />}
        </tr>
      ))}
      {!readOnly && (
        <tr className="add-row sub-row">
          <td className="color-bar" style={{ background: group.color, opacity: 0.25 }} />
          <td className="name-col" style={{ padding: 0 }}>
            <input className="sub-input" placeholder="＋ Ajouter un sous-élément" value={name} autoFocus={!subs.length}
              onChange={(e) => setName(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter" && name.trim()) { actions.addSubItem(parent, name.trim()); setName(""); }
              }} />
          </td>
          <td colSpan={board.columns.length + 1} />
        </tr>
      )}
    </>
  );
}

function SubName({ item, actions, readOnly }: { item: Item; actions: BoardActions; readOnly: boolean }) {
  const [menu, setMenu] = useState(false);
  return (
    <div className="item-name sub" style={{ position: "relative" }}>
      <span className="sub-mark">↳</span>
      <EditableText value={item.name} disabled={readOnly} onSave={(name) => actions.updateItem(item.id, { name })} />
      {!readOnly && <button className="item-menu" onClick={() => setMenu(true)} title="Options">⋯</button>}
      {menu && (
        <Popover onClose={() => setMenu(false)} style={{ top: 34, right: 0 }}>
          <button className="opt danger" onClick={() => { setMenu(false); actions.deleteItem(item.id); }}>Supprimer le sous-élément</button>
        </Popover>
      )}
    </div>
  );
}

function ColumnHeader({ column, actions, readOnly, openDialog, closeDialog }: {
  column: Column; actions: BoardActions; readOnly: boolean;
  openDialog: (n: React.ReactNode) => void; closeDialog: () => void;
}) {
  const [menu, setMenu] = useState(false);
  return (
    <div className="col-head">
      <EditableText value={column.title} disabled={readOnly} onSave={(title) => actions.updateColumn(column.id, { title })} />
      {!readOnly && <button className="col-menu" onClick={() => setMenu(true)} title="Options de la colonne">▾</button>}
      {menu && (
        <Popover onClose={() => setMenu(false)} style={{ top: 36, right: 0, color: "var(--text)" }}>
          {column.type === "status" && (
            <button className="opt" onClick={() => {
              setMenu(false);
              openDialog(<LabelsDialog column={column} onClose={closeDialog}
                onSave={(labels) => { actions.updateColumn(column.id, { labels }); closeDialog(); }} />);
            }}>Modifier les étiquettes</button>
          )}
          {isLoadColumn(column) ? (
            <div className="small muted" style={{ padding: "6px 10px", maxWidth: 220 }}>
              Colonne de charge (jours-homme) : elle ne peut pas être supprimée.
            </div>
          ) : (
            <button className="opt danger" onClick={() => {
              setMenu(false);
              if (confirm(`Supprimer la colonne « ${column.title} » et toutes ses valeurs ?`)) actions.deleteColumn(column.id);
            }}>Supprimer la colonne</button>
          )}
        </Popover>
      )}
    </div>
  );
}

function AddColumn({ onClose, onAdd }: { onClose: () => void; onAdd: (title: string, type: ColumnType) => void }) {
  const [title, setTitle] = useState("");
  const [type, setType] = useState<ColumnType>("text");
  return (
    <Popover onClose={onClose} style={{ top: 36, right: 0, width: 240, color: "var(--text)" }}>
      <div className="field">
        <label>Titre</label>
        <input autoFocus value={title} onChange={(e) => setTitle(e.target.value)} />
      </div>
      <div className="field">
        <label>Type</label>
        <select value={type} onChange={(e) => setType(e.target.value as ColumnType)}>
          {(Object.keys(COLUMN_TYPE_LABEL) as ColumnType[]).map((t) => <option key={t} value={t}>{COLUMN_TYPE_LABEL[t]}</option>)}
        </select>
      </div>
      <button className="primary" disabled={!title.trim()} onClick={() => { onAdd(title.trim(), type); onClose(); }}>Ajouter</button>
    </Popover>
  );
}

/** UI-35 / TAB-12 : libellé, couleur et « compte comme terminé ». */
function LabelsDialog({ column, onClose, onSave }: { column: Column; onClose: () => void; onSave: (l: StatusLabel[]) => void }) {
  const [labels, setLabels] = useState<StatusLabel[]>(column.settings.labels ?? []);
  const update = (i: number, patch: Partial<StatusLabel>) => setLabels(labels.map((l, j) => (j === i ? { ...l, ...patch } : l)));
  return (
    <Modal title={`Étiquettes — ${column.title}`} onClose={onClose}
      footer={<><button onClick={onClose}>Annuler</button><button className="primary" onClick={() => onSave(labels)}>Enregistrer</button></>}>
      {labels.map((l, i) => (
        <div key={l.id} className="row" style={{ marginBottom: 8 }}>
          <input type="color" value={l.color} onChange={(e) => update(i, { color: e.target.value })} style={{ width: 44, padding: 2 }} />
          <input value={l.label} onChange={(e) => update(i, { label: e.target.value })} />
          <label className="row small" style={{ margin: 0, whiteSpace: "nowrap" }}>
            <input type="checkbox" style={{ width: "auto" }} checked={!!l.done} onChange={(e) => update(i, { done: e.target.checked })} /> Terminé
          </label>
          <button className="ghost danger" onClick={() => setLabels(labels.filter((_, j) => j !== i))} title="Supprimer">✕</button>
        </div>
      ))}
      <button onClick={() => setLabels([...labels, { id: `l${Date.now().toString(36)}`, label: "Nouvelle étiquette", color: "#579bfc", done: false }])}>
        ＋ Ajouter une étiquette
      </button>
      <p className="small muted">Supprimer une étiquette vide la cellule des éléments qui l'utilisaient. « Terminé » compte dans l'avancement du projet.</p>
    </Modal>
  );
}
