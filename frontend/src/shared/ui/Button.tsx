import type { ButtonHTMLAttributes, ReactNode } from "react";

import { cn } from "@/shared/lib/cn";

type Props = ButtonHTMLAttributes<HTMLButtonElement> & { children?: ReactNode };

export function Button({ className, children, ...props }: Props) {
  return (
    <button
      className={cn(
        "rounded-md bg-primary px-3 py-2 text-sm text-primary-fg disabled:opacity-50",
        className,
      )}
      {...props}
    >
      {children}
    </button>
  );
}
