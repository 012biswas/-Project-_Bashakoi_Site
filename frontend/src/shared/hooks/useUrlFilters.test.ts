import { describe, expect, it } from "vitest";

import { parseFilters, serializeFilters } from "@/shared/hooks/useUrlFilters";

const KEYS = ["rent_max", "area_ids", "amenity_codes", "allow_pets", "q", "page"];

describe("url filters", () => {
  it("round-trips typed values", () => {
    const filters = { rent_max: 30000, area_ids: [1, 2], amenity_codes: ["wifi"], allow_pets: true, q: "flat" };
    const params = serializeFilters(filters);
    expect(params.toString()).toContain("area_ids=1&area_ids=2");
    expect(parseFilters(params, KEYS)).toEqual(filters);
  });

  it("drops empty values and keeps unrelated params", () => {
    const base = new URLSearchParams("keep=1&q=old");
    const next = serializeFilters({ q: "", area_ids: [] }, base);
    expect(next.toString()).toBe("keep=1");
  });

  it("ignores unparsable numbers", () => {
    expect(parseFilters(new URLSearchParams("rent_max=abc"), KEYS)).toEqual({});
  });
});
