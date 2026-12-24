import { fireEvent, render, screen, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { CheckoutForm } from "@/components/CheckoutForm";
import { ada } from "./fixtures";

function fillAndSubmit(onSubmit: () => void) {
  render(<CheckoutForm onSubmit={onSubmit} />);
  const fields: [string, string][] = [
    ["Full name", ada.full_name],
    ["Street", ""],
    ["City", ada.city],
    ["Postal code", ada.postal_code],
    ["Country", ada.country],
  ];
  for (const [label, value] of fields) {
    fireEvent.change(screen.getByLabelText(label), { target: { value } });
  }
  fireEvent.click(screen.getByRole("button", { name: "Place order" }));
}

describe("CheckoutForm", () => {
  it("TC-17: an empty street shows Required below Street", () => {
    fillAndSubmit(vi.fn());
    const field = screen.getByLabelText("Street").parentElement as HTMLElement;
    expect(within(field).getByText("Required")).toBeTruthy();
    expect(screen.getAllByText("Required")).toHaveLength(1);
  });

  it("TC-18: an empty street does not call the submit handler", () => {
    const onSubmit = vi.fn();
    fillAndSubmit(onSubmit);
    expect(onSubmit).not.toHaveBeenCalled();
  });
});
