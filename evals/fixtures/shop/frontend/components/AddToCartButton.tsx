"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { ApiError, api } from "@/lib/api";
import type { Cart } from "@/lib/types";

export function AddToCartButton({ productId, stock }: { productId: number; stock: number }) {
  const [message, setMessage] = useState<string | null>(null);

  async function add() {
    try {
      await api<Cart>("/cart/lines", { method: "POST", body: JSON.stringify({ product_id: productId }) });
      setMessage("Added to cart");
    } catch (e) {
      if (e instanceof ApiError) setMessage(typeof e.detail === "string" ? e.detail : e.message);
      else throw e;
    }
  }

  return (
    <div className="grid gap-2">
      <Button disabled={stock === 0} onClick={add}>
        Add to cart
      </Button>
      {message && <p>{message}</p>}
    </div>
  );
}
