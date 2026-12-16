import type { ShippingAddress } from "@/lib/types";

export function addressErrors(a: ShippingAddress): Partial<Record<keyof ShippingAddress, "Required">> {
  const errors: Partial<Record<keyof ShippingAddress, "Required">> = {};
  for (const key of Object.keys(a) as (keyof ShippingAddress)[]) {
    if (a[key].trim() === "") errors[key] = "Required";
  }
  return errors;
}
