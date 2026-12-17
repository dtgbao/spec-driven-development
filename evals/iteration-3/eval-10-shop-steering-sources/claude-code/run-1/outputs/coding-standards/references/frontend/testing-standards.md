# Frontend testing standards

How the tests in `frontend/tests/` render, query and name.
Read [backend testing](../backend/testing-standards.md) for the backend suite.

Applies to: `frontend/tests/**/*.ts`, `frontend/tests/**/*.tsx`

| ID | Impact | Rule |
|---|---|---|
| `fe-test-component-in-jsdom` | HIGH | Test one component at a time in jsdom with Testing Library, and pass its data as props |
| `fe-test-query-by-role` | MEDIUM | Query by role or label first, then by text, and never by CSS class |
| `fe-test-shared-fixtures` | MEDIUM | Import the products and address Ada from `tests/fixtures.ts` |
| `fe-test-case-id` | MEDIUM | Start the title of a test that covers a spec case with `TC-<N>:` |

## `fe-test-component-in-jsdom`: Test one component at a time in jsdom with Testing Library, and pass its data as props (HIGH)

- A page needs the network and the Next.js runtime, and a component needs neither.
- Components take props, so a test builds the data and renders it.

**Incorrect (a mocked fetch around a page):**

```tsx
vi.stubGlobal("fetch", vi.fn(async () => new Response(JSON.stringify(orders))));
render(<OrdersPage />);
```

**Correct (`frontend/tests/order-list.test.tsx`):**

```tsx
render(<OrderList orders={[order(7, "25.00")]} />);
expect(screen.getByText("Order #7")).toBeTruthy();
```

## `fe-test-query-by-role`: Query by role or label first, then by text, and never by CSS class (MEDIUM)

- The Testing Library docs put `getByRole` first, because it matches what a user and a screen reader see.
- A class query breaks when the styling changes.

**Incorrect (a class query):**

```tsx
container.querySelector("button.bg-neutral-900");
```

**Correct (`frontend/tests/add-to-cart-button.test.tsx`):**

```tsx
screen.getByRole("button", { name: "Add to cart" });
screen.getByLabelText("Street");
```

## `fe-test-shared-fixtures`: Import the products and address Ada from `tests/fixtures.ts` (MEDIUM)

- The fixtures mirror the backend catalog, so a case reads the same in both suites.
- A product written in the test drifts from the backend data.

**Incorrect (a product written in the test):**

```tsx
const mug = { id: 1, name: "Mug", price: "12.5", stock: 5 };
```

**Correct (`frontend/tests/add-to-cart-button.test.tsx`):**

```tsx
import { jug, mug } from "./fixtures";
```

## `fe-test-case-id`: Start the title of a test that covers a spec case with `TC-<N>:` (MEDIUM)

- The ID links the test to its case in the spec.
- A test with no spec case gets a plain behavior title.

**Incorrect (no case ID):**

```tsx
it("shows Required for an empty street", () => {
```

**Correct (`frontend/tests/checkout-form.test.tsx`):**

```tsx
it("TC-17: an empty street shows Required below Street", () => {
```

## Reference

- Testing Library, About Queries (priority): https://testing-library.com/docs/queries/about/#priority
