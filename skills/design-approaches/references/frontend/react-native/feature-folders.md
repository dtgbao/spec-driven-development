# Feature folders + query cache

The folder names are the same as React, but a full screen goes in `screens/` and its name ends with `Screen`. Expo Router adds one rule: `src/app` contains only routes.

Expo selects this router for new projects. Most older projects use React Navigation directly, with a `navigation/` folder.

## When to use

- The team knows React and needs iOS and Android from one codebase.
- Use an optimistic update only when the server almost always accepts the action.
- Do not show a payment or a refund as done before the server confirms it. This example shows only the status early.

## Flow

```text
orders/[orderId].tsx -> OrderScreen -> useOrder              -> api/getOrder.ts    -> lib/apiClient.ts -> HTTP API
      (route)            ^     |          |
                         |     |          +--> utils/quoteCancel.ts (rules)
                         |     |          ^
                         |     |          |
                         |     +-----> useCancelOrder (flow) -> api/cancelOrder.ts -> lib/apiClient.ts -> HTTP API (rules again)
                         |                |
                         +--- query cache (optimistic update, loads again) <- AppState, network events
```

A phone has slow networks, so this example uses an **optimistic update**. The flow applies the rule first. Then the screen shows `cancelled`, and goes back if the server refuses.

## Folder hierarchy

```text
src/
├── app/
│   ├── _layout.tsx                  # providers, navigation, error boundary
│   └── orders/
│       └── [orderId].tsx            # route only
├── features/
│   └── orders/
│       ├── api/
│       │   ├── cancelOrder.ts       # one request in each file
│       │   └── getOrder.ts          # request, cache key
│       ├── hooks/
│       │   ├── useCancelOrder.ts    # flow, optimistic update
│       │   └── useOrder.ts          # reads the order, adds the quote
│       ├── screens/
│       │   └── OrderScreen.tsx      # screen
│       ├── types/
│       │   └── order.ts             # types, error
│       └── utils/
│           ├── quoteCancel.test.ts  # test
│           └── quoteCancel.ts       # rules
├── lib/
│   ├── apiClient.ts                 # HTTP for all features
│   └── queryClient.ts               # cache, native events
└── utils/
    └── formatCurrency.ts            # shared by all features
```

**Also add, if the app needs them:** `src/components/` for parts that two features use, and `tests/` for wider tests.

**Larger projects also have:** `StyleSheet.create` or a style library, `components/` for the shared UI, and MMKV storage to keep the cache when the app closes.

## Can import

| Folder | Holds | Can import |
|---|---|---|
| `app/` | One line for each screen | `features/`, `lib/` |
| `features/<feature>/` | One feature | `components/`, `lib/`, `utils/`. Never another feature |
| `features/<feature>/utils/` | The rules | The types of the feature. No React, no HTTP |
| `components/` | Shared parts with no rule | `lib/`, `utils/` |
| `lib/` | The HTTP client and the cache settings | Nothing of the app |
| `utils/` | Shared helpers | Nothing of the app |

## Good and Bad

- **Good:** you can share `types/` and `utils/` with a React web app without changes.
- **Bad:** an optimistic update can show a wrong status for a short time.

## Caution

- Offline, TanStack Query stops the mutation and sends it later. If the user closes the app first, the mutation is lost. To keep it, add a persister and a default mutation function.

## Code

Use case: cancel an order, and show the refund first.

### `src/lib/apiClient.ts`

```ts
export class ApiError extends Error {
  readonly status: number;

  constructor(status: number) {
    super(`HTTP ${status}`);
    this.status = status;
  }
}

// One place for the base URL, the login token and HTTP errors.
export async function apiClient<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${process.env.EXPO_PUBLIC_API_URL}${path}`, init);
  if (!response.ok) throw new ApiError(response.status);
  return response.json();
}
```

### `src/lib/queryClient.ts`

```ts
import NetInfo from "@react-native-community/netinfo";
import { focusManager, onlineManager, QueryClient } from "@tanstack/react-query";
import { AppState } from "react-native";

export const queryClient = new QueryClient();

// A phone has no window focus event. Connect the native events one time.
AppState.addEventListener("change", (state) => focusManager.setFocused(state === "active"));

onlineManager.setEventListener((setOnline) =>
  NetInfo.addEventListener((state) => setOnline(!!state.isConnected)),
);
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
    onMutate: async (shown: OrderWithQuote) => {
      const quote = quoteCancel(shown.order, new Date()); // 1. calculate again
      if (quote.refundCents !== shown.quote.refundCents)  // 2. stop if it changed
        throw new OrderError("The refund changed. Check the new amount.");
      await queryClient.cancelQueries({ queryKey });      // 3. optimistic update
      queryClient.setQueryData(queryKey, { ...shown.order, status: "cancelled" });
    },
    mutationFn: () => cancelOrder(orderId),               // 4. the server decides
    onError: (_error, shown) => queryClient.setQueryData(queryKey, shown.order), // go back
    onSettled: () => queryClient.invalidateQueries({ queryKey }), // 5. load again
  });
}
```

### `src/features/orders/screens/OrderScreen.tsx`

```tsx
import { Pressable, Text, View } from "react-native";

import { formatCurrency } from "@/utils/formatCurrency";
import { useCancelOrder } from "../hooks/useCancelOrder";
import { useOrder } from "../hooks/useOrder";
import { OrderError } from "../types/order";

type OrderScreenProps = { orderId: number };

export function OrderScreen({ orderId }: OrderScreenProps) {
  const orderQuery = useOrder(orderId);
  const cancelOrderMutation = useCancelOrder(orderId);

  if (orderQuery.isPending) return <Text>Loading...</Text>;
  if (orderQuery.isError) return <Text>Cannot load the order.</Text>;

  const { order, quote } = orderQuery.data;
  const { error } = cancelOrderMutation;
  return (
    <View>
      <Text>Order #{order.id}: {order.status}</Text>
      {quote.allowed && <Text>Refund: {formatCurrency(quote.refundCents)}</Text>}
      <Pressable
        accessibilityRole="button"
        disabled={!quote.allowed || cancelOrderMutation.isPending}
        onPress={() => cancelOrderMutation.mutate(orderQuery.data)}
      >
        <Text>Cancel order</Text>
      </Pressable>
      {error && (
        <Text accessibilityRole="alert">
          {error instanceof OrderError ? error.message : "Try again"}
        </Text>
      )}
    </View>
  );
}
```

### `src/app/_layout.tsx`

```tsx
import { QueryClientProvider } from "@tanstack/react-query";
import { Stack } from "expo-router";

import { queryClient } from "@/lib/queryClient";

export { ErrorBoundary } from "expo-router"; // for an error that no code expects

export default function RootLayout() {
  return (
    <QueryClientProvider client={queryClient}>
      <Stack />
    </QueryClientProvider>
  );
}
```

### `src/app/orders/[orderId].tsx`

```tsx
import { useLocalSearchParams } from "expo-router";

import { OrderScreen } from "@/features/orders/screens/OrderScreen";

export default function OrderRoute() {     // the route only reads the URL
  const { orderId } = useLocalSearchParams<{ orderId: string }>();
  return <OrderScreen orderId={Number(orderId)} />;
}
```
