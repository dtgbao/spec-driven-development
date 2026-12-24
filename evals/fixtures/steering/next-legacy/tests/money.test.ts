import { describe, expect, it } from "vitest";
import { formatCents } from "../lib/money";

describe("formatCents", () => {
  it("formats cents as dollars", () => {
    expect(formatCents(2499)).toBe("$24.99");
  });
});
