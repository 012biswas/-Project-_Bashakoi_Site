import { LogoMark } from "@/shared/brand/LogoMark";
import { cn } from "@/shared/lib/cn";

export function Logo({ size = "md" }: { size?: "md" | "lg" }) {
  return (
    <span className="inline-flex items-center gap-2" aria-label="BashaKoi" role="img">
      <LogoMark className={cn(size === "lg" ? "h-16" : "h-9", "w-auto")} />
      <span lang="bn" className={cn("leading-none text-primary", size === "lg" ? "text-4xl" : "text-2xl")}>
        কই?
      </span>
    </span>
  );
}
