import { forwardRef, type InputHTMLAttributes } from "react";

import { cn } from "@/shared/lib/cn";
import { controlClass } from "@/shared/ui/control";

export const Input = forwardRef<HTMLInputElement, InputHTMLAttributes<HTMLInputElement>>(
  function Input({ className, ...props }, ref) {
    return <input ref={ref} className={cn(controlClass, "h-10", className)} {...props} />;
  },
);
