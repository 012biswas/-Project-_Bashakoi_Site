import { Modal } from "@/shared/ui/Modal";

export function ReportDialog({
  open,
  target,
}: {
  open: boolean;
  target?: { type: string; id: string };
}) {
  return (
    <Modal open={open}>
      <p className="font-medium">Report</p>
      <p className="mt-1 text-sm text-muted">
        {target ? `${target.type} ${target.id}` : "—"} (I7)
      </p>
    </Modal>
  );
}
