import { AdvancedMarker, APIProvider, ColorScheme, Map } from "@vis.gl/react-google-maps";

import { DHAKA_CENTER, type MapCanvasProps } from "@/features/map/components/types";
import { useTheme } from "@/shared/hooks/useTheme";
import { cn } from "@/shared/lib/cn";

export function GoogleCanvas({ apiKey, pins, selectedId, onSelect, onPick, onBounds }: MapCanvasProps & { apiKey: string }) {
  const { resolved } = useTheme();
  const only = pins.length === 1 ? pins[0] : undefined;
  return (
    <APIProvider apiKey={apiKey}>
      <Map
        key={resolved}
        className="h-full w-full"
        mapId="DEMO_MAP_ID"
        colorScheme={resolved === "dark" ? ColorScheme.DARK : ColorScheme.LIGHT}
        defaultCenter={only ? { lat: only.lat, lng: only.lng } : DHAKA_CENTER}
        defaultZoom={12}
        gestureHandling="greedy"
        disableDefaultUI
        zoomControl
        onClick={(e) => e.detail.latLng && onPick?.(e.detail.latLng.lat, e.detail.latLng.lng)}
        onCameraChanged={(e) => {
          const b = e.detail.bounds;
          onBounds?.([b.west, b.south, b.east, b.north].map((n) => n.toFixed(5)).join(","));
        }}
      >
        {pins.map((pin) => (
          <AdvancedMarker key={pin.id} position={pin} onClick={() => onSelect?.(pin.id)}>
            <span
              className={cn(
                "block border border-primary px-2 py-1 text-xs",
                pin.id === selectedId ? "bg-primary text-primary-fg" : "bg-surface text-foreground",
              )}
            >
              {pin.label ?? "•"}
            </span>
          </AdvancedMarker>
        ))}
      </Map>
    </APIProvider>
  );
}
