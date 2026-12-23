import { create } from "zustand";
import { createJSONStorage, persist } from "zustand/middleware";

export type CompareKind = "listing" | "host" | "tenant";

export const COMPARE_MIN = 2;
export const COMPARE_MAX = 4;

type CompareState = {
  kind: CompareKind | null;
  ids: string[];
  /** Why the last `add` was refused, so the UI can tell the user. */
  rejected: "mixed_kind" | "full" | null;
  add: (kind: CompareKind, id: string) => boolean;
  remove: (id: string) => void;
  clear: () => void;
  canCompare: () => boolean;
};

/** Holds 2–4 items of ONE kind; the server re-validates on POST /compare. */
export const useCompareStore = create<CompareState>()(
  persist(
    (set, get) => ({
      kind: null,
      ids: [],
      rejected: null,
      add: (kind, id) => {
        const { kind: current, ids } = get();
        if (current && current !== kind) {
          set({ rejected: "mixed_kind" });
          return false;
        }
        if (ids.includes(id)) return true;
        if (ids.length >= COMPARE_MAX) {
          set({ rejected: "full" });
          return false;
        }
        set({ kind, ids: [...ids, id], rejected: null });
        return true;
      },
      remove: (id) => {
        const ids = get().ids.filter((x) => x !== id);
        set({ ids, kind: ids.length ? get().kind : null, rejected: null });
      },
      clear: () => set({ kind: null, ids: [], rejected: null }),
      canCompare: () => get().ids.length >= COMPARE_MIN,
    }),
    {
      name: "bashakoi-compare",
      storage: createJSONStorage(() => sessionStorage),
      partialize: (s) => ({ kind: s.kind, ids: s.ids }),
    },
  ),
);
