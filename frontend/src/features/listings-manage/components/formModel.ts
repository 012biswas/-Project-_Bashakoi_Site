import type { components } from "@/api/schema";

export type ListingFormValues = {
  title: string;
  description: string;
  monthly_rent: string;
  type_id: string;
  area_id: string;
  address_line: string;
  latitude: string;
  longitude: string;
  bedrooms: string;
  bathrooms: string;
  size_sqft: string;
  state: "draft" | "available" | "upcoming" | "occupied";
  expected_available_date: string;
};

export const emptyListing: ListingFormValues = {
  title: "",
  description: "",
  monthly_rent: "",
  type_id: "",
  area_id: "",
  address_line: "",
  latitude: "",
  longitude: "",
  bedrooms: "",
  bathrooms: "",
  size_sqft: "",
  state: "available",
  expected_available_date: "",
};

export function fromListing(d: components["schemas"]["HostListingDetail"]): ListingFormValues {
  const text = (v: number | string | null | undefined) => (v == null ? "" : String(v));
  return {
    title: d.title,
    description: text(d.description),
    monthly_rent: text(d.monthly_rent),
    type_id: text(d.type_id),
    area_id: text(d.area_id),
    address_line: d.address_line,
    latitude: text(d.latitude),
    longitude: text(d.longitude),
    bedrooms: text(d.bedrooms),
    bathrooms: text(d.bathrooms),
    size_sqft: text(d.size_sqft),
    state: d.state,
    expected_available_date: "",
  };
}

/** Unset area and pin are omitted, so the server assigns the area from whatever pin it has. */
export function toPayload(v: ListingFormValues): components["schemas"]["ListingCreate"] {
  return {
    title: v.title,
    description: v.description || null,
    monthly_rent: Number(v.monthly_rent),
    type_id: Number(v.type_id),
    address_line: v.address_line,
    bedrooms: Number(v.bedrooms),
    bathrooms: Number(v.bathrooms),
    size_sqft: v.size_sqft ? Number(v.size_sqft) : null,
    ...(v.area_id ? { area_id: Number(v.area_id) } : {}),
    ...(v.latitude && v.longitude ? { latitude: Number(v.latitude), longitude: Number(v.longitude) } : {}),
  };
}

export const STEPS = ["basics", "location", "details", "photos"] as const;

export const STEP_FIELDS: Record<(typeof STEPS)[number], (keyof ListingFormValues)[]> = {
  basics: ["title", "type_id", "monthly_rent"],
  location: ["address_line"],
  details: ["bedrooms", "bathrooms", "size_sqft"],
  photos: [],
};
