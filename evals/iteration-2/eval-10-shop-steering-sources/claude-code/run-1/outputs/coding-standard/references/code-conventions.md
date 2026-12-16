# Code conventions

Where code goes, how modules are named and how imports look, in both parts of the repository. `tsconfig.json` sets strict TypeScript. No formatter or linter config exists.

| ID | Impact | Rule |
|---|---|---|
| `code-lib-logic-no-react` | HIGH | Put price, cart and address logic in `frontend/lib/` as plain functions with no React |
| `code-feature-module` | MEDIUM | Make one backend module for each feature with its own `APIRouter` |
| `code-import-alias` | MEDIUM | Import across frontend folders with the `@/` alias |
| `code-absolute-app-imports` | MEDIUM | Import backend code with `from app.<module> import`, in three groups |
| `code-component-exports` | MEDIUM | Export a component by name, and use a default export only for a Next.js route file |
| `code-exact-versions` | MEDIUM | Pin each dependency to an exact version |

## `code-lib-logic-no-react`: Put price, cart and address logic in `frontend/lib/` as plain functions with no React

**Impact:** HIGH. Vitest tests `lib/` with no browser and no render. Logic in a component needs jsdom, and it is easy to copy.

**Evidence:** `frontend/lib/cart.ts:4-5`, `frontend/lib/address.ts:3-9`, `.specs/shop-core/requirements.md:14`, `.specs/shop-core/design.md:55`

**Incorrect (a subtotal in the component):**

```tsx
<span>{formatUsd(Number(l.unit_price) * 100 * l.quantity)}</span>
```

**Correct (a pure function, which the component calls):**

```ts
export const lineSubtotal = (line: CartLine) => toCents(line.unit_price) * line.quantity;
```

```tsx
<span>{formatUsd(lineSubtotal(l))}</span>
```

## `code-feature-module`: Make one backend module for each feature with its own `APIRouter`

**Impact:** MEDIUM. A route in `main.py` or in another feature's module makes the feature hard to find and the diff hard to review.

**Evidence:** `backend/app/main.py:3-9`, `backend/app/cart.py:10`, https://fastapi.tiangolo.com/tutorial/bigger-applications/

**Incorrect (a route on `app` in `main.py`):**

```python
@app.get("/wishlist")
def wishlist(): ...
```

**Correct (a module with `router = APIRouter()`, included in `main.py`):**

```python
# backend/app/orders.py
router = APIRouter()

# backend/app/main.py
from app import cart, catalog, checkout, orders
app.include_router(orders.router)
```

## `code-import-alias`: Import across frontend folders with the `@/` alias

**Impact:** MEDIUM. A relative path like `../../lib/money` breaks when a file moves. The alias works in the app and in Vitest.

**Evidence:** `frontend/tsconfig.json:17`, `frontend/vitest.config.ts:7`, `frontend/components/CartView.tsx:1-5`

**Incorrect (a relative path across folders):**

```tsx
import { formatUsd } from "../../lib/money";
```

**Correct (the alias, and `import type` for a type; a file in the same folder may use `./`, as `tests/` does for `./fixtures`):**

```tsx
import { formatUsd, toCents } from "@/lib/money";
import type { Cart } from "@/lib/types";
```

## `code-absolute-app-imports`: Import backend code with `from app.<module> import`, in three groups

**Impact:** MEDIUM. Tests and Alembic import `app.*` with `pythonpath = .`. A relative import fails when a module runs as `python -m app.seed`.

**Evidence:** `backend/app/cart.py:1-8`, `backend/pytest.ini:2`, `backend/app/seed.py:56-58`

**Incorrect (relative imports, and one block):**

```python
from .db import get_db
from sqlalchemy import select
from fastapi import APIRouter
```

**Correct (standard library, then third party, then `app`, with a blank line between the groups):**

```python
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import CartLine, GuestSession, Product
```

## `code-component-exports`: Export a component by name, and use a default export only for a Next.js route file

**Impact:** MEDIUM. A default export gets any name at the import. Next.js needs a default export for `page.tsx` and `layout.tsx` and for nothing else.

**Evidence:** `frontend/components/CartView.tsx:13`, `frontend/components/AddToCartButton.tsx:8`, `frontend/app/layout.tsx:6`, https://nextjs.org/docs/15/app/api-reference/file-conventions/page

**Incorrect (a default export in `components/`):**

```tsx
export default function OrderList({ orders }: { orders: Order[] }) { ... }
```

**Correct (a named export, with the props type inline for 1 or 2 props and `type Props` for 3 or more):**

```tsx
export function AddToCartButton({ productId, stock }: { productId: number; stock: number }) { ... }

type Props = { cart: Cart; onQuantity: (productId: number, quantity: number) => void; onRemove: (productId: number) => void };
export function CartView({ cart, onQuantity, onRemove }: Props) { ... }
```

The file name is the component name in PascalCase: `CartView.tsx`. The shadcn files in `components/ui/` are lowercase, as the CLI makes them.

## `code-exact-versions`: Pin each dependency to an exact version

**Impact:** MEDIUM. A range lets a new install change the versions that the docs of this skill were checked against.

**Evidence:** `backend/requirements.txt:1-8`, `frontend/package.json:11-36`, `.specs/shop-core/design.md:63`

**Incorrect (a range):**

```json
"next": "^15.3.1"
```

**Correct (`==` in `requirements.txt`, no `^` or `~` in `package.json`):**

```
fastapi==0.115.12
```

```json
"next": "15.3.1"
```
