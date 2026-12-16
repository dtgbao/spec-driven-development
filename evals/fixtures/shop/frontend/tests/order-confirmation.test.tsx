import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { OrderConfirmation } from "@/components/OrderConfirmation";
import { ada } from "./fixtures";

describe("OrderConfirmation", () => {
  it("TC-19: shows the order ID and total", () => {
    const order = { ...ada, id: 7, created_at: "2026-01-01T00:00:00Z", lines: [], total: "25.00" };
    render(<OrderConfirmation order={order} />);
    expect(screen.getByText("Order #7 confirmed. Total: $25.00")).toBeTruthy();
  });
});
