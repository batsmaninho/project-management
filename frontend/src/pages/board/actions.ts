import { useRef, useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { api, ApiError, type Board, type ColumnType, type Impact, type Item, type StatusLabel } from "../../api";
import { useErrorToast, useToast } from "../../components/ui";
import { planMove } from "./reorder";

export interface BoardActions {
  updateBoard: (patch: Record<string, unknown>) => Promise<void>;
  addGroup: (color: string) => void;
  updateGroup: (id: number, patch: { title?: string; color?: string }) => void;
  deleteGroup: (id: number) => void;
  addColumn: (title: string, type: ColumnType) => void;
  updateColumn: (id: number, patch: { title?: string; labels?: StatusLabel[] }) => void;
  deleteColumn: (id: number) => void;
  /** Spec 014 : déplace une colonne ou un groupe à l'indice `to` (dans la liste sans lui). */
  moveColumn: (id: number, to: number) => void;
  moveGroup: (id: number, to: number) => void;
  /** DUP-01, DUP-06 */
  duplicateGroup: (id: number, withValues: boolean) => void;
  addItem: (groupId: number, name: string) => void;
  updateItem: (id: number, patch: { name?: string; group_id?: number; is_milestone?: boolean }) => void;
  addSubItem: (parent: Item, name: string) => void;
  /** Modifie des valeurs ; si d'autres éléments sont décalés, ouvre la fenêtre d'impact (DEP-50). */
  patchValues: (item: Item, values: Record<string, unknown>) => void;
  deleteItem: (id: number) => void;
  setValue: (item: Item, columnId: number, value: unknown) => void;
  /** Fenêtre d'impact en attente de confirmation (DEP-50 à DEP-56). */
  impact: PendingImpact | null;
  applyImpact: () => void;
  cancelImpact: () => void;
}

export interface PendingImpact { item: Item; body: Record<string, unknown>; impact: Impact }

/** Actions sur un tableau : appel API puis rechargement (mise à jour immédiate des cellules). */
export function useBoardActions(boardId: number): BoardActions {
  const qc = useQueryClient();
  const onError = useErrorToast();
  const toast = useToast();
  const key = ["board", boardId];
  const pending = useRef(0);
  const [impact, setImpact] = useState<PendingImpact | null>(null);

  /** PATCH d'un élément : une réponse 409 avec impact ouvre la fenêtre de confirmation. */
  const patchItem = async (item: Item, body: Record<string, unknown>): Promise<void> => {
    try {
      await api(`/items/${item.id}`, { method: "PATCH", body });
    } catch (e) {
      const detail = e instanceof ApiError && e.status === 409 ? (e.detail as { impact?: Impact }) : undefined;
      if (detail?.impact) {
        const { apply_shifts: _a, planning_version: _v, ...request } = body;
        setImpact({ item, body: request, impact: detail.impact });
        return;
      }
      throw e;
    }
  };

  const refresh = async (sidebar = false) => {
    await qc.invalidateQueries({ queryKey: key });
    if (sidebar) await qc.invalidateQueries({ queryKey: ["workspaces"] });
    await qc.invalidateQueries({ queryKey: ["portfolio"] });
  };
  const run = async (fn: () => Promise<unknown>, sidebar = false) => {
    try { await fn(); } catch (e) { onError(e); }
    await refresh(sidebar);
  };

  /** ORD-07 : le nouvel ordre s'affiche tout de suite ; en cas d'échec, l'ancien est rétabli. */
  const move = async (kind: "columns" | "groups", id: number, to: number) => {
    const before = qc.getQueryData<Board>(key);
    const plan = before && planMove<{ id: number; position: number }>(before[kind], id, to);
    if (!before || !plan) return;
    await qc.cancelQueries({ queryKey: key });
    qc.setQueryData<Board>(key, (b) => b && { ...b, [kind]: plan.list });
    try {
      for (const u of plan.updates) await api(`/${kind}/${u.id}`, { method: "PATCH", body: { position: u.position } });
    } catch {
      qc.setQueryData<Board>(key, before);
      toast("Le déplacement n'a pas pu être enregistré.");
    }
    await refresh();
  };

  return {
    updateBoard: (patch) => run(() => api(`/boards/${boardId}`, { method: "PATCH", body: patch }), true),
    addGroup: (color) => run(() => api(`/boards/${boardId}/groups`, { method: "POST", body: { title: "Nouveau groupe", color } })),
    updateGroup: (id, patch) => run(() => api(`/groups/${id}`, { method: "PATCH", body: patch })),
    deleteGroup: (id) => run(() => api(`/groups/${id}`, { method: "DELETE" })),
    addColumn: (title, type) => run(() => api(`/boards/${boardId}/columns`, { method: "POST", body: { title, type } })),
    updateColumn: (id, patch) => run(() => api(`/columns/${id}`, { method: "PATCH", body: patch })),
    deleteColumn: (id) => run(() => api(`/columns/${id}`, { method: "DELETE" })),
    moveColumn: (id, to) => void move("columns", id, to),
    moveGroup: (id, to) => void move("groups", id, to),
    duplicateGroup: (id, withValues) => run(() => api(`/groups/${id}/duplicate`, { method: "POST", body: { with_values: withValues } })),
    addItem: (groupId, name) => run(() => api(`/boards/${boardId}/items`, { method: "POST", body: { group_id: groupId, name } })),
    updateItem: (id, patch) => {
      const item = qc.getQueryData<Board>(key)?.items.find((i) => i.id === id);
      void run(() => item ? patchItem(item, patch) : api(`/items/${id}`, { method: "PATCH", body: patch }));
    },
    addSubItem: (parent, name) => run(() => api(`/boards/${boardId}/items`, {
      method: "POST", body: { group_id: parent.group_id, parent_id: parent.id, name },
    })),
    patchValues: (item, values) => void run(() => patchItem(item, { values })),
    impact,
    applyImpact: () => {
      if (!impact) return;
      const current = impact;
      setImpact(null);
      void run(() => patchItem(current.item, {
        ...current.body, apply_shifts: true, planning_version: current.impact.planning_version,
      }));
    },
    cancelImpact: () => { setImpact(null); void refresh(); },
    deleteItem: (id) => run(() => api(`/items/${id}`, { method: "DELETE" })),
    setValue: (item, columnId, value) => {
      // Mise à jour optimiste de la cellule, corrigée par le rechargement.
      // On annule un rechargement en cours pour qu'il n'écrase pas cette valeur,
      // et on ne recharge qu'une fois toutes les modifications de cellules terminées.
      void qc.cancelQueries({ queryKey: key });
      qc.setQueryData<Board>(key, (b) => b && {
        ...b,
        items: b.items.map((i) => i.id !== item.id ? i : {
          ...i, values: value == null
            ? Object.fromEntries(Object.entries(i.values).filter(([k]) => k !== String(columnId)))
            : { ...i.values, [String(columnId)]: value },
        }),
      });
      pending.current += 1;
      void (async () => {
        try {
          await patchItem(item, { values: { [String(columnId)]: value } });
        } catch (e) {
          onError(e);
        }
        pending.current -= 1;
        if (pending.current === 0) await refresh();
      })();
    },
  };
}
