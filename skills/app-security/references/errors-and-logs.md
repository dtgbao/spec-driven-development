# Errors and logs

An error tells a stranger how the app works. A log tells the team what a stranger did. Do not mix the two.

## Refuse when a check fails

The service for the rights is down, and the code continues. So an error opens the door.

**Incorrect (an error gives access):**

```python
def can_open(member_id: int, room: str) -> bool:
    try:
        return rights.allows(member_id, room)
    except Exception:
        return True
```

**Correct (only a clear yes gives access):**

```python
def can_open(member_id: int, room: str) -> bool:
    try:
        return rights.allows(member_id, room) is True
    except ConnectionError:
        log.warning("rights service not reachable")
        return False
```

```typescript
function canOpen(memberId: number, room: string): boolean {
  try {
    return rights.allows(memberId, room) === true;
  } catch {
    log.warn("rights service not reachable");
    return false;
  }
}
```

**Prove it:** the test makes the service fail. The answer is 503 or 403, and the door stays closed. If an error stops a change in the middle, the data is as before.

Reference: [OWASP Top 10: Mishandling of Exceptional Conditions](https://top10.owasp.org/2025/A10_2025-Mishandling_of_Exceptional_Conditions/)

## Show a number, and log the reason

The text of an error has table names, paths and sometimes a password.

**Incorrect (the user gets the text of the error):**

```python
def error_answer(error: Exception) -> dict:
    return {"status": 500, "message": str(error)}
```

**Correct (the user gets a number for the support):**

```python
import uuid


def error_answer(error: Exception) -> dict:
    number = str(uuid.uuid4())
    log.error("unexpected error %s", number, exc_info=error)
    return {"status": 500, "message": f"Something went wrong. Number: {number}"}
```

```typescript
import { randomUUID } from "node:crypto";

function errorAnswer(error: unknown) {
  const number = randomUUID();
  log.error("unexpected error", { number, error });
  return { status: 500, message: `Something went wrong. Number: ${number}` };
}
```

One handler does this for the full app. The debug mode of the framework is off in the production.

**Prove it:** the test makes the database fail. The answer has no name of a table, a file or a class. The log has the number and the reason.

Reference: [OWASP: Error Handling](https://cheatsheetseries.owasp.org/cheatsheets/Error_Handling_Cheat_Sheet.html)

## Write fields, not text, into the log

A name with a line break writes a second, false line. A logged request has the password.

**Incorrect (the input is a part of the line):**

```python
def login_line(body: dict, ok: bool) -> str:
    return f"login ok={ok} request={body['email']} {body['password']}"
```

**Correct (named fields, and a format that encodes them):**

```python
import json


def login_line(body: dict, ok: bool) -> str:
    return json.dumps({"event": "login", "ok": ok, "email": body["email"]})
```

```typescript
function loginLine(body: { email: string; password: string }, ok: boolean): string {
  return JSON.stringify({ event: "login", ok, email: body.email });
}
```

**Prove it:** log in with the email `a@example.com\nlogin ok=True`. The log has one line. Search the log of the full test run for the test password: it is not there.

Reference: [OWASP: Logging](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html)

## Also

- Log each login, each refused access, each change of rights and each export: who, what, when, from where, and the result.
- Never log a password, a token, a cookie, a full card number or a health fact. Write an ID.
- The people who can change the app cannot change its log. Send it to another place.
- Name the events that need an alert, for example many refused requests of one account.
