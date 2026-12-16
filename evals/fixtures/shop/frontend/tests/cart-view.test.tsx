import { render, screen, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { CartView } from "@/components/CartView";
import { line, mug, teaPot } from "./fixtures";

const noop = vi.fn();

describe("CartView", () => {
  it("TC-13: a row shows name, unit price, quantity and subtotal", () => {
    render(<CartView cart={{ lines: [line(teaPot, 2)] }} onQuantity={noop} onRemove={noop} />);
    const row = screen.getByText("Tea Pot").closest("li") as HTMLElement;
    expect(within(row).getByText("$22.49")).toBeTruthy();
    expect(within(row).getByText("2")).toBeTruthy();
    expect(within(row).getByText("$44.98")).toBeTruthy();
  });

  it("TC-14: shows the cart total", () => {
    const cart = { lines: [line(mug, 1), line(teaPot, 2)] };
    render(<CartView cart={cart} onQuantity={noop} onRemove={noop} />);
    expect(screen.getByText("Total: $57.48")).toBeTruthy();
  });

  it("TC-15: an empty cart says so", () => {
    render(<CartView cart={{ lines: [] }} onQuantity={noop} onRemove={noop} />);
    expect(screen.getByText("Your cart is empty")).toBeTruthy();
  });

  it("TC-16: an empty cart has no Checkout link", () => {
    render(<CartView cart={{ lines: [] }} onQuantity={noop} onRemove={noop} />);
    expect(screen.queryByRole("link", { name: "Checkout" })).toBeNull();
  });
});
