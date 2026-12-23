import type { VariantProps } from "class-variance-authority";
import { Link, type LinkProps } from "react-router-dom";

import { cn } from "@/shared/lib/cn";
import { buttonVariants } from "@/shared/ui/buttonVariants";

type Props = LinkProps & VariantProps<typeof buttonVariants>;

export function ButtonLink({ className, variant, size, ...props }: Props) {
  return <Link className={cn(buttonVariants({ variant, size }), className)} {...props} />;
}
