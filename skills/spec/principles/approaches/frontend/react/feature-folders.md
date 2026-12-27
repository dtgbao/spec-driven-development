# Feature folders + query cache

React has no opinion about folders. The names here follow Bulletproof React, a popular guide. Add only the folders that the feature needs.

Feature-Sliced Design is the other common option. It puts the rule and the hook in `model/`.

## When to use

- Most of the state comes from the server. This is true for most web apps.
- Add Zustand or Redux only for shared client state, such as an editor or a cart.
- If the app already uses Redux, use RTK Query as the cache.

## Flow

```text
OrderPage -> useOrder (flow) -> api/orders.ts -> HTTP API (rules again)
    ^           |      |
    |           |      +------> utils/quoteCancel.ts (rules)
    |           v
    +------ query cache (loads again after each cancel)
```

Server data stays in the query cache. The quote is not state: `select` calculates it from the order.

## Folder hierarchy

```text
src/
├── app/
│   └── main.tsx                # starts the app, providers
└── features/
    └── orders/
        ├── api/
        │   └── orders.ts       # HTTP
        ├── components/
        │   └── OrderPage.tsx   # screen
        ├── hooks/
        │   └── useOrder.ts     # flow, cache
        ├── types/
        │   └── order.ts        # types, error
        └── utils/
            └── quoteCancel.ts  # rules
```

**Also add, if the app needs them:** `src/components/` for parts that two features use, `src/lib/` for the HTTP client, and `tests/`.

## Can import

| Folder | Holds | Can import |
|---|---|---|
| `app/` | The routes and the providers | `features/`, `components/`, `lib/` |
| `features/<feature>/` | One feature | `components/`, `lib/`. Never another feature |
| `features/<feature>/utils/` | The rules | The types of the feature. No React, no HTTP |
| `components/` | Shared parts with no rule | `lib/` |

## Good and Bad

- **Good:** server data has one owner, and you can test the rules without React.
- **Bad:** you must control the cache keys and the reload yourself.

## Code

Use case: cancel an order, and show the refund first.

### `src/features/orders/types/order.ts`

```ts
export type Order = {
  id: number;
  status: "paid" | "shipped" | "cancelled";
  totalCents: number;
  placedAt: string;
};

export type CancelQuote = { allowed: boolean; refundCents: number };

export class OrderError extends Error {}   // the message is for the user
```

### `src/features/orders/utils/quoteCancel.ts`

```ts
import type { CancelQuote, Order } from "../types/order";

// Pure code: no React, no fetch. `now` is an input, so a test can use any time.
export function quoteCancel(order: Order, now: Date): CancelQuote {
  if (order.status !== "paid") return { allowed: false, refundCents: 0 };
  const hours = (now.getTime() - Date.parse(order.placedAt)) / 3_600_000;
  const percent = hours <= 24 ? 100 : 90;
  return { allowed: true, refundCents: Math.floor((order.totalCents * percent) / 100) };
}
```

### `src/features/orders/api/orders.ts`

```ts
import { OrderError, type Order } from "../types/order";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`/api${path}`, init);
  if (res.status === 409) throw new OrderError("Order already shipped");
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

export const getOrder = (id: number) => request<Order>(`/orders/${id}`);

export const cancelOrder = (id: number) =>
  request<{ status: string }>(`/orders/${id}/cancel`, { method: "POST" });
```

### `src/features/orders/hooks/useOrder.ts`

```ts
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { cancelOrder, getOrder } from "../api/orders";
import { type CancelQuote, type Order, OrderError } from "../types/order";
import { quoteCancel } from "../utils/quoteCancel";

type OrderView = { order: Order; quote: CancelQuote };

export function useOrder(id: number) {
  const client = useQueryClient();
  const queryKey = ["orders", id];

  const view = useQuery({
    queryKey,
    queryFn: () => getOrder(id),
    select: (order): OrderView => ({ order, quote: quoteCancel(order, new Date()) }),
  });

  const cancel = useMutation({
    mutationFn: async (shown: OrderView) => {
      const quote = quoteCancel(shown.order, new Date()); // 1. calculate again
      if (quote.refundCents !== shown.quote.refundCents)  // 2. stop if it changed
        throw new OrderError("The refund changed. Check the new amount.");
      return cancelOrder(id);                             // 3. the server decides
    },
    onSettled: () => client.invalidateQueries({ queryKey }), // 4. load again
  });

  return { view, cancel };
}
```

### `src/features/orders/components/OrderPage.tsx`

```tsx
import { useOrder } from "../hooks/useOrder";
import { OrderError } from "../types/order";

export function OrderPage({ id }: { id: number }) {
  const { view, cancel } = useOrder(id);

  if (view.isPending) return <p>Loading...</p>;
  if (view.isError) return <p>Cannot load the order.</p>;

  const { order, quote } = view.data;
  return (
    <section>
      <h1>Order #{id}: {order.status}</h1>
      {quote.allowed && <p>Refund: ${(quote.refundCents / 100).toFixed(2)}</p>}
      <button
        disabled={!quote.allowed || cancel.isPending}
        onClick={() => cancel.mutate(view.data)}
      >
        Cancel order
      </button>
      {cancel.isError && (
        <p role="alert">
          {cancel.error instanceof OrderError ? cancel.error.message : "Try again"}
        </p>
      )}
    </section>
  );
}
```

### `src/app/main.tsx`

```tsx
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { createRoot } from "react-dom/client";

import { OrderPage } from "../features/orders/components/OrderPage";

createRoot(document.getElementById("root")!).render(
  <QueryClientProvider client={new QueryClient()}>
    <OrderPage id={1} />
  </QueryClientProvider>,
);
```
