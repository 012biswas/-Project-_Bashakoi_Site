import { Modal } from "@/shared/ui/Modal";
import { Button } from "@/shared/ui/Button";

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
  return (
    <Modal open={open}>
      <p className="font-medium">{title}</p>
      <div className="mt-4 flex gap-2">
        <Button type="button" onClick={onConfirm}>
          Confirm
        </Button>
        <Button type="button" className="bg-muted text-foreground" onClick={onCancel}>
          Cancel
        </Button>
      </div>
    </Modal>
  );
}
