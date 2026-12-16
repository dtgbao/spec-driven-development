import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { OrderList } from "@/components/OrderList";
import type { Order } from "@/lib/types";
import { ada } from "./fixtures";

function order(id: number, total: string, created_at = "2026-12-15T10:00:00Z"): Order {
  return {
    ...ada, id, created_at, total,
    lines: [{ product_id: 1, name: "Coffee Mug", unit_price: "12.50", quantity: 2 }],
  };
}

describe("OrderList", () => {
  it("TC-20: shows ID, UTC date, lines and total", () => {
    render(<OrderList orders={[order(7, "25.00")]} />);
    expect(screen.getByText("Order #7")).toBeTruthy();
    expect(screen.getByText("2026-12-15")).toBeTruthy();
    expect(screen.getByText("Coffee Mug × 2")).toBeTruthy();
    expect(screen.getByText("$25.00")).toBeTruthy();
  });

  it("TC-21: no order shows No orders yet", () => {
    render(<OrderList orders={[]} />);
    expect(screen.getByText("No orders yet")).toBeTruthy();
  });

  it("TC-22: keeps the given order, 8 before 7", () => {
    render(<OrderList orders={[order(8, "10.00"), order(7, "25.00")]} />);
    const first = screen.getByText("Order #8");
    const second = screen.getByText("Order #7");
    expect(first.compareDocumentPosition(second) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
  });
});
