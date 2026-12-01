import { describe, expect, it } from "vitest";

import { formatMoney } from "@/shared/lib/format";

describe("formatMoney", () => {
  it("prefixes BDT symbol", () => {
    expect(formatMoney(1000)).toContain("৳");
  });
});
