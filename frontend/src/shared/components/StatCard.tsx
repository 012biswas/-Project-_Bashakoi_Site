import { Card } from "@/shared/ui/Card";

export function StatCard({
  label,
  value,
  delta,
}: {
  label: string;
  value: string | number;
  delta?: string;
}) {
  return (
    <Card>
      <p className="text-sm text-muted">{label}</p>
      <p className="text-2xl font-semibold">{value}</p>
      {delta ? <p className="text-xs text-muted">{delta}</p> : null}
    </Card>
  );
}
