# One folder for each process

The UI is a React app in Chromium. The main process is a Node.js app with full access to the computer.

Electron has no official folders for the logic. `ipc` and `services` are common names, and the renderer uses the React names.

## When to use

- The team knows Node.js, and the app needs npm packages with native access.
- The UI must look the same on Windows, macOS and Linux.
- If the local logic grows, use the Hexagonal approach in `main/`. Move the rules from the service to their own file first.

## Flow

```text
RENDERER (no Node.js)       PRELOAD         MAIN (Node.js)
OrderPage -> window.orders  -> ipcRenderer  -> ipc/orders.ts -> services/order-service.ts (rules, flow)
    ^                                                                 |
    |                                                                 v
query cache                                                   db/order-store.ts -> SQLite
```

IPC is like HTTP inside one computer. The main process is the backend, `ipc/` is the router, and the renderer is a client that you do not trust.

**Main owns the rule.** `orders:get` returns the order and the quote. `orders:cancel` receives the refund that the user saw, and main calculates it again.

## Folder hierarchy

```text
src/
├── main/
│   ├── db/
│   │   └── order-store.ts         # database access
│   ├── ipc/
│   │   └── orders.ts              # checks the sender and the input
│   ├── services/
│   │   └── order-service.ts       # rules, flow
│   └── index.ts                   # starts the app, opens the window
├── preload/
│   └── index.ts                   # the bridge
├── renderer/
│   ├── features/
│   │   └── orders/
│   │       └── components/
│   │           └── OrderPage.tsx  # screen, no rules
│   └── main.tsx                   # starts React
└── shared/
    └── orders.ts                  # types for both sides
```

**Also add, if the app needs them:** `src/renderer/components/` for shared parts, and `tests/`.

## Can import

| Folder | Holds | Can import |
|---|---|---|
| `main/ipc/` | One handler for each message | `main/services/`, `shared/`, and the type of the store in `main/db/` |
| `main/services/` | Each rule | `main/db/`, `shared/`. No Electron window |
| `preload/` | The bridge | `shared/` |
| `renderer/` | The screens, with no rule | `shared/`. Never `main/`, never Node.js |

## Good and Bad

- **Good:** TypeScript on both sides, and the same browser on each operating system.
- **Bad:** the app is large, because it contains Chromium and Node.js.

## Caution

- An error that crosses IPC keeps only its `message`. For an expected failure, return a result object, as `CancelResult` does.
- Do not expose the full `ipcRenderer`. Set a Content Security Policy in `index.html`.
- A bundler such as electron-vite must build `main`, `preload` and `renderer`.

## Code

Use case: cancel an order, and show the refund first.

### `src/shared/orders.ts`

```ts
export type Order = {
  id: number;
  status: "paid" | "shipped" | "cancelled";
  totalCents: number;
  placedAt: string;
};

export type CancelQuote = { allowed: boolean; refundCents: number };
export type OrderView = { order: Order; quote: CancelQuote };

export type CancelResult =
  | { ok: true }
  | { ok: false; reason: "not_found" | "not_allowed" | "refund_changed" };

export interface OrdersApi {               // the contract between the processes
  get(id: number): Promise<OrderView | null>;
  cancel(id: number, shownRefundCents: number): Promise<CancelResult>;
}
```

### `src/main/db/order-store.ts`

```ts
import { DatabaseSync } from "node:sqlite";

import type { Order } from "../../shared/orders";

export class OrderStore {
  private readonly db: DatabaseSync;

  constructor(path: string) {
    this.db = new DatabaseSync(path);
    this.db.exec(`CREATE TABLE IF NOT EXISTS orders (
      id INTEGER PRIMARY KEY, status TEXT NOT NULL,
      totalCents INTEGER NOT NULL, placedAt TEXT NOT NULL)`);
  }

  get(id: number): Order | null {
    const row = this.db.prepare("SELECT * FROM orders WHERE id = ?").get(id);
    return row ? ({ ...row } as Order) : null;
  }

  save(order: Order): void {
    this.db.prepare("UPDATE orders SET status = ? WHERE id = ?").run(order.status, order.id);
  }
}
```

### `src/main/services/order-service.ts`

```ts
import type { CancelQuote, CancelResult, Order, OrderView } from "../../shared/orders";
import type { OrderStore } from "../db/order-store";

// Pure code: no Electron, no SQL. `now` is an input, so a test can use any time.
export function quoteCancel(order: Order, now: Date): CancelQuote {
  if (order.status !== "paid") return { allowed: false, refundCents: 0 };
  const hours = (now.getTime() - Date.parse(order.placedAt)) / 3_600_000;
  const percent = hours <= 24 ? 100 : 90;
  return { allowed: true, refundCents: Math.floor((order.totalCents * percent) / 100) };
}

export function getOrder(store: OrderStore, id: number, now = new Date()): OrderView | null {
  const order = store.get(id);
  return order && { order, quote: quoteCancel(order, now) };
}

// The flow with several steps is here.
export function cancelOrder(
  store: OrderStore, id: number, shownRefundCents: number, now = new Date(),
): CancelResult {
  const view = getOrder(store, id, now);   // 1. calculate again
  if (!view) return { ok: false, reason: "not_found" };
  if (!view.quote.allowed) return { ok: false, reason: "not_allowed" };
  if (view.quote.refundCents !== shownRefundCents) // 2. stop if it changed
    return { ok: false, reason: "refund_changed" };
  store.save({ ...view.order, status: "cancelled" }); // 3. save
  return { ok: true };
}
```

### `src/main/ipc/orders.ts`

```ts
import { ipcMain, type IpcMainInvokeEvent } from "electron";

import type { OrderStore } from "../db/order-store";
import { cancelOrder, getOrder } from "../services/order-service";

function checkSender(event: IpcMainInvokeEvent): void {
  if (event.senderFrame?.origin !== "app://main") throw new Error("Unknown sender");
}

function integer(value: unknown): number {
  if (!Number.isSafeInteger(value)) throw new Error("Invalid number");
  return value as number;
}

export function registerOrdersIpc(store: OrderStore): void { // like an HTTP router
  ipcMain.handle("orders:get", (event, id) => {
    checkSender(event);
    return getOrder(store, integer(id));
  });
  ipcMain.handle("orders:cancel", (event, id, shownRefundCents) => {
    checkSender(event);
    return cancelOrder(store, integer(id), integer(shownRefundCents));
  });
}
```

### `src/main/index.ts`

```ts
import { join } from "node:path";
import { pathToFileURL } from "node:url";

import { app, BrowserWindow, net, protocol } from "electron";

import { OrderStore } from "./db/order-store";
import { registerOrdersIpc } from "./ipc/orders";

protocol.registerSchemesAsPrivileged([
  { scheme: "app", privileges: { standard: true, secure: true } },
]);

app.whenReady().then(() => {
  protocol.handle("app", (request) => {    // use this, not file://
    const path = join(__dirname, "../renderer", new URL(request.url).pathname);
    return net.fetch(pathToFileURL(path).toString());
  });
  registerOrdersIpc(new OrderStore(join(app.getPath("userData"), "orders.db")));

  const window = new BrowserWindow({
    webPreferences: { preload: join(__dirname, "../preload/index.js") },
  });
  window.loadURL("app://main/index.html");
});
```

### `src/preload/index.ts`

```ts
import { contextBridge, ipcRenderer } from "electron";

import type { OrdersApi } from "../shared/orders";

const orders: OrdersApi = {                // two functions, not the full ipcRenderer
  get: (id) => ipcRenderer.invoke("orders:get", id),
  cancel: (id, shownRefundCents) => ipcRenderer.invoke("orders:cancel", id, shownRefundCents),
};

contextBridge.exposeInMainWorld("orders", orders);
```

### `src/renderer/features/orders/components/OrderPage.tsx`

```tsx
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import type { OrdersApi } from "../../../../shared/orders";

declare global {
  interface Window { orders: OrdersApi }
}

const messages = {
  not_found: "Order not found",
  not_allowed: "You cannot cancel this order",
  refund_changed: "The refund changed. Check the new amount.",
};

export function OrderPage({ id }: { id: number }) { // no rule here: it shows the quote
  const client = useQueryClient();
  const queryKey = ["orders", id];
  const view = useQuery({ queryKey, queryFn: () => window.orders.get(id) });
  const cancel = useMutation({
    mutationFn: (shownRefundCents: number) => window.orders.cancel(id, shownRefundCents),
    onSettled: () => client.invalidateQueries({ queryKey }),
  });

  if (view.isPending) return <p>Loading...</p>;
  if (!view.data) return <p>Cannot load the order.</p>;

  const { order, quote } = view.data;
  return (
    <section>
      <h1>Order #{id}: {order.status}</h1>
      {quote.allowed && <p>Refund: ${(quote.refundCents / 100).toFixed(2)}</p>}
      <button
        disabled={!quote.allowed || cancel.isPending}
        onClick={() => cancel.mutate(quote.refundCents)}
      >
        Cancel order
      </button>
      {cancel.data?.ok === false && <p role="alert">{messages[cancel.data.reason]}</p>}
      {cancel.isError && <p role="alert">Try again</p>}
    </section>
  );
}
```

### `src/renderer/main.tsx`

```tsx
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { createRoot } from "react-dom/client";

import { OrderPage } from "./features/orders/components/OrderPage";

createRoot(document.getElementById("root")!).render(
  <QueryClientProvider client={new QueryClient()}>
    <OrderPage id={1} />
  </QueryClientProvider>,
);
```
