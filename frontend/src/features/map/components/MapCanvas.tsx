import { GoogleCanvas } from "@/features/map/components/GoogleCanvas";
import { SchematicCanvas } from "@/features/map/components/SchematicCanvas";
import type { MapCanvasProps } from "@/features/map/components/types";

export function MapCanvas(props: MapCanvasProps) {
  const apiKey = import.meta.env.VITE_GOOGLE_MAPS_KEY;
  return apiKey ? <GoogleCanvas apiKey={apiKey} {...props} /> : <SchematicCanvas {...props} />;
}
