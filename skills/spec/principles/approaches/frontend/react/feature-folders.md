# Feature folders + query cache

React has no opinion about folders. The names here follow Bulletproof React, a popular guide. Add only the folders that the feature needs.

- **File names:** this example uses `OrderPage.tsx` and `useOrder.ts`. Bulletproof React uses `order-page.tsx` and `use-order.ts`. Real projects are split in half, so select one style.
- **`@/`:** a short name for `src/`. Set it in `tsconfig.json` and in Vite.

Feature-Sliced Design is the other common option. It puts the rule and the hook in `model/`.

## When to use

- Most of the state comes from the server. This is true for most web apps.
- Add Zustand or Redux only for shared client state, such as an editor or a cart.
- If the app already uses Redux, use RTK Query as the cache.

## Flow

```text
router -> OrderPage -> useOrder              -> api/getOrder.ts    -> lib/apiClient.ts -> HTTP API
           ^    |         |
           |    |         +--> utils/quoteCancel.ts (rules)
           |    |         ^
           |    |         |
           |    +----> useCancelOrder (flow) -> api/cancelOrder.ts -> lib/apiClient.ts -> HTTP API (rules again)
           |              |
           +-- query cache (loads the order again after each cancel)
```

Server data stays in the query cache. The quote is not state: `select` calculates it from the order.

## Folder hierarchy

```text
src/
├── app/
│   ├── providers.tsx                # query cache, error boundary
│   └── router.tsx                   # routes
├── config/
│   └── env.ts                       # settings
├── features/
│   └── orders/
│       ├── api/
│       │   ├── cancelOrder.ts       # one request in each file
│       │   └── getOrder.ts          # request, cache key
│       ├── components/
│       │   └── OrderPage.tsx        # screen
│       ├── hooks/
│       │   ├── useCancelOrder.ts    # flow
│       │   └── useOrder.ts          # reads the order, adds the quote
│       ├── types/
│       │   └── order.ts             # types, error
│       └── utils/
│           ├── quoteCancel.test.ts  # test
│           └── quoteCancel.ts       # rules
├── lib/
│   ├── apiClient.ts                 # HTTP for all features
│   └── queryClient.ts               # cache settings
├── utils/
│   └── formatCurrency.ts            # shared by all features
└── main.tsx                         # starts the app
```

**Also add, if the app needs them:** `src/components/` for parts that two features use, and `tests/` for wider tests.

**Larger projects also have:** `components/ui/` for shared buttons and forms, `zod` to check the API data, one object for all cache keys (`orderKeys`), and `msw` to imitate the API in tests.

## Can import

| Folder | Holds | Can import |
|---|---|---|
| `app/` | The routes and the providers | `features/`, `components/`, `lib/` |
| `features/<feature>/` | One feature | `components/`, `lib/`, `utils/`. Never another feature |
| `features/<feature>/utils/` | The rules | The types of the feature. No React, no HTTP |
| `components/` | Shared parts with no rule | `lib/`, `utils/` |
| `lib/` | The HTTP client and the cache settings | `config/` |
| `utils/`, `config/` | Shared helpers, the settings | Nothing of the app |

## Good and Bad

- **Good:** server data has one owner, and you can test the rules without React.
- **Bad:** you must control the cache keys and the reload yourself.

## Code

Use case: cancel an order, and show the refund first.

### `src/config/env.ts`

```ts
export const env = {
  API_URL: import.meta.env.VITE_API_URL ?? "/api",
};
```

### `src/lib/apiClient.ts`

```ts
import { env } from "@/config/env";

export class ApiError extends Error {
  readonly status: number;

  constructor(status: number) {
    super(`HTTP ${status}`);
    this.status = status;
  }
}

// One place for the base URL, the login token and HTTP errors.
export async function apiClient<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${env.API_URL}${path}`, init);
  if (!response.ok) throw new ApiError(response.status);
  return response.json();
}
```

### `src/lib/queryClient.ts`

```ts
import { QueryClient } from "@tanstack/react-query";

export const queryClient = new QueryClient(); // the cache settings go here
```

### `src/utils/formatCurrency.ts`

```ts
const usd = new Intl.NumberFormat("en-US", { style: "currency", currency: "USD" });

export const formatCurrency = (cents: number) => usd.format(cents / 100);
```

### `src/features/orders/types/order.ts`

```ts
export type Order = {
  id: number;
  status: "paid" | "shipped" | "cancelled";
  totalCents: number;
  placedAt: string;
};

export type CancelQuote = { allowed: boolean; refundCents: number };
export type OrderWithQuote = { order: Order; quote: CancelQuote };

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

### `src/features/orders/utils/quoteCancel.test.ts`

```ts
import { expect, test } from "vitest";

import type { Order } from "../types/order";
import { quoteCancel } from "./quoteCancel";

const order: Order = {
  id: 1, status: "paid", totalCents: 5000, placedAt: "2026-12-27T08:00:00Z",
};

test.each([
  ["2026-12-28T08:00:00Z", 5000],          // 24 hours: 100%
  ["2026-12-28T08:00:01Z", 4500],          // later: 90%
])("at %s the refund is %i cents", (now, refundCents) => {
  expect(quoteCancel(order, new Date(now))).toEqual({ allowed: true, refundCents });
});

test("you cannot cancel a shipped order", () => {
  expect(quoteCancel({ ...order, status: "shipped" }, new Date()).allowed).toBe(false);
});
```

### `src/features/orders/api/getOrder.ts`

```ts
import { queryOptions } from "@tanstack/react-query";

import { apiClient } from "@/lib/apiClient";
import type { Order } from "../types/order";

export const getOrder = (orderId: number) => apiClient<Order>(`/orders/${orderId}`);

// The cache key and the fetch function stay together.
export const getOrderQueryOptions = (orderId: number) =>
  queryOptions({ queryKey: ["orders", orderId], queryFn: () => getOrder(orderId) });
```

### `src/features/orders/api/cancelOrder.ts`

```ts
import { ApiError, apiClient } from "@/lib/apiClient";
import { OrderError } from "../types/order";

export async function cancelOrder(orderId: number): Promise<void> {
  try {
    await apiClient(`/orders/${orderId}/cancel`, { method: "POST" });
  } catch (error) {
    if (error instanceof ApiError && error.status === 409)
      throw new OrderError("Order already shipped");
    throw error;
  }
}
```

### `src/features/orders/hooks/useOrder.ts`

```ts
import { useQuery } from "@tanstack/react-query";

import { getOrderQueryOptions } from "../api/getOrder";
import type { OrderWithQuote } from "../types/order";
import { quoteCancel } from "../utils/quoteCancel";

export const useOrder = (orderId: number) =>
  useQuery({
    ...getOrderQueryOptions(orderId),
    select: (order): OrderWithQuote => ({ order, quote: quoteCancel(order, new Date()) }),
  });
```

### `src/features/orders/hooks/useCancelOrder.ts`

```ts
import { useMutation, useQueryClient } from "@tanstack/react-query";

import { cancelOrder } from "../api/cancelOrder";
import { getOrderQueryOptions } from "../api/getOrder";
import { OrderError, type OrderWithQuote } from "../types/order";
import { quoteCancel } from "../utils/quoteCancel";

// The flow with several steps is here.
export function useCancelOrder(orderId: number) {
  const queryClient = useQueryClient();
  const { queryKey } = getOrderQueryOptions(orderId);

  return useMutation({
    mutationFn: async (shown: OrderWithQuote) => {
      const quote = quoteCancel(shown.order, new Date()); // 1. calculate again
      if (quote.refundCents !== shown.quote.refundCents)  // 2. stop if it changed
        throw new OrderError("The refund changed. Check the new amount.");
      await cancelOrder(orderId);                         // 3. the server decides
    },
    onSettled: () => queryClient.invalidateQueries({ queryKey }), // 4. load again
  });
}
```

### `src/features/orders/components/OrderPage.tsx`

```tsx
import { formatCurrency } from "@/utils/formatCurrency";
import { useCancelOrder } from "../hooks/useCancelOrder";
import { useOrder } from "../hooks/useOrder";
import { OrderError } from "../types/order";

type OrderPageProps = { orderId: number };

export function OrderPage({ orderId }: OrderPageProps) {
  const orderQuery = useOrder(orderId);
  const cancelOrderMutation = useCancelOrder(orderId);

  if (orderQuery.isPending) return <p>Loading...</p>;
  if (orderQuery.isError) return <p>Cannot load the order.</p>;

  const { order, quote } = orderQuery.data;
  const { error } = cancelOrderMutation;
  return (
    <section>
      <h1>Order #{order.id}: {order.status}</h1>
      {quote.allowed && <p>Refund: {formatCurrency(quote.refundCents)}</p>}
      <button
        disabled={!quote.allowed || cancelOrderMutation.isPending}
        onClick={() => cancelOrderMutation.mutate(orderQuery.data)}
      >
        Cancel order
      </button>
      {error && (
        <p role="alert">{error instanceof OrderError ? error.message : "Try again"}</p>
      )}
    </section>
  );
}
```

### `src/app/router.tsx`

```tsx
import { createBrowserRouter, useParams } from "react-router";

import { OrderPage } from "@/features/orders/components/OrderPage";

function OrderRoute() {                    // the route only reads the URL
  const { orderId } = useParams();
  return <OrderPage orderId={Number(orderId)} />;
}

export const router = createBrowserRouter([
  { path: "/orders/:orderId", element: <OrderRoute /> },
]);
```

### `src/app/providers.tsx`

```tsx
import { QueryClientProvider } from "@tanstack/react-query";
import type { PropsWithChildren } from "react";
import { ErrorBoundary } from "react-error-boundary";

import { queryClient } from "@/lib/queryClient";

export function AppProviders({ children }: PropsWithChildren) {
  return (                                 // ErrorBoundary: for an error that no code expects
    <ErrorBoundary fallback={<p>Something went wrong.</p>}>
      <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
    </ErrorBoundary>
  );
}
```

### `src/main.tsx`

```tsx
import { createRoot } from "react-dom/client";
import { RouterProvider } from "react-router/dom";

import { AppProviders } from "@/app/providers";
import { router } from "@/app/router";

createRoot(document.getElementById("root")!).render(
  <AppProviders>
    <RouterProvider router={router} />
  </AppProviders>,
);
```
