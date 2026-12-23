import { describe, expect, it, vi } from "vitest";

import { applyServerErrors } from "@/shared/lib/applyServerErrors";

describe("applyServerErrors", () => {
  it("maps fields and puts the message on root", () => {
    const setError = vi.fn();
    applyServerErrors(setError, { message: "Bad input", fields: { monthly_rent: "Too low" } });
    expect(setError).toHaveBeenCalledWith("monthly_rent", { type: "server", message: "Too low" });
    expect(setError).toHaveBeenCalledWith("root", { type: "server", message: "Bad input" });
  });
});
