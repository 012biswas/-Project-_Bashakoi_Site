import { beforeEach, describe, expect, it } from "vitest";

import { useCompareStore } from "@/shared/stores/compareStore";

beforeEach(() => useCompareStore.getState().clear());

describe("compareStore", () => {
  it("holds up to four of one kind", () => {
    const s = useCompareStore.getState();
    ["a", "b", "c", "d"].forEach((id) => expect(s.add("listing", id)).toBe(true));
    expect(s.add("listing", "e")).toBe(false);
    expect(useCompareStore.getState().rejected).toBe("full");
  });

  it("refuses to mix kinds and needs two items", () => {
    const s = useCompareStore.getState();
    s.add("listing", "a");
    expect(s.add("host", "h")).toBe(false);
    expect(useCompareStore.getState().rejected).toBe("mixed_kind");
    expect(useCompareStore.getState().canCompare()).toBe(false);
    s.add("listing", "b");
    expect(useCompareStore.getState().canCompare()).toBe(true);
  });

  it("forgets the kind when emptied", () => {
    const s = useCompareStore.getState();
    s.add("listing", "a");
    s.remove("a");
    expect(useCompareStore.getState().kind).toBeNull();
  });
});
