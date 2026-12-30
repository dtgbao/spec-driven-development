# Access control

A login says who the person is. It does not say what the person can read or change.

## Put the owner into the query

A person changes the ID in the address and gets the item of somebody else. The login check passes, because the person has an account.

**Incorrect (each member can read each invoice):**

```python
def get_invoice(member_id: int, invoice_id: int):
    row = db.execute("SELECT id, total FROM invoices WHERE id = ?", (invoice_id,)).fetchone()
    if row is None:
        raise NotFound
    return row
```

**Correct (an item of another member does not exist for this member):**

```python
def get_invoice(member_id: int, invoice_id: int):
    row = db.execute(
        "SELECT id, total FROM invoices WHERE id = ? AND member_id = ?", (invoice_id, member_id)
    ).fetchone()
    if row is None:
        raise NotFound
    return row
```

```typescript
function getInvoice(memberId: number, invoiceId: number) {
  const row = db.prepare("SELECT id, total FROM invoices WHERE id = ? AND member_id = ?").get(invoiceId, memberId);
  if (!row) throw new NotFound();
  return row;
}
```

**Prove it:** member A asks for an invoice of member B. The answer is the same 404 as for an ID that does not exist. Do the same for change, delete, list, export and each job that takes an ID.

Reference: [OWASP: Insecure Direct Object Reference Prevention](https://cheatsheetseries.owasp.org/cheatsheets/Insecure_Direct_Object_Reference_Prevention_Cheat_Sheet.html)

## Refuse a route that has no rule

Somebody adds a route and forgets the check. With a list of protected routes, the new route is open.

**Incorrect (a new route is open):**

```python
PROTECTED = {"DELETE /members": {"admin"}}


def can_call(role: str, route: str) -> bool:
    return route not in PROTECTED or role in PROTECTED[route]
```

**Correct (a new route is closed until it has a rule):**

```python
RULES = {"GET /loans": {"member", "admin"}, "DELETE /members": {"admin"}}


def can_call(role: str, route: str) -> bool:
    return role in RULES.get(route, set())
```

```typescript
const RULES = new Map([
  ["GET /loans", new Set(["member", "admin"])],
  ["DELETE /members", new Set(["admin"])],
]);

function canCall(role: string, route: string): boolean {
  return RULES.get(route)?.has(role) ?? false;
}
```

**Prove it:** a test reads all routes of the app and calls each one with no login. Only the routes of a short public list answer.

Reference: [OWASP: Authorization](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html)

## Save only the fields that the caller can set

A person adds a field to the request, such as `role` or `price`. The app saves each field that it gets.

**Incorrect (the request sets any column):**

```python
def update_profile(user: dict, body: dict) -> dict:
    return {**user, **body}
```

**Correct (the app names the fields):**

```python
EDITABLE = {"name", "city"}


def update_profile(user: dict, body: dict) -> dict:
    if unknown := body.keys() - EDITABLE:
        raise ValueError(f"unknown fields: {sorted(unknown)}")
    return {**user, **body}
```

```typescript
const EDITABLE = new Set(["name", "city"]);

function updateProfile(user: Record<string, unknown>, body: Record<string, unknown>) {
  const unknown = Object.keys(body).filter((key) => !EDITABLE.has(key));
  if (unknown.length > 0) throw new Error(`unknown fields: ${unknown}`);
  return { ...user, ...body };
}
```

**Prove it:** send `{"name": "Ann", "role": "admin"}`. The answer is 422, and the role stays the same.

Reference: [OWASP: Mass Assignment](https://cheatsheetseries.owasp.org/cheatsheets/Mass_Assignment_Cheat_Sheet.html)

## Also

- The server calculates a price, a discount and a total again from its own data. A hidden field of a form is user input.
- Take the user and the tenant from the session, never from the body or the address.
- A random ID makes guessing difficult. It does not replace the check of the owner.
- For more than one tenant, put the tenant filter in one place that each query uses.
- Check the right again when a background job runs, if the right can change before that.
