import { Home } from "lucide-react";

import { cn } from "@/shared/lib/cn";

/** Square listing photo with a neutral fallback. */
export function Thumbnail({ url, className }: { url?: string | null; className?: string }) {
  const box = cn("h-20 w-20 shrink-0 bg-surface", className);
  if (url) return <img src={url} alt="" loading="lazy" className={cn(box, "object-cover")} />;
  return (
    <div className={cn(box, "flex items-center justify-center text-muted")}>
      <Home aria-hidden className="h-6 w-6" />
    </div>
  );
}
