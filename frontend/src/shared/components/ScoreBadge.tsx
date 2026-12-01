import { Badge } from "@/shared/ui/Badge";

export function ScoreBadge({ value }: { value: number }) {
  return <Badge>{Math.round(value)}% match</Badge>;
}
