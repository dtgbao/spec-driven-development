import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { AddToCartButton } from "@/components/AddToCartButton";
import { jug, mug } from "./fixtures";

describe("AddToCartButton", () => {
  it("TC-11: is disabled for Water Jug (stock 0)", () => {
    render(<AddToCartButton productId={jug.id} stock={jug.stock} />);
    expect((screen.getByRole("button", { name: "Add to cart" }) as HTMLButtonElement).disabled).toBe(true);
  });

  it("TC-75: is enabled for Coffee Mug", () => {
    render(<AddToCartButton productId={mug.id} stock={mug.stock} />);
    expect((screen.getByRole("button", { name: "Add to cart" }) as HTMLButtonElement).disabled).toBe(false);
  });
});
