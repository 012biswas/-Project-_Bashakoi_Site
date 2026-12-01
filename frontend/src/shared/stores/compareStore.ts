import { create } from "zustand";
import { persist, createJSONStorage } from "zustand/middleware";

export type CompareKind = "listing" | "host" | "tenant";

type CompareState = {
  kind: CompareKind | null;
  ids: string[];
  add: (kind: CompareKind, id: string) => void;
  remove: (id: string) => void;
  clear: () => void;
};

/** Full 2–4 limit + kind mixing rules in I10 */
export const useCompareStore = create<CompareState>()(
  persist(
    (set, get) => ({
      kind: null,
      ids: [],
      add: (kind, id) => {
        const state = get();
        if (state.kind && state.kind !== kind) return;
        if (state.ids.includes(id) || state.ids.length >= 4) return;
        set({ kind, ids: [...state.ids, id] });
      },
      remove: (id) => {
        const ids = get().ids.filter((x) => x !== id);
        set({ ids, kind: ids.length ? get().kind : null });
      },
      clear: () => set({ kind: null, ids: [] }),
    }),
    {
      name: "bashakoi-compare",
      storage: createJSONStorage(() => sessionStorage),
    },
  ),
);
