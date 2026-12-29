import * as React from "react";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "@/lib/utils";

const badgeVariants = cva(
  "inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-semibold tracking-wide transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--color-storm-glow)]",
  {
    variants: {
      variant: {
        electric:
          "border-sky-400/40 bg-sky-400/12 text-sky-200 shadow-[0_0_16px_rgba(56,189,248,0.16)]",
        gold:
          "border-amber-300/45 bg-amber-400/12 text-amber-200 shadow-[0_0_16px_rgba(245,196,81,0.14)]",
        neutral:
          "border-slate-500/40 bg-slate-800/70 text-slate-200",
        success:
          "border-emerald-400/40 bg-emerald-500/12 text-emerald-200",
        offline:
          "border-rose-400/40 bg-rose-500/12 text-rose-200",
      },
    },
    defaultVariants: {
      variant: "electric",
    },
  },
);

export interface BadgeProps
  extends React.HTMLAttributes<HTMLSpanElement>,
    VariantProps<typeof badgeVariants> {}

export function Badge({ className, variant, ...props }: BadgeProps) {
  return <span className={cn(badgeVariants({ variant }), className)} {...props} />;
}
