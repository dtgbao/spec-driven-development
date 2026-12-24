"use client";

import { useEffect, useState } from "react";
import { OrderList } from "@/components/OrderList";
import { api } from "@/lib/api";
import type { Order } from "@/lib/types";

export default function OrdersPage() {
  const [orders, setOrders] = useState<Order[] | null>(null);

  useEffect(() => {
    api<Order[]>("/orders").then(setOrders);
  }, []);

  return (
    <main className="mx-auto grid max-w-3xl gap-4 p-6">
      <h1 className="text-2xl font-semibold">Orders</h1>
      {orders && <OrderList orders={orders} />}
    </main>
  );
}
