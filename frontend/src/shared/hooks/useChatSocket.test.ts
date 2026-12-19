import { describe, expect, it } from "vitest";

import { nextDelay } from "@/shared/hooks/useChatSocket";

describe("chat socket backoff", () => {
  it("doubles then caps at 30s", () => {
    expect([0, 1, 2, 3].map(nextDelay)).toEqual([1000, 2000, 4000, 8000]);
    expect(nextDelay(10)).toBe(30000);
  });
});
