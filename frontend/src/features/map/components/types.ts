export type Pin = { id: string; lat: number; lng: number; label?: string };

export type MapCanvasProps = {
  pins: Pin[];
  selectedId?: string | null;
  onSelect?: (id: string) => void;
  /** Click on empty map, used to place a property. */
  onPick?: (lat: number, lng: number) => void;
  /** Visible bounds as "west,south,east,north". */
  onBounds?: (bbox: string) => void;
};

export const DHAKA_CENTER = { lat: 23.7925, lng: 90.3954 };
export const DHAKA_BOUNDS = { south: 23.68, north: 23.92, west: 90.3, east: 90.5 };
