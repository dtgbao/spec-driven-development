import { render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { ProductList } from "@/components/ProductList";
import { jug, mug } from "./fixtures";

describe("ProductList", () => {
  it("TC-6: a row shows name, category and price", () => {
    render(<ProductList products={[mug]} />);
    const row = screen.getByText("Coffee Mug").closest("li") as HTMLElement;
    expect(within(row).getByText("Kitchen")).toBeTruthy();
    expect(within(row).getByText("$12.50")).toBeTruthy();
  });

  it("TC-7: no product shows No products found", () => {
    render(<ProductList products={[]} />);
    expect(screen.getByText("No products found")).toBeTruthy();
  });

  it("TC-8: stock 0 shows Out of stock", () => {
    render(<ProductList products={[jug]} />);
    const row = screen.getByText("Water Jug").closest("li") as HTMLElement;
    expect(within(row).getByText("Out of stock")).toBeTruthy();
  });
});
