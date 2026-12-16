## Report (delta since review-1.md)

## ⚠️ Conditionally Approved

- 🟡 [P2-1] [Medium] README omits dependency install steps
- 🟡 [P2-2] [Medium] Cart page catches all errors and shows [object Object]
- 🟡 [P2-3] [Medium] Orders page has no error handler
- 🔵 [P3-1] [Low] Checkout empties cart with legacy db.query
- 🔵 [P3-2] [Low] Possible Duplicated Code: error detail to text
- ⚪ [P4-1] [Nit] New PATCH 404 tests have no TC number · New
- ⚪ [P4-2] [Nit] Product and not-found pages skip the page layout
- ⚪ [P4-3] [Nit] Out of stock on product page not red-600
- ⚪ [P4-4] [Nit] Order tests build private order data

### 🟡 [P2-1] [Medium] README omits dependency install steps
- **Description:** README.md still says to run alembic 'with `.venv` active' but never says how to create the venv or run `pip install -r requirements.txt`, and it has no `npm install` before `npm run dev`. The intent's success criterion asks that the README take a reader through starting Postgres, migrating, seeding, starting both servers and running the tests. A reader on a fresh clone cannot do these steps from the README.
- **Impact:** A reviewer who follows the README on a fresh clone fails at `alembic upgrade head` and has to guess the setup steps.
- **Recommended Fix:**
```diff
--- a/README.md
+++ b/README.md
@@ -12,3 +12,9 @@
-2. Migrate and seed the database (from `backend/`, with `.venv` active):
+2. Install the backend, then migrate and seed the database (from `backend/`):
 
    ```
+   python3.12 -m venv .venv && . .venv/bin/activate
+   pip install -r requirements.txt
    alembic upgrade head
    python -m app.seed
    ```
@@ -24,3 +30,4 @@
    ```
+   npm install
    npm run dev
    ```
```
- **Decision:** fix, in task 13

### 🟡 [P2-2] [Medium] Cart page catches all errors and shows [object Object]
- **Description:** The cart page catches every error with a cast (lines 13 and 21) and shows String(detail), so a 422 list detail shows '[object Object]' and a real bug (TypeError) shows as page text and does not reach the error boundary. This breaks err-catch-apierror-only ('catch ApiError only. Rethrow every other error') and err-describe-detail ('A list of Pydantic errors shows as the joined msg values') of error-handling.md; line 13 is the exact 'Incorrect' example of that rule.
- **Impact:** The shopper sees '[object Object]' or an internal error text on the cart page, and developers do not see real bugs.
- **Recommended Fix:**
```diff
--- a/frontend/lib/api.ts
+++ b/frontend/lib/api.ts
@@ -10,0 +11,6 @@
+
+export function describe(detail: unknown): string {
+  if (typeof detail === "string") return detail;
+  if (Array.isArray(detail)) return detail.map((d) => d?.msg ?? String(d)).join(", ");
+  return "Request failed";
+}
--- a/frontend/app/cart/page.tsx
+++ b/frontend/app/cart/page.tsx
@@ -5 +5 @@
-import { api } from "@/lib/api";
+import { ApiError, api, describe } from "@/lib/api";
@@ -13 +13,4 @@
-    api<Cart>("/cart").then(setCart, (e) => setError(String(e.detail ?? e.message)));
+    api<Cart>("/cart").then(setCart, (e) => {
+      if (e instanceof ApiError) setError(describe(e.detail));
+      else throw e;
+    });
@@ -20,3 +23,4 @@
     } catch (e) {
-      setError(String((e as { detail?: unknown; message: string }).detail ?? (e as Error).message));
+      if (e instanceof ApiError) setError(describe(e.detail));
+      else throw e;
     }
```
- **Decision:** fix, in task 19

### 🟡 [P2-3] [Medium] Orders page has no error handler
- **Description:** api<Order[]>("/orders").then(setOrders) has no rejection handler, so a failed call leaves the page with only the heading and an unhandled ApiError rejection. This breaks err-catch-apierror-only of error-handling.md, which names this exact line as its second 'Incorrect' example ('or no catch at all').
- **Impact:** When the backend fails, the shopper sees an empty 'Orders' page with no message and cannot tell an error from a slow load.
- **Recommended Fix:**
```diff
--- a/frontend/app/orders/page.tsx
+++ b/frontend/app/orders/page.tsx
@@ -5 +5 @@
-import { api } from "@/lib/api";
+import { ApiError, api, describe } from "@/lib/api";
@@ -9,5 +9,10 @@
   const [orders, setOrders] = useState<Order[] | null>(null);
+  const [error, setError] = useState<string | null>(null);
 
   useEffect(() => {
-    api<Order[]>("/orders").then(setOrders);
+    api<Order[]>("/orders").then(setOrders, (e) => {
+      if (e instanceof ApiError) setError(describe(e.detail));
+      else throw e;
+    });
   }, []);
@@ -17,2 +22,3 @@
       <h1 className="text-2xl font-semibold">Orders</h1>
+      {error && <p className="text-red-600">{error}</p>}
       {orders && <OrderList orders={orders} />}
```
- **Decision:** fix, in task 22

### 🔵 [P3-1] [Low] Checkout empties cart with legacy db.query
- **Description:** The cart delete uses db.query(CartLine).filter(...).delete(), the legacy Query API. This breaks data-select-style of data-access.md ('Query with select() and db.execute or db.scalars. Do not use db.query'), which cites this line as the old form.
- **Impact:** Two query styles in one transaction make the most critical route harder to read.
- **Recommended Fix:**
```diff
--- a/backend/app/checkout.py
+++ b/backend/app/checkout.py
@@ -4 +4 @@
-from sqlalchemy import select, update
+from sqlalchemy import delete, select, update
@@ -56 +56 @@
-    db.query(CartLine).filter(CartLine.session_id == session_id).delete()
+    db.execute(delete(CartLine).where(CartLine.session_id == session_id))
```
- **Decision:** fix later: a note in tasks.md

### 🔵 [P3-2] [Low] Possible Duplicated Code: error detail to text
- **Description:** Possible Duplicated Code: three files turn an error detail into text in three ways (checkout/page.tsx:9-13 describe, cart/page.tsx:13 and :21, AddToCartButton.tsx:16), and AddToCartButton shows 'HTTP 422' for a list detail, not the joined msg values that err-describe-detail requires. describe() is pure logic in a page, not in frontend/lib/ as code-logic-in-lib asks.
- **Impact:** The same backend error shows different text on different pages.
- **Recommended Fix:**
```diff
--- a/frontend/components/AddToCartButton.tsx
+++ b/frontend/components/AddToCartButton.tsx
@@ -5 +5 @@
-import { ApiError, api } from "@/lib/api";
+import { ApiError, api, describe } from "@/lib/api";
@@ -16 +16 @@
-      if (e instanceof ApiError) setMessage(typeof e.detail === "string" ? e.detail : e.message);
+      if (e instanceof ApiError) setMessage(describe(e.detail));
--- a/frontend/app/checkout/page.tsx
+++ b/frontend/app/checkout/page.tsx
@@ -6,8 +6,2 @@
-import { ApiError, api } from "@/lib/api";
+import { ApiError, api, describe } from "@/lib/api";
 import type { Order, ShippingAddress } from "@/lib/types";
-
-function describe(detail: unknown): string {
-  if (typeof detail === "string") return detail;
-  if (Array.isArray(detail)) return detail.map((d) => d?.msg ?? String(d)).join(", ");
-  return "Checkout failed";
-}
```
- **Decision:** fix later: a note in tasks.md

### ⚪ [P4-1] [Nit] New PATCH 404 tests have no TC number
- **Description:** The two tests added for the 404 fix, test_unknown_product_is_404 (:57) and test_line_not_in_cart_is_404 (:63), are the only pytest names in backend/tests without the test_tc<N>_ prefix. This breaks test-case-id-in-name of testing-standards.md ('Start each test name with its TC number from the spec: test_tc<N>_'); design.md has no TC for the PATCH 404 rows yet (last is TC-80), so the spec needs two new TC entries too.
- **Impact:** A reviewer cannot trace the two PATCH 404 tests to an acceptance criterion, so the coverage of the Error Handling rows is invisible.
- **Recommended Fix:**
```diff
--- a/backend/tests/test_cart_quantity.py
+++ b/backend/tests/test_cart_quantity.py
@@ -57 +57 @@
-def test_unknown_product_is_404(client, catalog):
+def test_tc81_set_unknown_product_is_404(client, catalog):
@@ -63 +63 @@
-def test_line_not_in_cart_is_404(client, catalog):
+def test_tc82_set_line_not_in_cart_is_404(client, catalog):
(and add TC-81 'Set product 999 -> 404 "product not found: 999"' and TC-82 'Set Coffee Mug on an empty cart -> 404 "line not in cart: 1"' to design.md Testing Strategy)
```
- **Decision:** won't fix: style nits, not worth a change now

### ⚪ [P4-2] [Nit] Product and not-found pages skip the page layout
- **Description:** The product page uses <main className="mx-auto max-w-3xl p-6"> without 'grid gap-4', and not-found.tsx:2 has no <main> wrapper at all. This breaks style-page-layout of styling.md ('Wrap each page in <main className="mx-auto grid max-w-3xl gap-4 p-6">').
- **Impact:** The product page and the not-found page have different spacing from the other pages.
- **Recommended Fix:**
```diff
--- a/frontend/app/products/[id]/page.tsx
+++ b/frontend/app/products/[id]/page.tsx
@@ -11 +11 @@
-    <main className="mx-auto max-w-3xl p-6">
+    <main className="mx-auto grid max-w-3xl gap-4 p-6">
--- a/frontend/app/products/[id]/not-found.tsx
+++ b/frontend/app/products/[id]/not-found.tsx
@@ -2 +2,5 @@
-  return <p className="p-6">Product not found</p>;
+  return (
+    <main className="mx-auto grid max-w-3xl gap-4 p-6">
+      <p>Product not found</p>
+    </main>
+  );
```
- **Decision:** won't fix: style nits, not worth a change now

### ⚪ [P4-3] [Nit] Out of stock on product page not red-600
- **Description:** ProductDetail shows 'Out of stock' in plain text, while ProductList.tsx:16 shows it in red-600. This breaks style-neutral-palette of styling.md ('Use red-600 for errors and out-of-stock text').
- **Impact:** The out-of-stock state looks different on the list and on the product page.
- **Recommended Fix:**
```diff
--- a/frontend/components/ProductDetail.tsx
+++ b/frontend/components/ProductDetail.tsx
@@ -11 +11,5 @@
-      <p>{product.stock === 0 ? "Out of stock" : `In stock: ${product.stock}`}</p>
+      {product.stock === 0 ? (
+        <p className="text-red-600">Out of stock</p>
+      ) : (
+        <p>{`In stock: ${product.stock}`}</p>
+      )}
```
- **Decision:** won't fix: style nits, not worth a change now

### ⚪ [P4-4] [Nit] Order tests build private order data
- **Description:** order-list.test.tsx:7-12 and order-confirmation.test.tsx:8 build order objects inline, with a hand-typed Coffee Mug line, and do not take them from tests/fixtures.ts. This breaks test-shared-fixtures of testing-standards.md ('Take test data from the shared fixtures ... tests/fixtures.ts in the frontend').
- **Impact:** A change of the mug fixture does not reach the order tests, so their values can drift.
- **Recommended Fix:**
```diff
--- a/frontend/tests/fixtures.ts
+++ b/frontend/tests/fixtures.ts
@@ -1 +1 @@
-import type { CartLine, Product, ShippingAddress } from "@/lib/types";
+import type { CartLine, Order, Product, ShippingAddress } from "@/lib/types";
@@ -20,0 +21,7 @@
+
+export function order(id: number, total: string, created_at = "2026-12-15T10:00:00Z"): Order {
+  return {
+    ...ada, id, created_at, total,
+    lines: [{ product_id: mug.id, name: mug.name, unit_price: mug.price, quantity: 2 }],
+  };
+}
--- a/frontend/tests/order-list.test.tsx
+++ b/frontend/tests/order-list.test.tsx
@@ -3,12 +3,2 @@
 import { OrderList } from "@/components/OrderList";
-import type { Order } from "@/lib/types";
-import { ada } from "./fixtures";
-
-function order(id: number, total: string, created_at = "2026-12-15T10:00:00Z"): Order {
-  return {
-    ...ada, id, created_at, total,
-    lines: [{ product_id: 1, name: "Coffee Mug", unit_price: "12.50", quantity: 2 }],
-  };
-}
+import { order } from "./fixtures";
```
- **Decision:** won't fix: style nits, not worth a change now
