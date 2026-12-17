# Backend error handling

What a route does when a row is missing or a write must be undone.
Read [api-standards](../api-standards.md) for the status codes and the message form.

Applies to: `backend/app/**/*.py`

| ID | Impact | Rule |
|---|---|---|
| `be-err-missing-row` | HIGH | Return 404 with "<thing> not found: <id>" when a route reads a row by ID and finds none |
| `be-err-rollback-before-raise` | HIGH | Call `db.rollback()` before you raise a refusal after a write in the same request |

## `be-err-missing-row`: Return 404 with "<thing> not found: <id>" when a route reads a row by ID and finds none (HIGH)

- A `None` that is used as a row raises `AttributeError`, and the client gets a 500.
- The client can not tell a missing line from a server fault.
- The texts in use are "product not found: 9999" and "line not in cart: 2".

**Incorrect (no check before use):**

```python
line = db.get(CartLine, (guest.id, product_id))
line.quantity = body.quantity
```

**Correct (`backend/app/cart.py`, `remove_line`):**

```python
line = db.get(CartLine, (guest.id, product_id))
if line is None:
    raise HTTPException(404, f"line not in cart: {product_id}")
```

## `be-err-rollback-before-raise`: Call `db.rollback()` before you raise a refusal after a write in the same request (HIGH)

- A refused checkout must leave the stock, the cart and the orders as they were.
- Without the call, the undo depends on the session close that follows.
- The rollback also undoes the stock of lines that passed before the refused line.

**Incorrect (raise with the stock update still pending):**

```python
if result.rowcount == 0:
    raise HTTPException(409, f"not enough stock: {name}")
```

**Correct (`backend/app/checkout.py`):**

```python
if result.rowcount == 0:
    db.rollback()
    raise HTTPException(409, f"not enough stock: {name}")
```
