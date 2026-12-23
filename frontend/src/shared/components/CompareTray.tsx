import { useTranslation } from "react-i18next";

import { useCompareStore } from "@/shared/stores/compareStore";

export function CompareTray() {
  const { t } = useTranslation();
  const count = useCompareStore((s) => s.ids.length);
  if (!count) return null;
  return (
    <div className="fixed inset-x-0 bottom-0 border-t border-border bg-surface p-3 text-sm">
      {t("compare.tray", { count })}
    </div>
  );
}
