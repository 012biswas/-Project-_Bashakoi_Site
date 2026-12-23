/** The team's sketch: a magnifying glass holding four windows, under three roofs. */
export function LogoMark({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 130 120" aria-hidden className={className} fill="none" strokeLinejoin="miter">
      <circle cx="66" cy="66" r="40" className="fill-[var(--logo-lens)] stroke-[var(--logo-ring)]" strokeWidth="6" />
      <path d="M94 96 L122 118" className="stroke-[var(--logo-ring)]" strokeWidth="9" />
      <path d="M4 66 L24 34 L38 56" className="stroke-[var(--logo-side)]" strokeWidth="6" />
      <path d="M94 56 L108 30 L126 66" className="stroke-[var(--logo-side)]" strokeWidth="6" />
      <path d="M26 54 L66 6 L106 54" className="stroke-[var(--logo-roof)]" strokeWidth="7" />
      <path d="M50 50h14v14H50z M68 68h14v14H68z" className="fill-[var(--logo-window)]" />
      <path d="M68 50h14v14H68z M50 68h14v14H50z" className="fill-[var(--logo-window-alt)]" />
    </svg>
  );
}
