export function SchematicPin({
  x,
  y,
  label,
  selected,
  onSelect,
}: {
  x: number;
  y: number;
  label?: string;
  selected: boolean;
  onSelect: () => void;
}) {
  return (
    <g
      transform={`translate(${x} ${y})`}
      role="button"
      tabIndex={0}
      aria-label={label}
      className="cursor-pointer"
      onClick={(e) => {
        e.stopPropagation();
        onSelect();
      }}
      onKeyDown={(e) => e.key === "Enter" && onSelect()}
    >
      {label ? (
        <>
          <rect x="-60" y="-44" width="120" height="34" className={selected ? "fill-primary stroke-primary" : "fill-surface stroke-primary"} />
          <text y="-21" textAnchor="middle" fontSize="20" className={selected ? "fill-primary-fg" : "fill-foreground"}>
            {label}
          </text>
        </>
      ) : null}
      <path d={label ? "M-10-10H10L0 4Z" : "M-22-34H22L0 0Z"} className="fill-primary" />
    </g>
  );
}
