import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { ProductDetail } from "@/components/ProductDetail";
import NotFound from "@/app/products/[id]/not-found";
import { jug, mug } from "./fixtures";

describe("ProductDetail", () => {
  it("TC-9: shows description, category, price and stock", () => {
    render(<ProductDetail product={mug} />);
    expect(screen.getByText("A mug")).toBeTruthy();
    expect(screen.getByText("Kitchen")).toBeTruthy();
    expect(screen.getByText("$12.50")).toBeTruthy();
    expect(screen.getByText("In stock: 5")).toBeTruthy();
  });

  it("TC-10: stock 0 shows Out of stock", () => {
    render(<ProductDetail product={jug} />);
    expect(screen.getByText("Out of stock")).toBeTruthy();
  });

  it("TC-12: the not-found page says Product not found", () => {
    render(<NotFound />);
    expect(screen.getByText("Product not found")).toBeTruthy();
  });
});
