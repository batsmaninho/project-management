import { useRef } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { api, type Board, type ColumnType, type Item, type StatusLabel } from "../../api";
import { useErrorToast } from "../../components/ui";

export interface BoardActions {
  updateBoard: (patch: Record<string, unknown>) => Promise<void>;
  addGroup: (color: string) => void;
  updateGroup: (id: number, patch: { title?: string; color?: string }) => void;
  deleteGroup: (id: number) => void;
  addColumn: (title: string, type: ColumnType) => void;
  updateColumn: (id: number, patch: { title?: string; labels?: StatusLabel[] }) => void;
  deleteColumn: (id: number) => void;
  addItem: (groupId: number, name: string) => void;
  updateItem: (id: number, patch: { name?: string; group_id?: number }) => void;
  deleteItem: (id: number) => void;
  setValue: (item: Item, columnId: number, value: unknown) => void;
}

/** Actions sur un tableau : appel API puis rechargement (mise à jour immédiate des cellules). */
export function useBoardActions(boardId: number): BoardActions {
  const qc = useQueryClient();
  const onError = useErrorToast();
  const key = ["board", boardId];
  const pending = useRef(0);

  const refresh = async (sidebar = false) => {
    await qc.invalidateQueries({ queryKey: key });
    if (sidebar) await qc.invalidateQueries({ queryKey: ["workspaces"] });
    await qc.invalidateQueries({ queryKey: ["portfolio"] });
  };
  const run = async (fn: () => Promise<unknown>, sidebar = false) => {
    try { await fn(); } catch (e) { onError(e); }
    await refresh(sidebar);
  };

  return {
    updateBoard: (patch) => run(() => api(`/boards/${boardId}`, { method: "PATCH", body: patch }), true),
    addGroup: (color) => run(() => api(`/boards/${boardId}/groups`, { method: "POST", body: { title: "Nouveau groupe", color } })),
    updateGroup: (id, patch) => run(() => api(`/groups/${id}`, { method: "PATCH", body: patch })),
    deleteGroup: (id) => run(() => api(`/groups/${id}`, { method: "DELETE" })),
    addColumn: (title, type) => run(() => api(`/boards/${boardId}/columns`, { method: "POST", body: { title, type } })),
    updateColumn: (id, patch) => run(() => api(`/columns/${id}`, { method: "PATCH", body: patch })),
    deleteColumn: (id) => run(() => api(`/columns/${id}`, { method: "DELETE" })),
    addItem: (groupId, name) => run(() => api(`/boards/${boardId}/items`, { method: "POST", body: { group_id: groupId, name } })),
    updateItem: (id, patch) => run(() => api(`/items/${id}`, { method: "PATCH", body: patch })),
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
          await api(`/items/${item.id}`, { method: "PATCH", body: { values: { [String(columnId)]: value } } });
        } catch (e) {
          onError(e);
        }
        pending.current -= 1;
        if (pending.current === 0) await refresh();
      })();
    },
  };
}
