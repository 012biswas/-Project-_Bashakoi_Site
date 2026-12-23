import { cva } from "class-variance-authority";

/** One source of button styling, shared by <Button> and link-buttons. */
export const buttonVariants = cva(
  "inline-flex items-center justify-center gap-2 border text-sm transition-colors disabled:pointer-events-none disabled:opacity-50",
  {
    variants: {
      variant: {
        primary: "border-primary bg-primary text-primary-fg hover:border-primary-hover hover:bg-primary-hover",
        secondary: "border-border bg-card text-foreground hover:border-primary",
        ghost: "border-transparent text-muted hover:bg-surface-alt hover:text-foreground",
      },
      size: {
        sm: "h-8 px-3",
        md: "h-10 px-4",
        lg: "h-12 px-6",
        icon: "h-10 w-10",
      },
    },
    defaultVariants: { variant: "primary", size: "md" },
  },
);
