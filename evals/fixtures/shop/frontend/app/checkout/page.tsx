"use client";

import { useState } from "react";
import { CheckoutForm } from "@/components/CheckoutForm";
import { OrderConfirmation } from "@/components/OrderConfirmation";
import { ApiError, api } from "@/lib/api";
import type { Order, ShippingAddress } from "@/lib/types";

function describe(detail: unknown): string {
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) return detail.map((d) => d?.msg ?? String(d)).join(", ");
  return "Checkout failed";
}

export default function CheckoutPage() {
  const [order, setOrder] = useState<Order | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function submit(address: ShippingAddress) {
    try {
      setError(null);
      setOrder(await api<Order>("/checkout", { method: "POST", body: JSON.stringify(address) }));
    } catch (e) {
      if (e instanceof ApiError) setError(describe(e.detail));
      else throw e;
    }
  }

  return (
    <main className="mx-auto grid max-w-3xl gap-4 p-6">
      <h1 className="text-2xl font-semibold">Checkout</h1>
      {order ? (
        <OrderConfirmation order={order} />
      ) : (
        <>
          {error && <p className="text-red-600">{error}</p>}
          <CheckoutForm onSubmit={submit} />
        </>
      )}
    </main>
  );
}
