import { useTranslation } from "react-i18next";

import { Button } from "@/shared/ui/Button";

export function Pagination({
  page,
  pageSize,
  total,
  onChange,
}: {
  page: number;
  pageSize: number;
  total: number;
  onChange?: (page: number) => void;
}) {
  const { t } = useTranslation();
  const pages = Math.max(1, Math.ceil(total / pageSize));
  if (pages <= 1) return null;
  return (
    <div className="mt-4 flex items-center justify-center gap-3 text-sm">
      <Button variant="secondary" size="sm" disabled={page <= 1} onClick={() => onChange?.(page - 1)}>
        {t("common.prev")}
      </Button>
      <span className="text-muted">
        {page} / {pages}
      </span>
      <Button variant="secondary" size="sm" disabled={page >= pages} onClick={() => onChange?.(page + 1)}>
        {t("common.next")}
      </Button>
    </div>
  );
}
