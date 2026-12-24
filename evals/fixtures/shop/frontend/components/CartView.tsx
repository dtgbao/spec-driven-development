import Link from "next/link";
import { Button } from "@/components/ui/button";
import { cartTotal, lineSubtotal } from "@/lib/cart";
import { formatUsd, toCents } from "@/lib/money";
import type { Cart } from "@/lib/types";

type Props = {
  cart: Cart;
  onQuantity: (productId: number, quantity: number) => void;
  onRemove: (productId: number) => void;
};

export function CartView({ cart, onQuantity, onRemove }: Props) {
  if (cart.lines.length === 0) return <p>Your cart is empty</p>;
  return (
    <div className="grid gap-4">
      <ul className="grid gap-3">
        {cart.lines.map((l) => (
          <li key={l.product_id} className="flex items-center gap-3 rounded-md border p-3">
            <span className="font-medium">{l.name}</span>
            <span>{formatUsd(toCents(l.unit_price))}</span>
            <Button
              variant="outline"
              size="sm"
              aria-label={`Decrease ${l.name}`}
              disabled={l.quantity <= 1}
              onClick={() => onQuantity(l.product_id, l.quantity - 1)}
            >
              -
            </Button>
            <span>{l.quantity}</span>
            <Button
              variant="outline"
              size="sm"
              aria-label={`Increase ${l.name}`}
              disabled={l.quantity >= l.stock}
              onClick={() => onQuantity(l.product_id, l.quantity + 1)}
            >
              +
            </Button>
            <span>{formatUsd(lineSubtotal(l))}</span>
            <Button variant="ghost" size="sm" onClick={() => onRemove(l.product_id)}>
              Remove
            </Button>
          </li>
        ))}
      </ul>
      <p className="font-semibold">Total: {formatUsd(cartTotal(cart.lines))}</p>
      <Link href="/checkout" className="underline">
        Checkout
      </Link>
    </div>
  );
}
