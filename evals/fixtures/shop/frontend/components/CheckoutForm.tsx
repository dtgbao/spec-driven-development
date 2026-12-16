"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { addressErrors } from "@/lib/address";
import type { ShippingAddress } from "@/lib/types";

const FIELDS: [keyof ShippingAddress, string][] = [
  ["full_name", "Full name"],
  ["street", "Street"],
  ["city", "City"],
  ["postal_code", "Postal code"],
  ["country", "Country"],
];

const EMPTY: ShippingAddress = { full_name: "", street: "", city: "", postal_code: "", country: "" };

export function CheckoutForm({ onSubmit }: { onSubmit: (address: ShippingAddress) => void }) {
  const [address, setAddress] = useState<ShippingAddress>(EMPTY);
  const [errors, setErrors] = useState<Partial<Record<keyof ShippingAddress, "Required">>>({});

  function handleSubmit(event: React.FormEvent) {
    event.preventDefault();
    const found = addressErrors(address);
    setErrors(found);
    if (Object.keys(found).length === 0) onSubmit(address);
  }

  return (
    <form onSubmit={handleSubmit} noValidate className="grid gap-3">
      {FIELDS.map(([key, label]) => (
        <div key={key} className="grid gap-1">
          <label htmlFor={key}>{label}</label>
          <Input
            id={key}
            value={address[key]}
            onChange={(e) => setAddress({ ...address, [key]: e.target.value })}
          />
          {errors[key] && <p className="text-sm text-red-600">{errors[key]}</p>}
        </div>
      ))}
      <Button type="submit">Place order</Button>
    </form>
  );
}
