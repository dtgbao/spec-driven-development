"use client";

import { useEffect, useState } from "react";
import { CartView } from "@/components/CartView";
import { api } from "@/lib/api";
import type { Cart } from "@/lib/types";

export default function CartPage() {
  const [cart, setCart] = useState<Cart | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api<Cart>("/cart").then(setCart, (e) => setError(String(e.detail ?? e.message)));
  }, []);

  async function change(request: Promise<Cart>) {
    try {
      setError(null);
      setCart(await request);
    } catch (e) {
      setError(String((e as { detail?: unknown; message: string }).detail ?? (e as Error).message));
    }
  }

  return (
    <main className="mx-auto grid max-w-3xl gap-4 p-6">
      <h1 className="text-2xl font-semibold">Your cart</h1>
      {error && <p className="text-red-600">{error}</p>}
      {cart && (
        <CartView
          cart={cart}
          onQuantity={(id, quantity) =>
            change(api<Cart>(`/cart/lines/${id}`, { method: "PATCH", body: JSON.stringify({ quantity }) }))
          }
          onRemove={(id) => change(api<Cart>(`/cart/lines/${id}`, { method: "DELETE" }))}
        />
      )}
    </main>
  );
}
