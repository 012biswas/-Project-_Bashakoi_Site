import { forwardRef, type InputHTMLAttributes, type ReactNode } from "react";

type Props = InputHTMLAttributes<HTMLInputElement> & { label: ReactNode };

export const Checkbox = forwardRef<HTMLInputElement, Props>(function Checkbox({ label, ...props }, ref) {
  return (
    <label className="flex items-center gap-2 text-sm">
      <input ref={ref} type="checkbox" className="h-4 w-4 accent-primary" {...props} />
      <span>{label}</span>
    </label>
  );
});
