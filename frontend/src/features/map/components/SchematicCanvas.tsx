import type { MouseEvent } from "react";
import { useTranslation } from "react-i18next";

import { SchematicPin } from "@/features/map/components/SchematicPin";
import { DHAKA_BOUNDS as B, type MapCanvasProps } from "@/features/map/components/types";

const W = 1000;
const H = 1000;

/** Stand-in used without a Google Maps key: pins plotted by coordinate on a plain grid. */
export function SchematicCanvas({ pins, selectedId, onSelect, onPick }: MapCanvasProps) {
  const { t } = useTranslation();

  function pick(event: MouseEvent<SVGSVGElement>) {
    const matrix = event.currentTarget.getScreenCTM();
    if (!onPick || !matrix) return;
    const point = new DOMPoint(event.clientX, event.clientY).matrixTransform(matrix.inverse());
    onPick(B.north - (point.y / H) * (B.north - B.south), B.west + (point.x / W) * (B.east - B.west));
  }

  return (
    <div className="relative h-full w-full bg-card">
      <svg viewBox={`0 0 ${W} ${H}`} className={onPick ? "h-full w-full cursor-crosshair" : "h-full w-full"} onClick={pick}>
        <defs>
          <pattern id="grid" width="100" height="100" patternUnits="userSpaceOnUse">
            <path d="M100 0H0V100" fill="none" className="stroke-border" />
          </pattern>
        </defs>
        <rect x={-W} y={-H} width={3 * W} height={3 * H} fill="url(#grid)" />
        {pins.map((pin) => (
          <SchematicPin
            key={pin.id}
            x={((pin.lng - B.west) / (B.east - B.west)) * W}
            y={((B.north - pin.lat) / (B.north - B.south)) * H}
            label={pin.label}
            selected={pin.id === selectedId}
            onSelect={() => onSelect?.(pin.id)}
          />
        ))}
      </svg>
      <p className="absolute left-0 top-0 border-b border-r border-border bg-surface px-2 py-1 text-xs text-muted">
        {t("map.noKey")}
      </p>
    </div>
  );
}
