import { useTranslation } from "react-i18next";

import { Button } from "@/shared/ui/Button";
import { Modal } from "@/shared/ui/Modal";

export function ConfirmDialog({
  open,
  title,
  onConfirm,
  onCancel,
}: {
  open: boolean;
  title: string;
  onConfirm?: () => void;
  onCancel?: () => void;
}) {
  const { t } = useTranslation();
  return (
    <Modal open={open}>
      <p>{title}</p>
      <div className="mt-4 flex justify-end gap-2">
        <Button variant="secondary" onClick={onCancel}>
          {t("common.cancel")}
        </Button>
        <Button onClick={onConfirm}>{t("common.confirm")}</Button>
      </div>
    </Modal>
  );
}
