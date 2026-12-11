// Règles de calcul côté interface : charge (spec 012) et planning (spec 013)
import type { Board, Column, Item, Timeline } from "../../api";

export const timelineColumn = (b: Board) => b.columns.find((c) => c.type === "timeline");
export const dependencyColumn = (b: Board) => b.columns.find((c) => c.type === "dependency");
export const isLoadColumn = (c: Column) => c.type === "number" && !!c.settings.role;

export function childrenOf(b: Board): Map<number, Item[]> {
  const map = new Map<number, Item[]>();
  for (const i of b.items) {
    if (i.parent_id != null) map.set(i.parent_id, [...(map.get(i.parent_id) ?? []), i]);
  }
  for (const list of map.values()) list.sort((a, c) => a.position - c.position);
  return map;
}

/** CHG-10 : une tâche avec sous-éléments vaut la somme de leurs charges. */
export function itemLoad(item: Item, column: Column, children: Item[]): number {
  const key = String(column.id);
  if (children.length) return children.reduce((s, c) => s + Number(c.values[key] ?? 0), 0);
  return Number(item.values[key] ?? 0);
}

export function timelineOf(item: Item, b: Board): Timeline | null {
  const col = timelineColumn(b);
  const v = col ? item.values[String(col.id)] : null;
  return v && typeof v === "object" ? (v as Timeline) : null;
}
