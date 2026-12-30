# Authentication

First ask if the app needs its own passwords. A login service or the login of the framework has these safeguards already.

## Store passwords with a slow hash

A copy of the database gives all passwords. A fast hash, such as SHA-256, permits billions of guesses each second.

**Incorrect (fast, and equal passwords give equal hashes):**

```python
import hashlib


def store(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()


def matches(stored: str, password: str) -> bool:
    return stored == store(password)
```

**Correct (a slow hash with its own salt):**

```python
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

hasher = PasswordHasher()


def store(password: str) -> str:
    return hasher.hash(password)


def matches(stored: str, password: str) -> bool:
    try:
        return hasher.verify(stored, password)
    except VerifyMismatchError:
        return False
```

```typescript
import { randomBytes, scryptSync, timingSafeEqual } from "node:crypto";

const COST = { N: 2 ** 17, r: 8, p: 1, maxmem: 256 * 1024 * 1024 };

function store(password: string): string {
  const salt = randomBytes(16);
  return `${salt.toString("hex")}:${scryptSync(password, salt, 32, COST).toString("hex")}`;
}

function matches(stored: string, password: string): boolean {
  const [salt, hash] = stored.split(":").map((part) => Buffer.from(part, "hex"));
  return timingSafeEqual(hash, scryptSync(password, salt, 32, COST));
}
```

In a server, use the asynchronous `scrypt`, because one call blocks the event loop.

**Prove it:** store the same password two times. The two values are different, and both match. The value starts with the name of a slow hash, or has its salt.

Reference: [OWASP: Password Storage](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html)

## Give one answer for a wrong name and a wrong password

A person tries a list of addresses. A different text, status or time shows which ones have an account.

**Incorrect (the text shows that the account does not exist):**

```python
def login(email: str, password: str) -> str:
    user = users.get(email)
    if user is None:
        return "No account with this email"
    return "Welcome" if matches(user, password) else "Wrong password"
```

**Correct (the same text and the same work):**

```python
NOBODY = store("a password that nobody has")


def login(email: str, password: str) -> str:
    user = users.get(email)
    correct = matches(user or NOBODY, password)
    return "Welcome" if user and correct else "Wrong email or password"
```

```typescript
const NOBODY = store("a password that nobody has");

function login(email: string, password: string): string {
  const user = users.get(email);
  const correct = matches(user ?? NOBODY, password);
  return user && correct ? "Welcome" : "Wrong email or password";
}
```

**Prove it:** the login with an unknown email and the login with a wrong password give the same status, text and headers. A counter shows that both calls ran the slow hash. Do the same for the password reset and the registration.

Reference: [OWASP: Authentication and Error Messages](https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html#authentication-and-error-messages)

## Limit the attempts

A program tries thousands of passwords, or passwords that leaked from another site.

**Incorrect (no limit):**

```python
def try_login(email: str, password: str, now: float) -> bool:
    return matches(users[email], password)
```

**Correct (5 failures for one account in 15 minutes):**

```python
LIMIT, WINDOW = 5, 15 * 60
failures: dict[str, list[float]] = {}


def try_login(email: str, password: str, now: float) -> bool:
    recent = [t for t in failures.get(email, []) if now - t < WINDOW]
    if len(recent) >= LIMIT:
        raise PermissionError("too many attempts")
    if matches(users[email], password):
        failures.pop(email, None)
        return True
    failures[email] = [*recent, now]
    return False
```

```typescript
const LIMIT = 5;
const WINDOW = 15 * 60;
const failures = new Map<string, number[]>();

function tryLogin(email: string, password: string, now: number): boolean {
  const recent = (failures.get(email) ?? []).filter((t) => now - t < WINDOW);
  if (recent.length >= LIMIT) throw new Error("too many attempts");
  if (matches(users.get(email)!, password)) {
    failures.delete(email);
    return true;
  }
  failures.set(email, [...recent, now]);
  return false;
}
```

If the app runs in more than one copy, the counter goes into a shared store. A limit for only the account lets a stranger lock a user out. So keep it short, and add a limit for the address of the caller.

**Prove it:** send 5 wrong passwords, then the correct one. The app refuses it with 429. After the time ends, the correct password works.

Reference: [OWASP: Protect Against Automated Attacks](https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html#protect-against-automated-attacks)

## Also

- Offer a second factor or a passkey. Ask for it before a change of the email, the password or the payment data.
- Permit long passwords and each character. bcrypt reads only 72 bytes, so refuse more bytes with a clear message.
- A changed password ends all other sessions of the user.
- An old table with fast hashes: hash the old value again with the slow hash, and change it at the next login.
