# Security policies

Guest session, data ownership and user text. The same-origin proxy is in `routing.md`.

| ID | Impact | Rule |
|---|---|---|
| `sec-guest-session-cookie` | CRITICAL | Make a session ID with `secrets.token_urlsafe(32)`. Set it as an HttpOnly, SameSite=Lax cookie. Replace an unknown ID with a new session. |
| `sec-scope-by-session` | CRITICAL | Filter each cart and order query by `guest.id` from the `guest_session` dependency. Never take the owner from the request. |
| `sec-escape-like` | HIGH | Escape `\`, `%` and `_` in user text before an `ILIKE` search. |

## `sec-guest-session-cookie`: Make a session ID with `secrets.token_urlsafe(32)`. Set it as an HttpOnly, SameSite=Lax cookie. Replace an unknown ID with a new session.

**Impact:** CRITICAL. The session ID is the only secret. A guessable ID lets one visitor read or buy with another cart. A script-readable cookie leaks it.
**Evidence:** `backend/app/session.py:10-18`, `.specs/shop-core/design.md:19`

**Incorrect (guessable ID, script can read the cookie, unknown ID is trusted):**

```python
guest = GuestSession(id=str(uuid.uuid4().int))
response.set_cookie("session_id", guest.id)
```

**Correct (256 random bits, HttpOnly, SameSite=Lax, no Max-Age):**

```python
sid = request.cookies.get("session_id")
guest = db.get(GuestSession, sid) if sid else None
if guest is None:
    guest = GuestSession(id=secrets.token_urlsafe(32))
    db.add(guest)
    db.commit()
    response.set_cookie("session_id", guest.id, httponly=True, samesite="lax")
```

## `sec-scope-by-session`: Filter each cart and order query by `guest.id` from the `guest_session` dependency. Never take the owner from the request.

**Impact:** CRITICAL. An owner ID from the body or URL lets a visitor read the orders of another visitor.
**Evidence:** `backend/app/orders.py:14-18`, `backend/app/cart.py:11-14`

**Incorrect (owner comes from the request):**

```python
@router.get("/orders")
def list_orders(session_id: str, db: Session = Depends(get_db)):
    return db.scalars(select(Order).where(Order.session_id == session_id)).all()
```

**Correct (owner comes from the cookie, through the dependency):**

```python
@router.get("/orders", response_model=list[OrderOut])
def list_orders(guest: GuestSession = Depends(guest_session), db: Session = Depends(get_db)):
    orders = db.scalars(
        select(Order).where(Order.session_id == guest.id).order_by(Order.created_at.desc(), Order.id.desc())
    ).all()
```

## `sec-escape-like`: Escape `\`, `%` and `_` in user text before an `ILIKE` search.

**Impact:** HIGH. A raw `%` or `_` in the search term acts as a wildcard. The search for `%` then returns every product.
**Evidence:** `backend/app/catalog.py:12-13`, `backend/app/catalog.py:31`

**Incorrect (raw term in the pattern):**

```python
stmt = stmt.where(Product.name.ilike(f"%{q}%"))
```

**Correct (escaped, with an escape character):**

```python
def escape_like(term: str) -> str:
    return term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")

stmt = stmt.where(Product.name.ilike(f"%{escape_like(q)}%", escape="\\"))
```

## Open

- Cookie `Secure` flag: `session.py` does not set it. Decide when a production deploy exists.
- Dependency audit: no audit step, no `SECURITY.md`.
