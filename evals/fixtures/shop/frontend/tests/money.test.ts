import { describe, expect, it } from "vitest";
import { formatUsd, toCents } from "@/lib/money";

describe("money", () => {
  it("TC-1: shows the amount 44.98 as $44.98", () => {
    expect(formatUsd(toCents("44.98"))).toBe("$44.98");
  });
});
