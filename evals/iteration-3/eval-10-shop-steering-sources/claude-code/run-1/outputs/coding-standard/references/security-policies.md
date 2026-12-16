# Security policies

The guest session, the money flow and input handling. The shop has no accounts and no secrets in the code.

| ID | Impact | Rule |
|---|---|---|
| `sec-session-scope` | CRITICAL | Scope every cart and order query to guest_session, and never take the owner from the request |
| `sec-server-side-money` | CRITICAL | Compute the charge on the server from database prices, and accept only the address at checkout |
| `sec-session-cookie` | CRITICAL | Make the session ID with secrets.token_urlsafe(32), and set it as an HttpOnly, SameSite=Lax cookie |
| `sec-like-escape` | HIGH | Escape %, _ and \ in a search term before ILIKE, and pass escape |

## `sec-session-scope`: Scope every cart and order query to guest_session, and never take the owner from the request

**Impact:** CRITICAL. A guest sees only its own cart and orders. The session ID comes from the cookie through `Depends(guest_session)`. A `session_id` in a body, a path or a query would let one guest read another's orders.

**Incorrect (the owner comes from the request):**

```python
@router.get("/orders")
def list_orders(session_id: str, db: Session = Depends(get_db)):
    ... .where(Order.session_id == session_id)
```

**Correct (the owner comes from the dependency):**

```python
@router.get("/orders", response_model=list[OrderOut])
def list_orders(guest: GuestSession = Depends(guest_session), db: Session = Depends(get_db)):
    orders = db.scalars(select(Order).where(Order.session_id == guest.id)...)
```

## `sec-server-side-money`: Compute the charge on the server from database prices, and accept only the address at checkout

**Impact:** CRITICAL. A price or total from the client can be forged. `POST /checkout` takes a `ShippingAddress` and nothing else, sums `Product.price` from the database, and passes that `Decimal` to `charge`.

**Incorrect (the total comes from the client):**

```python
class CheckoutBody(ShippingAddress):
    total: Money
```

**Correct (the total is a server value):**

```python
total += price * quantity
...
if not charge(total):
    db.rollback()
    raise HTTPException(402, "payment failed")
```

## `sec-session-cookie`: Make the session ID with secrets.token_urlsafe(32), and set it as an HttpOnly, SameSite=Lax cookie

**Impact:** CRITICAL. `token_urlsafe(32)` is 256 random bits (43 characters). `random` and `uuid4` are not for secrets. The cookie has no `Max-Age`. An unknown ID is not trusted: the backend makes a new session with an empty cart.

**Incorrect (a guessable ID and a cookie that JavaScript can read):**

```python
guest = GuestSession(id=str(random.randint(0, 10**9)))
response.set_cookie("session_id", guest.id)
```

**Correct (a random ID and a safe cookie):**

```python
guest = db.get(GuestSession, sid) if sid else None
if guest is None:
    guest = GuestSession(id=secrets.token_urlsafe(32))
    db.add(guest)
    db.commit()
    response.set_cookie("session_id", guest.id, httponly=True, samesite="lax")
```

## `sec-like-escape`: Escape %, _ and \ in a search term before ILIKE, and pass escape

**Impact:** HIGH. A user term must match as plain text. `%` and `_` are wildcards in `LIKE`, and a search for `%` must return an empty list, not all products.

**Incorrect (the raw term in the pattern):**

```python
stmt = stmt.where(Product.name.ilike(f"%{q}%"))
```

**Correct (an escaped term and an escape character):**

```python
def escape_like(term: str) -> str:
    return term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


stmt = stmt.where(Product.name.ilike(f"%{escape_like(q)}%", escape="\\"))
```

## Reference

- Python 3.12, the secrets module: https://docs.python.org/3.12/library/secrets.html
- FastAPI, response cookies: https://fastapi.tiangolo.com/advanced/response-cookies/
- SQLAlchemy 2.0, ColumnOperators.ilike: https://docs.sqlalchemy.org/en/20/core/sqlelement.html#sqlalchemy.sql.expression.ColumnOperators.ilike
