import { useTranslation } from "react-i18next";

import { Button } from "@/shared/ui/Button";

export function ErrorState({ message, onRetry }: { message: string; onRetry?: () => void }) {
  const { t } = useTranslation();
  return (
    <div className="flex flex-col items-center gap-3 py-12 text-center">
      <p className="text-danger">{message}</p>
      {onRetry ? (
        <Button variant="secondary" onClick={() => onRetry()}>
          {t("common.retry")}
        </Button>
      ) : null}
    </div>
  );
}
