import { describe, expect, it } from "vitest";
import { addressErrors } from "@/lib/address";
import { ada } from "./fixtures";

describe("addressErrors", () => {
  it("TC-5: only the blank street is Required", () => {
    expect(addressErrors({ ...ada, street: "   " })).toEqual({ street: "Required" });
  });
});
