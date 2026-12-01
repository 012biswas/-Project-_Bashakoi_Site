export type FilterField = {
  key: string;
  label: string;
  type: "range" | "select" | "multi" | "toggle" | "location" | "amenities";
  primary: boolean;
  options?: { value: string; label: string }[];
};

/** Populated in I4 from /meta/reference */
export const listingFilterConfig: FilterField[] = [
  { key: "area_ids", label: "Area", type: "multi", primary: true },
  { key: "rent", label: "Rent", type: "range", primary: true },
  { key: "type_codes", label: "Type", type: "multi", primary: true },
  { key: "bedrooms_min", label: "Bedrooms", type: "select", primary: true },
];
