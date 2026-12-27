# Feature folders + query cache

The folder names are the same as React. Expo Router adds one rule: `src/app` contains only routes.

## When to use

- The team knows React and needs iOS and Android from one codebase.
- Use an optimistic update only when the server almost always accepts the action.
- Do not show a payment or a refund as done before the server confirms it. This example shows only the status early.

## Flow

```text
orders/[id].tsx (route) -> OrderScreen -> useOrder (flow) -> api/orders.ts -> HTTP API (rules again)
                               ^            |      |
                               |            |      +------> utils/quoteCancel.ts (rules)
                               |            v
                               +------ query cache <- AppState, network events
```

A phone has slow networks, so this example uses an **optimistic update**. The flow applies the rule first. Then the screen shows `cancelled`, and goes back if the server refuses.

## Folder hierarchy

```text
src/
├── app/
│   ├── _layout.tsx              # providers, navigation
│   └── orders/
│       └── [id].tsx             # route only
├── features/
│   └── orders/
│       ├── api/
│       │   └── orders.ts        # HTTP
│       ├── components/
│       │   └── OrderScreen.tsx  # screen
│       ├── hooks/
│       │   └── useOrder.ts      # flow, optimistic update
│       ├── types/
│       │   └── order.ts         # types, error
│       └── utils/
│           └── quoteCancel.ts   # rules
└── lib/
    └── query-client.ts          # native events
```

**Also add, if the app needs them:** `src/components/` for parts that two features use, and `tests/`.

## Can import

| Folder | Holds | Can import |
|---|---|---|
| `app/` | One line for each screen | `features/`, `lib/` |
| `features/<feature>/` | One feature | `components/`, `lib/`. Never another feature |
| `features/<feature>/utils/` | The rules | The types of the feature. No React, no HTTP |
| `components/` | Shared parts with no rule | `lib/` |

## Good and Bad

- **Good:** you can share `types/` and `utils/` with a React web app without changes.
- **Bad:** an optimistic update can show a wrong status for a short time.

## Caution

- offline, TanStack Query stops the mutation and sends it later. If the user closes the app first, the mutation is lost. To keep it, add a persister and a default mutation function.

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
  const res = await fetch(`${process.env.EXPO_PUBLIC_API_URL}${path}`, init);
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
    onMutate: async (shown: OrderView) => {
      const quote = quoteCancel(shown.order, new Date()); // 1. calculate again
      if (quote.refundCents !== shown.quote.refundCents)  // 2. stop if it changed
        throw new OrderError("The refund changed. Check the new amount.");
      await client.cancelQueries({ queryKey });           // 3. optimistic update
      client.setQueryData<Order>(queryKey, { ...shown.order, status: "cancelled" });
    },
    mutationFn: () => cancelOrder(id),                    // 4. the server decides
    onError: (_error, shown) => client.setQueryData(queryKey, shown.order), // go back
    onSettled: () => client.invalidateQueries({ queryKey }), // 5. load again
  });

  return { view, cancel };
}
```

### `src/features/orders/components/OrderScreen.tsx`

```tsx
import { Button, Text, View } from "react-native";

import { useOrder } from "../hooks/useOrder";
import { OrderError } from "../types/order";

export function OrderScreen({ id }: { id: number }) {
  const { view, cancel } = useOrder(id);

  if (view.isPending) return <Text>Loading...</Text>;
  if (view.isError) return <Text>Cannot load the order.</Text>;

  const { order, quote } = view.data;
  return (
    <View>
      <Text>Order #{id}: {order.status}</Text>
      {quote.allowed && <Text>Refund: ${(quote.refundCents / 100).toFixed(2)}</Text>}
      <Button
        title="Cancel order"
        disabled={!quote.allowed || cancel.isPending}
        onPress={() => cancel.mutate(view.data)}
      />
      {cancel.isError && (
        <Text accessibilityRole="alert">
          {cancel.error instanceof OrderError ? cancel.error.message : "Try again"}
        </Text>
      )}
    </View>
  );
}
```

### `src/lib/query-client.ts`

```ts
import { focusManager, onlineManager, QueryClient } from "@tanstack/react-query";
import * as Network from "expo-network";
import { AppState } from "react-native";

export const queryClient = new QueryClient();

// A phone has no window focus event. Connect the native events one time.
AppState.addEventListener("change", (state) => focusManager.setFocused(state === "active"));

onlineManager.setEventListener((setOnline) => {
  const update = (state: Network.NetworkState) => setOnline(!!state.isConnected);
  void Network.getNetworkStateAsync().then(update);
  const subscription = Network.addNetworkStateListener(update);
  return () => subscription.remove();
});
```

### `src/app/_layout.tsx`

```tsx
import { QueryClientProvider } from "@tanstack/react-query";
import { Stack } from "expo-router";

import { queryClient } from "../lib/query-client";

export default function RootLayout() {
  return (
    <QueryClientProvider client={queryClient}>
      <Stack />
    </QueryClientProvider>
  );
}
```

### `src/app/orders/[id].tsx`

```tsx
import { useLocalSearchParams } from "expo-router";

import { OrderScreen } from "../../features/orders/components/OrderScreen";

export default function OrderRoute() {     // the route only reads the URL
  const { id } = useLocalSearchParams<{ id: string }>();
  return <OrderScreen id={Number(id)} />;
}
```
