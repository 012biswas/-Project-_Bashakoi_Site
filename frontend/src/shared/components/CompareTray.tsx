import { useCompareStore } from "@/shared/stores/compareStore";

export function CompareTray() {
  const { ids, kind } = useCompareStore();
  if (!ids.length) return null;
  return (
    <div className="fixed inset-x-0 bottom-0 border-t border-border bg-background p-3 text-sm">
      Compare ({ids.length}) · {kind ?? "—"} — tray wired in I10
    </div>
  );
}
