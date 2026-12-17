# Security policies

How the shop identifies a guest, scopes data to it, and takes user text.
Read [api-standards](api-standards.md) for the session dependency, and [frontend configuration](frontend/configuration.md) for the same-origin proxy.

Applies to: `backend/app/session.py`, `backend/app/catalog.py`, `backend/app/cart.py`, `backend/app/orders.py`

| ID | Impact | Rule |
|---|---|---|
| `sec-guest-session-cookie` | CRITICAL | Make a guest session ID with `secrets.token_urlsafe(32)`, and send it in an HttpOnly, SameSite=Lax cookie with no Max-Age |
| `sec-scope-by-session` | CRITICAL | Filter each cart and order query by the guest session ID, and never take that ID from the request |
| `sec-escape-like` | HIGH | Escape `%`, `_` and `\` in a search term, and pass `escape="\\"` to `ilike` |

## `sec-guest-session-cookie`: Make a guest session ID with `secrets.token_urlsafe(32)`, and send it in an HttpOnly, SameSite=Lax cookie with no Max-Age (CRITICAL)

- A guessable ID lets one guest read the cart and orders of another.
- `token_urlsafe(32)` gives 256 random bits. HttpOnly keeps the ID away from page scripts.
- An unknown cookie value gets a new session, never an error.

**Incorrect (a guessable ID, a cookie with no flags):**

```python
guest = GuestSession(id=str(uuid.uuid4().int % 100000))
response.set_cookie("session_id", guest.id)
```

**Correct (`backend/app/session.py`):**

```python
guest = GuestSession(id=secrets.token_urlsafe(32))
db.add(guest)
db.commit()
response.set_cookie("session_id", guest.id, httponly=True, samesite="lax")
```

## `sec-scope-by-session`: Filter each cart and order query by the guest session ID, and never take that ID from the request (CRITICAL)

- A query by order ID alone lets a guest read the order of another guest.
- The session comes from the cookie through `guest_session`.
- A body field or a path segment can be forged.

**Incorrect (no session in the filter):**

```python
select(Order).where(Order.id == order_id)
```

**Correct (`backend/app/orders.py`, `backend/app/cart.py`):**

```python
select(Order).where(Order.session_id == guest.id)
db.get(CartLine, (guest.id, product_id))
```

## `sec-escape-like`: Escape `%`, `_` and `\` in a search term, and pass `escape="\\"` to `ilike` (HIGH)

- SQLAlchemy does not escape the wildcards `%` and `_` unless you ask.
- A search for `%` then matches every product.
- The term no longer matches as plain text.

**Incorrect (the term goes into the pattern as typed):**

```python
stmt.where(Product.name.ilike(f"%{q}%"))
```

**Correct (`backend/app/catalog.py`):**

```python
def escape_like(term: str) -> str:
    return term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")

stmt = stmt.where(Product.name.ilike(f"%{escape_like(q)}%", escape="\\"))
```

## Reference

- SQLAlchemy 2.0, `ColumnOperators.ilike`: https://docs.sqlalchemy.org/en/20/core/sqlelement.html#sqlalchemy.sql.expression.ColumnOperators.ilike
