# One folder for each process

The UI is a React app in Chromium. The main process is a Node.js app with full access to the computer.

Electron has no official folders for the logic. `main`, `preload` and `renderer` are common, and so are `ipc` and `services` in `main`. The renderer uses the React names.

The other names follow the electron-vite template: `window.api` for the bridge and `preload/index.d.ts` for its type. As in that template, use one TypeScript project for the renderer and one for the other files.

## When to use

- The team knows Node.js, and the app needs npm packages with native access.
- The UI must look the same on Windows, macOS and Linux.
- If the local logic grows, use the Hexagonal approach in `main/`. Move the rules from the service to their own file first.

## Flow

```text
RENDERER (no Node.js)         PRELOAD         MAIN (Node.js)
OrderPage -> window.api.orders -> ipcRenderer -> ipc/orders.ts -> services/orderService.ts (rules, flow)
    ^                                                                  |
    |                                                                  v
query cache                                                     db/orderStore.ts -> SQLite
```

IPC is like HTTP inside one computer. The main process is the backend, `ipc/` is the router, and the renderer is a client that you do not trust.

**Main owns the rule.** `orders:get` returns the order and the quote. `orders:cancel` receives the refund that the user saw, and main calculates it again.

## Folder hierarchy

```text
src/
├── main/
│   ├── db/
│   │   └── orderStore.ts          # database access
│   ├── ipc/
│   │   └── orders.ts              # checks the sender and the input
│   ├── services/
│   │   ├── orderService.test.ts   # test of the rules
│   │   └── orderService.ts        # rules, flow
│   ├── windows/
│   │   └── mainWindow.ts          # makes the window, blocks other pages
│   └── index.ts                   # starts the app
├── preload/
│   ├── index.d.ts                 # the type of window.api
│   └── index.ts                   # the bridge
├── renderer/
│   ├── features/
│   │   └── orders/
│   │       └── components/
│   │           └── OrderPage.tsx  # screen, no rules
│   └── main.tsx                   # starts React
└── shared/
    ├── ipcChannels.ts             # channel names for both sides
    └── orders.ts                  # types for both sides
```

**Also add, if the app needs them:** `src/renderer/components/` for shared parts, and `tests/` for wider tests.

**Larger projects also have:** automatic updates with `electron-updater`, installers with `electron-builder`, `menu.ts`, a log file, and tests in the real window with Playwright. For many tables, add a query library such as Drizzle.

## Can import

| Folder | Holds | Can import |
|---|---|---|
| `main/index.ts` | The start, and the place that connects the objects | Each folder of `main/` |
| `main/ipc/` | One handler for each message | `main/services/`, `shared/` |
| `main/services/` | Each rule | `main/db/`, `shared/`. No Electron window |
| `main/db/` | Each query | `shared/` |
| `main/windows/` | The windows and their security | Nothing of the app |
| `preload/` | The bridge, and the type of `window.api` | `shared/` |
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
export type OrderWithQuote = { order: Order; quote: CancelQuote };

export type CancelResult =
  | { ok: true }
  | { ok: false; reason: "not_found" | "not_allowed" | "refund_changed" };

// The contract between the processes. Preload and main both use it.
export interface OrdersApi {
  get(orderId: number): Promise<OrderWithQuote | null>;
  cancel(orderId: number, shownRefundCents: number): Promise<CancelResult>;
}
```

### `src/shared/ipcChannels.ts`

```ts
export const IpcChannel = {                // one list, so main and preload cannot differ
  GetOrder: "orders:get",
  CancelOrder: "orders:cancel",
} as const;
```

### `src/main/db/orderStore.ts`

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

### `src/main/services/orderService.ts`

```ts
import type { CancelQuote, CancelResult, Order, OrderWithQuote } from "../../shared/orders";
import type { OrderStore } from "../db/orderStore";

// Pure code: no Electron, no SQL. `now` is an input, so a test can use any time.
export function quoteCancel(order: Order, now: Date): CancelQuote {
  if (order.status !== "paid") return { allowed: false, refundCents: 0 };
  const hours = (now.getTime() - Date.parse(order.placedAt)) / 3_600_000;
  const percent = hours <= 24 ? 100 : 90;
  return { allowed: true, refundCents: Math.floor((order.totalCents * percent) / 100) };
}

export class OrderService {
  private readonly store: OrderStore;

  constructor(store: OrderStore) {
    this.store = store;
  }

  getOrder(orderId: number, now = new Date()): OrderWithQuote | null {
    const order = this.store.get(orderId);
    return order && { order, quote: quoteCancel(order, now) };
  }

  // The flow with several steps is here.
  cancelOrder(orderId: number, shownRefundCents: number, now = new Date()): CancelResult {
    const found = this.getOrder(orderId, now); // 1. calculate again
    if (!found) return { ok: false, reason: "not_found" };
    if (!found.quote.allowed) return { ok: false, reason: "not_allowed" };
    if (found.quote.refundCents !== shownRefundCents) // 2. stop if it changed
      return { ok: false, reason: "refund_changed" };
    this.store.save({ ...found.order, status: "cancelled" }); // 3. save
    return { ok: true };
  }
}
```

### `src/main/services/orderService.test.ts`

```ts
import { expect, test } from "vitest";

import type { Order } from "../../shared/orders";
import { quoteCancel } from "./orderService";

const order: Order = {
  id: 1, status: "paid", totalCents: 5000, placedAt: "2026-12-27T08:00:00Z",
};

test.each([
  ["2026-12-28T08:00:00Z", 5000],          // 24 hours: 100%
  ["2026-12-28T08:00:01Z", 4500],          // later: 90%
])("at %s the refund is %i cents", (now, refundCents) => {
  expect(quoteCancel(order, new Date(now))).toEqual({ allowed: true, refundCents });
});
```

### `src/main/ipc/orders.ts`

```ts
import { ipcMain, type IpcMainInvokeEvent } from "electron";

import { IpcChannel } from "../../shared/ipcChannels";
import type { OrderService } from "../services/orderService";

function checkSender(event: IpcMainInvokeEvent): void {
  if (event.senderFrame?.origin !== "app://main") throw new Error("Unknown sender");
}

function integer(value: unknown): number {
  if (!Number.isSafeInteger(value)) throw new Error("Invalid number");
  return value as number;
}

export function registerOrdersIpc(orderService: OrderService): void { // like an HTTP router
  ipcMain.handle(IpcChannel.GetOrder, (event, orderId) => {
    checkSender(event);
    return orderService.getOrder(integer(orderId));
  });
  ipcMain.handle(IpcChannel.CancelOrder, (event, orderId, shownRefundCents) => {
    checkSender(event);
    return orderService.cancelOrder(integer(orderId), integer(shownRefundCents));
  });
}
```

### `src/main/windows/mainWindow.ts`

```ts
import { join } from "node:path";

import { BrowserWindow } from "electron";

export function createMainWindow(): void {
  const window = new BrowserWindow({
    webPreferences: { preload: join(__dirname, "../preload/index.js") }, // the built file
  });

  // The window shows only the app. It cannot open a different page.
  window.webContents.setWindowOpenHandler(() => ({ action: "deny" }));
  window.webContents.on("will-navigate", (event) => event.preventDefault());

  window.loadURL("app://main/index.html");
}
```

### `src/main/index.ts`

```ts
import { join } from "node:path";
import { pathToFileURL } from "node:url";

import { app, BrowserWindow, net, protocol } from "electron";

import { OrderStore } from "./db/orderStore";
import { registerOrdersIpc } from "./ipc/orders";
import { OrderService } from "./services/orderService";
import { createMainWindow } from "./windows/mainWindow";

protocol.registerSchemesAsPrivileged([
  { scheme: "app", privileges: { standard: true, secure: true } },
]);

if (!app.requestSingleInstanceLock()) app.exit(); // only one app can use the database
app.on("second-instance", () => BrowserWindow.getAllWindows()[0]?.focus());

app.on("window-all-closed", () => {
  if (process.platform !== "darwin") app.quit();
});

app.whenReady().then(() => {
  protocol.handle("app", (request) => {    // use this, not file://
    const path = join(__dirname, "../renderer", new URL(request.url).pathname);
    return net.fetch(pathToFileURL(path).toString());
  });
  const store = new OrderStore(join(app.getPath("userData"), "orders.db"));
  registerOrdersIpc(new OrderService(store));

  createMainWindow();
  app.on("activate", () => {               // macOS: click on the icon in the Dock
    if (BrowserWindow.getAllWindows().length === 0) createMainWindow();
  });
});
```

### `src/preload/index.ts`

```ts
import { contextBridge, ipcRenderer } from "electron";

import { IpcChannel } from "../shared/ipcChannels";
import type { OrdersApi } from "../shared/orders";

const orders: OrdersApi = {                // two functions, not the full ipcRenderer
  get: (orderId) => ipcRenderer.invoke(IpcChannel.GetOrder, orderId),
  cancel: (orderId, shownRefundCents) =>
    ipcRenderer.invoke(IpcChannel.CancelOrder, orderId, shownRefundCents),
};

contextBridge.exposeInMainWorld("api", { orders });
```

### `src/preload/index.d.ts`

```ts
import type { OrdersApi } from "../shared/orders";

declare global {
  interface Window {                       // the renderer knows the type of window.api
    api: { orders: OrdersApi };
  }
}
```

### `src/renderer/features/orders/components/OrderPage.tsx`

```tsx
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

const messages = {
  not_found: "Order not found",
  not_allowed: "You cannot cancel this order",
  refund_changed: "The refund changed. Check the new amount.",
};

type OrderPageProps = { orderId: number };

export function OrderPage({ orderId }: OrderPageProps) { // no rule here: it shows the quote
  const queryClient = useQueryClient();
  const queryKey = ["orders", orderId];
  const orderQuery = useQuery({ queryKey, queryFn: () => window.api.orders.get(orderId) });
  const cancelOrderMutation = useMutation({
    mutationFn: (shownRefundCents: number) => window.api.orders.cancel(orderId, shownRefundCents),
    onSettled: () => queryClient.invalidateQueries({ queryKey }),
  });

  if (orderQuery.isPending) return <p>Loading...</p>;
  if (!orderQuery.data) return <p>Cannot load the order.</p>;

  const { order, quote } = orderQuery.data;
  return (
    <section>
      <h1>Order #{order.id}: {order.status}</h1>
      {quote.allowed && <p>Refund: ${(quote.refundCents / 100).toFixed(2)}</p>}
      <button
        disabled={!quote.allowed || cancelOrderMutation.isPending}
        onClick={() => cancelOrderMutation.mutate(quote.refundCents)}
      >
        Cancel order
      </button>
      {cancelOrderMutation.data?.ok === false && (
        <p role="alert">{messages[cancelOrderMutation.data.reason]}</p>
      )}
      {cancelOrderMutation.isError && <p role="alert">Try again</p>}
    </section>
  );
}
```

### `src/renderer/main.tsx`

```tsx
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { createRoot } from "react-dom/client";

import { OrderPage } from "./features/orders/components/OrderPage";

const queryClient = new QueryClient();

createRoot(document.getElementById("root")!).render(
  <QueryClientProvider client={queryClient}>
    <OrderPage orderId={1} />
  </QueryClientProvider>,
);
```
