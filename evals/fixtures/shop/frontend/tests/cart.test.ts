import { describe, expect, it } from "vitest";
import { cartTotal, lineSubtotal } from "@/lib/cart";
import { formatUsd } from "@/lib/money";
import { line, mug, teaPot } from "./fixtures";

describe("cart", () => {
  it("TC-2: 0.10 plus 0.20 shows $0.30", () => {
    const a = { ...line(mug, 1), unit_price: "0.10" };
    const b = { ...line(teaPot, 1), unit_price: "0.20" };
    expect(formatUsd(cartTotal([a, b]))).toBe("$0.30");
  });

  it("TC-3: Tea Pot x 2 subtotal is $44.98", () => {
    expect(formatUsd(lineSubtotal(line(teaPot, 2)))).toBe("$44.98");
  });

  it("TC-4: Coffee Mug x 1 and Tea Pot x 2 total $57.48", () => {
    expect(formatUsd(cartTotal([line(mug, 1), line(teaPot, 2)]))).toBe("$57.48");
  });
});
