import { formatUsd, toCents } from "@/lib/money";
import type { Order } from "@/lib/types";

export function OrderConfirmation({ order }: { order: Order }) {
  return <p>{`Order #${order.id} confirmed. Total: ${formatUsd(toCents(order.total))}`}</p>;
}
