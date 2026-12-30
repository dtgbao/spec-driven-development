# Secrets and encryption

A secret is a password, a key or a token that a program uses. Each one that is in the code is also in each copy of the repository.

## Stop the start if a secret is missing

A default value for local work reaches the production. Then each reader of the code knows the key.

**Incorrect (the default works everywhere):**

```python
import os


def signing_key() -> str:
    return os.environ.get("SIGNING_KEY", "dev-secret")
```

**Correct (no key, no start):**

```python
import os


def signing_key() -> str:
    key = os.environ.get("SIGNING_KEY", "")
    if len(key) < 32:
        raise RuntimeError("SIGNING_KEY needs 32 characters or more. See the README")
    return key
```

```typescript
function signingKey(): string {
  const key = process.env.SIGNING_KEY ?? "";
  if (key.length < 32) throw new Error("SIGNING_KEY needs 32 characters or more. See the README");
  return key;
}
```

An environment variable is better than code, and a secret store is better than a variable: it has rights, a log and a rotation. Read the secret one time at the start. The example file of the repository has the names only.

**Prove it:** start the app with no `SIGNING_KEY`. It stops with the name of the variable, and prints no value.

Reference: [OWASP: Secrets Management](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html)

## Check the signature of a webhook

The address of a webhook is public. A person sends "invoice 7 is paid", or sends an old message again.

**Incorrect (believes the body):**

```python
import json


def read_event(body: bytes, sent: str, signature: str, now: float) -> dict:
    return json.loads(body)
```

**Correct (the raw bytes and the time are signed):**

```python
import hashlib
import hmac
import json


def read_event(body: bytes, sent: str, signature: str, now: float) -> dict:
    expected = hmac.new(KEY, sent.encode() + b"." + body, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, signature) or abs(now - int(sent)) > 300:
        raise PermissionError("wrong signature")
    return json.loads(body)
```

```typescript
import { createHmac, timingSafeEqual } from "node:crypto";

function readEvent(body: Buffer, sent: string, signature: string, now: number) {
  const expected = createHmac("sha256", KEY).update(`${sent}.`).update(body).digest();
  const given = Buffer.from(signature, "hex");
  if (given.length !== expected.length || !timingSafeEqual(given, expected) || !(Math.abs(now - Number(sent)) <= 300)) {
    throw new Error("wrong signature");
  }
  return JSON.parse(body.toString());
}
```

The sender decides the form of the signature. Use the library of the sender if it has one. Store the ID of each event, because the same message can arrive again in the 5 minutes. `==` for a secret shows by its time how many characters are correct.

**Prove it:** send a changed body, no signature, and a correct message that is 10 minutes old. Each one gives 401. The same event two times changes the data one time.

Reference: [GitHub: Validating webhook deliveries](https://docs.github.com/en/webhooks/using-webhooks/validating-webhook-deliveries)

## Encrypt with a method that also finds a change

Base64 is not encryption. Encryption alone hides the value, but a person can still change it. Use a library with authenticated encryption.

**Incorrect (each person can read it):**

```python
import base64


def hide(text: str) -> bytes:
    return base64.b64encode(text.encode())


def show(data: bytes) -> str:
    return base64.b64decode(data).decode()
```

**Correct (needs the key, and refuses changed data):**

```python
from cryptography.fernet import Fernet


def hide(text: str) -> bytes:
    return Fernet(FERNET_KEY).encrypt(text.encode())


def show(data: bytes) -> str:
    return Fernet(FERNET_KEY).decrypt(data).decode()
```

```typescript
import { createCipheriv, createDecipheriv, randomBytes } from "node:crypto";

function hide(text: string): Buffer {
  const nonce = randomBytes(12);
  const cipher = createCipheriv("aes-256-gcm", AES_KEY, nonce);
  const data = Buffer.concat([cipher.update(text, "utf8"), cipher.final()]);
  return Buffer.concat([nonce, cipher.getAuthTag(), data]);
}

function show(data: Buffer): string {
  const decipher = createDecipheriv("aes-256-gcm", AES_KEY, data.subarray(0, 12), { authTagLength: 16 });
  decipher.setAuthTag(data.subarray(12, 28));
  return Buffer.concat([decipher.update(data.subarray(28)), decipher.final()]).toString("utf8");
}
```

The key is not in the database and not in its backup. For passwords, use a slow hash and not encryption.

**Prove it:** read the column directly: it does not have the text. Change one byte: the app refuses the value.

Reference: [OWASP: Cryptographic Storage](https://cheatsheetseries.owasp.org/cheatsheets/Cryptographic_Storage_Cheat_Sheet.html)

## Also

- A secret that was in a commit is public. Replace it at its service first. The removal from the history comes later.
- Each environment has its own keys. The test environment never has a key of the production.
- Give a key a version, so that the app can read old data after a change of the key.
- Use random values of the system: `secrets` in Python, `node:crypto` in Node. `random` and `Math.random()` can be calculated.
- A key in an app on a phone or in a page is public. Put the call that needs it on the server.
- All traffic uses TLS 1.2 or later. Never turn off the certificate check, also not for a test.
