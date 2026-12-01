import { Badge } from "@/shared/ui/Badge";

export function ReputationBadge({
  value,
  verified,
}: {
  value: number;
  count?: number;
  verified?: boolean;
}) {
  return (
    <Badge>
      {value.toFixed(1)}
      {verified ? " · verified" : ""}
    </Badge>
  );
}
