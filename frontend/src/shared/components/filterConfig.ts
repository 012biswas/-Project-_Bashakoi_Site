export type FilterField = {
  key: string;
  /** i18n key */
  label: string;
  type: "area" | "propertyType" | "number" | "toggle";
  /** Primary filters are always visible; the rest sit behind "More filters". */
  primary: boolean;
};

export const listingFilterConfig: FilterField[] = [
  { key: "area_id", label: "filters.area", type: "area", primary: true },
  { key: "type_code", label: "filters.type", type: "propertyType", primary: true },
  { key: "rent_max", label: "filters.rentMax", type: "number", primary: true },
  { key: "bedrooms_min", label: "filters.beds", type: "number", primary: true },
  { key: "rent_min", label: "filters.rentMin", type: "number", primary: false },
  { key: "bathrooms_min", label: "filters.baths", type: "number", primary: false },
  { key: "size_min", label: "filters.sizeMin", type: "number", primary: false },
  { key: "verified_only", label: "filters.verified", type: "toggle", primary: false },
];

export const listingFilterKeys = [...listingFilterConfig.map((f) => f.key), "q", "bbox", "page"];
