# One folder for each process

The UI is a React app in the web view of the operating system. The core is a Rust program.

Tauri has no official folders for the logic. Short `commands` that call `services` are a common choice.

## When to use

- A small download is important.
- The team can write Rust for the core.
- You also want iOS and Android from the same project. Tauri 2 supports them.
- Test the UI on each operating system.

## Flow

```text
WEB VIEW                              RUST CORE
OrderPage -> api/orders.ts -> invoke  -> permission -> commands.rs -> order_service.rs (rules, flow)
    ^                                                                       |
    |                                                                       v
query cache                                                               db.rs -> SQLite
```

A Tauri command is like a route in Express. `State` is like dependency injection: Tauri gives the store to the command.

**The Rust core owns the rule.** `get_order` returns the order and the quote. `cancel_order` receives the refund that the user saw, and the core calculates it again.

## Folder hierarchy

```text
├── src/                           # UI
│   ├── features/
│   │   └── orders/
│   │       ├── api/
│   │       │   └── orders.ts      # calls the commands
│   │       └── components/
│   │           └── OrderPage.tsx  # screen, no rules
│   └── main.tsx                   # starts React
└── src-tauri/                     # core
    ├── capabilities/
    │   └── main.json              # which window can call which command
    ├── src/
    │   ├── services/
    │   │   ├── mod.rs             # lists the services
    │   │   └── order_service.rs   # rules, flow
    │   ├── commands.rs            # the "router"
    │   ├── db.rs                  # database access
    │   ├── lib.rs                 # starts the app
    │   └── models.rs              # types, errors
    └── build.rs                   # makes the permissions
```

**Also add, if the app needs them:** `src/components/` for shared parts, and `tests/`.

## Can import

| Folder | Holds | Can import |
|---|---|---|
| `src/` | The screens, with no rule | Nothing of `src-tauri/`, only its commands |
| `src-tauri/src/commands.rs` | One thin function for each call | `services/`, `models.rs`, and the type of the store in `db.rs` |
| `src-tauri/src/services/` | Each rule | `db.rs`, `models.rs`. No Tauri type |
| `src-tauri/src/db.rs` | Each query | `models.rs` |

## Good and Bad

- **Good:** the app is small, and each window gets only the commands that you permit.
- **Bad:** the team must know Rust, and each operating system has a different web view.

## Rust for a TypeScript developer

- `Result<T, E>` is a return value, not an exception. The `?` operator returns the error to the caller. In the UI, it becomes a rejected promise.
- `#[derive(...)]` and `#[tauri::command]` make code when you compile, like a decorator.
- `&` borrows a value. The caller keeps the value.

## Code

Use case: cancel an order, and show the refund first.

### `src-tauri/src/models.rs`

```rust
use serde::{Serialize, Serializer};

#[derive(Debug, Serialize)]
#[serde(rename_all = "camelCase")]         // total_cents -> totalCents in the UI
pub struct Order {
    pub id: i64,
    pub status: String,
    pub total_cents: i64,
    pub placed_at: i64,                    // Unix time, in seconds
}

#[derive(Debug, PartialEq, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct CancelQuote {
    pub allowed: bool,
    pub refund_cents: i64,
}

#[derive(Debug, Serialize)]
pub struct OrderView {
    pub order: Order,
    pub quote: CancelQuote,
}

#[derive(Debug, thiserror::Error)]
pub enum OrderError {
    #[error("Order not found")]
    NotFound,
    #[error("You cannot cancel this order")]
    NotAllowed,
    #[error("The refund changed. Check the new amount.")]
    RefundChanged,
    #[error("Try again")]
    Database(#[from] rusqlite::Error),     // `?` converts a SQL error to this
}

impl Serialize for OrderError {            // the UI receives only the text
    fn serialize<S: Serializer>(&self, serializer: S) -> Result<S::Ok, S::Error> {
        serializer.serialize_str(&self.to_string())
    }
}
```

### `src-tauri/src/db.rs`

```rust
use std::{path::Path, sync::Mutex};

use rusqlite::{Connection, OptionalExtension};

use crate::models::{Order, OrderError};

pub struct OrderStore(Mutex<Connection>);  // Mutex: one thread at a time

impl OrderStore {
    pub fn open(path: impl AsRef<Path>) -> rusqlite::Result<Self> {
        let db = Connection::open(path)?;
        db.execute_batch(
            "CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY, status TEXT NOT NULL,
                total_cents INTEGER NOT NULL, placed_at INTEGER NOT NULL)",
        )?;
        Ok(Self(Mutex::new(db)))
    }

    pub fn get(&self, id: i64) -> Result<Order, OrderError> {
        let db = self.0.lock().unwrap();
        let sql = "SELECT id, status, total_cents, placed_at FROM orders WHERE id = ?1";
        db.query_row(sql, [id], |row| {
            Ok(Order {
                id: row.get(0)?,
                status: row.get(1)?,
                total_cents: row.get(2)?,
                placed_at: row.get(3)?,
            })
        })
        .optional()?
        .ok_or(OrderError::NotFound)
    }

    pub fn save(&self, order: &Order) -> Result<(), OrderError> {
        let db = self.0.lock().unwrap();
        db.execute("UPDATE orders SET status = ?1 WHERE id = ?2", (&order.status, order.id))?;
        Ok(())
    }
}
```

### `src-tauri/src/services/order_service.rs`

```rust
use crate::db::OrderStore;
use crate::models::{CancelQuote, Order, OrderError, OrderView};

// Pure code: no Tauri, no SQL. `now` is an input, so a test can use any time.
pub fn quote_cancel(order: &Order, now: i64) -> CancelQuote {
    if order.status != "paid" {
        return CancelQuote { allowed: false, refund_cents: 0 };
    }
    let percent = if now - order.placed_at <= 24 * 3600 { 100 } else { 90 };
    CancelQuote { allowed: true, refund_cents: order.total_cents * percent / 100 }
}

pub fn get(store: &OrderStore, id: i64, now: i64) -> Result<OrderView, OrderError> {
    let order = store.get(id)?;            // `?` returns the error immediately
    let quote = quote_cancel(&order, now);
    Ok(OrderView { order, quote })
}

// The flow with several steps is here.
pub fn cancel(
    store: &OrderStore,
    id: i64,
    shown_refund_cents: i64,
    now: i64,
) -> Result<(), OrderError> {
    let OrderView { mut order, quote } = get(store, id, now)?; // 1. calculate again
    if !quote.allowed {
        return Err(OrderError::NotAllowed);
    }
    if quote.refund_cents != shown_refund_cents {              // 2. stop if it changed
        return Err(OrderError::RefundChanged);
    }
    order.status = "cancelled".into();
    store.save(&order)                                         // 3. save
}
```

### `src-tauri/src/services/mod.rs`

```rust
pub mod order_service;
```

### `src-tauri/src/commands.rs`

```rust
use std::time::{SystemTime, UNIX_EPOCH};

use tauri::State;

use crate::db::OrderStore;
use crate::models::{OrderError, OrderView};
use crate::services::order_service;

fn now() -> i64 {
    SystemTime::now().duration_since(UNIX_EPOCH).unwrap().as_secs() as i64
}

// (async): runs on a different thread, so the window does not freeze
#[tauri::command(async)]
pub fn get_order(id: i64, store: State<'_, OrderStore>) -> Result<OrderView, OrderError> {
    order_service::get(&store, id, now())
}

#[tauri::command(async)]
pub fn cancel_order(
    id: i64,
    shown_refund_cents: i64,
    store: State<'_, OrderStore>,
) -> Result<(), OrderError> {
    order_service::cancel(&store, id, shown_refund_cents, now())
}
```

### `src-tauri/src/lib.rs`

```rust
mod commands;
mod db;
mod models;
mod services;

use db::OrderStore;
use tauri::Manager;

pub fn run() {
    tauri::Builder::default()
        .setup(|app| {
            let dir = app.path().app_data_dir()?;
            std::fs::create_dir_all(&dir)?;
            app.manage(OrderStore::open(dir.join("orders.db"))?); // injected as State
            Ok(())
        })
        .invoke_handler(tauri::generate_handler![
            commands::get_order,
            commands::cancel_order
        ])
        .run(tauri::generate_context!())
        .expect("cannot start the app");
}
```

### `src-tauri/build.rs`

```rust
fn main() {
    // Without this list, every window can call every command.
    let commands = tauri_build::AppManifest::new().commands(&["get_order", "cancel_order"]);
    tauri_build::try_build(tauri_build::Attributes::new().app_manifest(commands)).unwrap();
}
```

### `src-tauri/capabilities/main.json`

```json
{
  "identifier": "main",
  "windows": ["main"],
  "permissions": ["core:default", "allow-get-order", "allow-cancel-order"]
}
```

### `src/features/orders/api/orders.ts`

```ts
import { invoke } from "@tauri-apps/api/core";

export type OrderView = {
  order: { id: number; status: "paid" | "shipped" | "cancelled" };
  quote: { allowed: boolean; refundCents: number };
};

export const getOrder = (id: number) => invoke<OrderView>("get_order", { id });

export const cancelOrder = (id: number, shownRefundCents: number) =>
  invoke<void>("cancel_order", { id, shownRefundCents });
```

### `src/features/orders/components/OrderPage.tsx`

```tsx
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { cancelOrder, getOrder } from "../api/orders";

export function OrderPage({ id }: { id: number }) { // no rule here: it shows the quote
  const client = useQueryClient();
  const queryKey = ["orders", id];
  const view = useQuery({ queryKey, queryFn: () => getOrder(id) });
  const cancel = useMutation({
    mutationFn: (shownRefundCents: number) => cancelOrder(id, shownRefundCents),
    onSettled: () => client.invalidateQueries({ queryKey }),
  });

  if (view.isPending) return <p>Loading...</p>;
  if (view.isError) return <p>Cannot load the order.</p>;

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
      {cancel.isError && <p role="alert">{String(cancel.error)}</p>}
    </section>
  );
}
```

### `src/main.tsx`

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
