// Spec 014 : réordonner colonnes et groupes (glisser-déposer et menus).
import { useCallback, useEffect, useRef, useState } from "react";

export interface Positioned { id: number; position: number }

/** Nouvel ordre d'une liste quand `id` est déplacé à l'indice `toIndex` (indice dans la liste sans lui).
 *  Renvoie la liste réordonnée et les positions à enregistrer ; null si rien ne change.
 *  La nouvelle position est le milieu de ses voisins ; si la précision ne le permet plus,
 *  toute la liste est renumérotée 1, 2, 3… */
export function planMove<T extends Positioned>(list: T[], id: number, toIndex: number):
  { list: T[]; updates: Positioned[] } | null {
  const from = list.findIndex((x) => x.id === id);
  if (from < 0) return null;
  const rest = list.filter((x) => x.id !== id);
  const to = Math.max(0, Math.min(toIndex, rest.length));
  if (to === from) return null;
  const prev = rest[to - 1]?.position;
  const next = rest[to]?.position;
  let position: number;
  if (prev == null && next == null) return null;
  else if (prev == null) position = next! - 1;
  else if (next == null) position = prev + 1;
  else position = (prev + next) / 2;
  const moved = { ...list[from]!, position };
  const ordered = [...rest.slice(0, to), moved, ...rest.slice(to)];
  if ((prev != null && position <= prev) || (next != null && position >= next)) {
    const renumbered = ordered.map((x, i) => ({ ...x, position: i + 1 }));
    return { list: renumbered, updates: renumbered.map((x) => ({ id: x.id, position: x.position })) };
  }
  return { list: ordered, updates: [{ id, position }] };
}

// ─── Glisser-déposer au pointeur ─────────────────────────────────────────

export type DragKind = "column" | "group";

export interface DragState {
  kind: DragKind;
  id: number;
  label: string;
  color: string;
  x: number;
  y: number;
  /** Indice d'insertion dans la liste sans l'élément déplacé ; null = pas de dépose possible (ORD-04, ORD-06). */
  to: number | null;
  /** Indicateur de dépose, en coordonnées de la fenêtre (ORD-12, ORD-22). */
  bar: { left: number; top: number; width: number; height: number } | null;
}

interface Session {
  kind: DragKind;
  id: number;
  label: string;
  color: string;
  ids: number[];
  startX: number;
  startY: number;
  threshold: number;
  started: boolean;
  table: HTMLElement | null;
  x: number;
  y: number;
}

const EDGE = 48;   // zone de défilement automatique (px)
const STEP = 14;   // pas de défilement par image

/** Gère un glisser en cours : seuil de démarrage, indicateur, défilement automatique, Échap.
 *  `container` est la zone du tableau (`.board-scroll`). */
export function useReorderDrag(container: React.RefObject<HTMLElement | null>,
  onDrop: (kind: DragKind, id: number, to: number) => void) {
  const [drag, setDrag] = useState<DragState | null>(null);
  const session = useRef<Session | null>(null);
  const frame = useRef<number>(0);
  const dropRef = useRef(onDrop);
  dropRef.current = onDrop;
  // Écouteurs à identité stable (pour pouvoir les retirer), qui appellent la dernière version des fonctions.
  const latest = useRef<{ move: (e: PointerEvent) => void; end: (commit: boolean) => void; key: (e: KeyboardEvent) => void }>(null!);
  const [stable] = useState(() => ({
    move: (e: PointerEvent) => latest.current.move(e),
    up: () => latest.current.end(true),
    key: (e: KeyboardEvent) => latest.current.key(e),
  }));

  /** Calcule l'emplacement de dépose sous le pointeur. */
  const compute = useCallback((s: Session): Pick<DragState, "to" | "bar"> => {
    const box = container.current?.getBoundingClientRect();
    if (!box || s.x < box.left || s.x > box.right || s.y < box.top - 8 || s.y > box.bottom + 8) {
      return { to: null, bar: null }; // ORD-06 : hors de la zone de dépose
    }
    const from = s.ids.indexOf(s.id);
    if (s.kind === "column") {
      const table = s.table;
      const thead = table?.querySelector("thead");
      if (!table || !thead) return { to: null, bar: null };
      const rects = s.ids.map((id) => table.querySelector(`th[data-col-id="${id}"]`)?.getBoundingClientRect());
      if (rects.some((r) => !r)) return { to: null, bar: null };
      const rs = rects as DOMRect[];
      const index = rs.filter((r) => r.left + r.width / 2 < s.x).length;
      if (index === from || index === from + 1) return { to: null, bar: null }; // ORD-04 : même place
      const head = thead.getBoundingClientRect();
      const x = index < rs.length ? rs[index]!.left : rs[rs.length - 1]!.right;
      return { to: index > from ? index - 1 : index, bar: { left: x - 2, top: head.top, width: 4, height: head.height } };
    }
    const root = container.current!;
    const rs = s.ids.map((id) => root.querySelector(`[data-group-id="${id}"]`)?.getBoundingClientRect());
    if (rs.some((r) => !r)) return { to: null, bar: null };
    const rects = rs as DOMRect[];
    const index = rects.filter((r) => r.top + r.height / 2 < s.y).length;
    if (index === from || index === from + 1) return { to: null, bar: null };
    let y: number;
    if (index === 0) y = rects[0]!.top - 6;
    else if (index === rects.length) y = rects[rects.length - 1]!.bottom + 4;
    else y = (rects[index - 1]!.bottom + rects[index]!.top) / 2;
    return { to: index > from ? index - 1 : index, bar: { left: box.left, top: y - 2, width: box.width, height: 4 } };
  }, [container]);

  const refresh = useCallback(() => {
    const s = session.current;
    if (!s?.started) return;
    setDrag({ kind: s.kind, id: s.id, label: s.label, color: s.color, x: s.x, y: s.y, ...compute(s) });
  }, [compute]);

  const end = useCallback((commit: boolean) => {
    const s = session.current;
    session.current = null;
    cancelAnimationFrame(frame.current);
    document.body.classList.remove("reordering");
    window.removeEventListener("pointermove", stable.move);
    window.removeEventListener("pointerup", stable.up);
    window.removeEventListener("keydown", stable.key, true);
    setDrag(null);
    if (!s?.started) return;
    // Le relâchement ne doit pas être pris pour un clic (menu, renommage) : ORD-10
    const swallow = (e: MouseEvent) => { e.stopPropagation(); e.preventDefault(); };
    window.addEventListener("click", swallow, true);
    setTimeout(() => window.removeEventListener("click", swallow, true), 0);
    if (!commit) return;
    const { to } = compute(s);
    if (to != null) dropRef.current(s.kind, s.id, to);
  }, [compute, stable]);

  /** Défilement automatique près des bords (ORD-13, ORD-23). */
  const autoScroll = useCallback(() => {
    const s = session.current;
    if (!s?.started) return;
    let moved = false;
    if (s.kind === "column" && container.current) {
      const el = container.current;
      const box = el.getBoundingClientRect();
      // À gauche, la colonne « Nom » reste fixe : la zone commence à son bord droit.
      const nameRight = s.table?.querySelector("th.name-col")?.getBoundingClientRect().right ?? box.left;
      const before = el.scrollLeft;
      if (s.x < nameRight + EDGE && s.x > box.left) el.scrollLeft -= STEP;
      else if (s.x > box.right - EDGE && s.x < box.right + EDGE) el.scrollLeft += STEP;
      moved = el.scrollLeft !== before;
    } else if (s.kind === "group") {
      const before = window.scrollY;
      if (s.y < EDGE) window.scrollBy(0, -STEP);
      else if (s.y > window.innerHeight - EDGE) window.scrollBy(0, STEP);
      moved = window.scrollY !== before;
    }
    if (moved) refresh();
    frame.current = requestAnimationFrame(autoScroll);
  }, [container, refresh]);

  function onMove(e: PointerEvent) {
    const s = session.current;
    if (!s) return;
    s.x = e.clientX;
    s.y = e.clientY;
    if (!s.started) {
      if (Math.hypot(s.x - s.startX, s.y - s.startY) < s.threshold) return;
      s.started = true;
      document.body.classList.add("reordering");
      window.getSelection()?.removeAllRanges();
      frame.current = requestAnimationFrame(autoScroll);
    }
    e.preventDefault();
    refresh();
  }
  function onKey(e: KeyboardEvent) {
    if (e.key === "Escape" && session.current) { e.stopPropagation(); end(false); } // ORD-06
  }
  latest.current = { move: onMove, end, key: onKey };

  useEffect(() => () => { if (session.current) end(false); }, [end]);

  /** À appeler sur `pointerdown`. Le glisser ne démarre qu'après `threshold` pixels (ORD-10).
   *  Pas de glisser au doigt : sur écran tactile, on passe par les menus (ORD-30). */
  const begin = (e: React.PointerEvent, opts: { kind: DragKind; id: number; ids: number[]; label: string; color: string; threshold?: number }) => {
    if (e.button !== 0 || e.pointerType === "touch" || session.current) return;
    const target = e.target as HTMLElement;
    if (target.closest("input, select, textarea, button:not(.drag-handle), .popover")) return;
    session.current = {
      ...opts, threshold: opts.threshold ?? 5, startX: e.clientX, startY: e.clientY, x: e.clientX, y: e.clientY,
      started: false, table: (e.currentTarget as HTMLElement).closest("table"),
    };
    window.addEventListener("pointermove", stable.move);
    window.addEventListener("pointerup", stable.up);
    window.addEventListener("keydown", stable.key, true);
  };

  return { drag, begin };
}
