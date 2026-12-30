# Sessions and tokens

A session or a token replaces the password after the login. Who has it is the user.

## Let the app select the algorithm of a JWT

The token says which algorithm signed it. If the app trusts that, or does not check the signature, a person writes a token for any user.

**Incorrect (reads the token with no check):**

```python
import jwt


def user_of(token: str) -> str:
    return jwt.decode(token, options={"verify_signature": False})["sub"]
```

**Correct (one algorithm, one issuer, one audience, and an end):**

```python
import jwt


def user_of(token: str) -> str:
    claims = jwt.decode(
        token,
        KEY,
        algorithms=["HS256"],
        issuer="https://login.example.com",
        audience="loans-api",
        options={"require": ["exp", "iss", "aud", "sub"]},
    )
    return claims["sub"]
```

```typescript
import { jwtVerify } from "jose";

async function userOf(token: string): Promise<string> {
  const { payload } = await jwtVerify(token, KEY, {
    algorithms: ["HS256"],
    issuer: "https://login.example.com",
    audience: "loans-api",
    requiredClaims: ["exp", "sub"],
  });
  return payload.sub!;
}
```

**Prove it:** send four tokens: a changed `sub`, the algorithm `none` with no signature, an old `exp`, and the audience of another app. Each one gives 401.

Reference: [RFC 8725: JSON Web Token Best Current Practices](https://www.rfc-editor.org/rfc/rfc8725.html)

## Make a link token random, short and for one use

A link for a password reset is a login. A person guesses a short code, finds the token in a copy of the database, or uses an old link again.

**Incorrect (can be guessed, never ends, works many times):**

```python
import random


def new_token(user_id: int, now: float) -> str:
    token = str(random.randint(0, 9999))
    db.execute("INSERT INTO resets VALUES (?, ?, ?)", (token, user_id, now + 3600))
    return token


def use_token(token: str, now: float) -> int | None:
    row = db.execute("SELECT user_id FROM resets WHERE token = ?", (token,)).fetchone()
    return row[0] if row else None
```

**Correct (256 random bits, only the hash is stored, and one statement uses it):**

```python
import hashlib
import secrets


def digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def new_token(user_id: int, now: float) -> str:
    token = secrets.token_urlsafe(32)
    db.execute("INSERT INTO resets VALUES (?, ?, ?)", (digest(token), user_id, now + 3600))
    return token


def use_token(token: str, now: float) -> int | None:
    row = db.execute(
        "DELETE FROM resets WHERE token = ? AND ends > ? RETURNING user_id", (digest(token), now)
    ).fetchone()
    return row[0] if row else None
```

```typescript
import { createHash, randomBytes } from "node:crypto";

const digest = (token: string) => createHash("sha256").update(token).digest("hex");

function newToken(userId: number, now: number): string {
  const token = randomBytes(32).toString("base64url");
  db.prepare("INSERT INTO resets VALUES (?, ?, ?)").run(digest(token), userId, now + 3600);
  return token;
}

function useToken(token: string, now: number): number | undefined {
  const row = db.prepare("DELETE FROM resets WHERE token = ? AND ends > ? RETURNING user_id").get(digest(token), now);
  return row?.user_id as number | undefined;
}
```

A fast hash is correct here, because nobody can guess 256 random bits.

**Prove it:** use the link two times: the second time fails. Use a link after one hour: it fails. The value in the table does not work as a token.

Reference: [OWASP: Forgot Password](https://cheatsheetseries.owasp.org/cheatsheets/Forgot_Password_Cheat_Sheet.html)

## Refuse a change that another site starts

The browser sends the session cookie also when another site submits a form to the app. So that site changes data as the user.

**Incorrect (the cookie is the only check):**

```python
def accepts(method: str, headers: dict[str, str]) -> bool:
    return True
```

**Correct (a request that changes data must come from the app itself):**

```python
OWN_ORIGIN = "https://loans.example.com"


def accepts(method: str, headers: dict[str, str]) -> bool:
    if method in ("GET", "HEAD", "OPTIONS"):
        return True
    site = headers.get("sec-fetch-site")
    if site is not None:
        return site == "same-origin"
    return headers.get("origin") == OWN_ORIGIN
```

```typescript
const OWN_ORIGIN = "https://loans.example.com";

function accepts(method: string, headers: Headers): boolean {
  if (["GET", "HEAD", "OPTIONS"].includes(method)) return true;
  const site = headers.get("sec-fetch-site");
  if (site !== null) return site === "same-origin";
  return headers.get("origin") === OWN_ORIGIN;
}
```

If the framework has its own protection, use that one. This check needs a `GET` that never changes data.

**Prove it:** send a `POST` with a valid cookie and `Sec-Fetch-Site: cross-site`. The answer is 403, and nothing changed. A `POST` with no origin at all also gives 403.

Reference: [OWASP: Cross-Site Request Forgery Prevention](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html)

## Also

- Set the session cookie as `__Host-session=…; Path=/; Secure; HttpOnly; SameSite=Lax`.
- Make a new session ID at the login. The logout deletes the session on the server, not only the cookie.
- A session ends after a time with no use, and also after a fixed time.
- A JWT works until its end, also after a logout. Give it minutes, or keep a list of ended tokens.
- Do not keep a token in `localStorage`: each script of the page can read it.
