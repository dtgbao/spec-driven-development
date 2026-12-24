import { formatUsd, toCents } from "@/lib/money";
import type { Order } from "@/lib/types";

export function OrderList({ orders }: { orders: Order[] }) {
  if (orders.length === 0) return <p>No orders yet</p>;
  return (
    <ul className="grid gap-3">
      {orders.map((o) => (
        <li key={o.id} className="rounded-md border p-3">
          <div className="font-medium">{`Order #${o.id}`}</div>
          <div>{o.created_at.slice(0, 10)}</div>
          <ul>
            {o.lines.map((l) => (
              <li key={l.product_id}>{`${l.name} × ${l.quantity}`}</li>
            ))}
          </ul>
          <div>{formatUsd(toCents(o.total))}</div>
        </li>
      ))}
    </ul>
  );
}
