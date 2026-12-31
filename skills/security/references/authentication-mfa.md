# Authentication & MFA

Read this for: passwords and password hashing, login flows, MFA, OAuth/OIDC/SAML federation, JWT or opaque tokens, account recovery, or admin accounts.
See also: `session-management-and-cookies`, `authorization-access-control`, `hardcoded-credentials`.

Build a resilient, user-friendly authentication system that resists credential attacks, protects secrets, and supports strong, phishing-resistant MFA and secure recovery.

## Account Identifiers and UX

- Use non-public, random, and unique internal user identifiers. Allow login via verified email or username.
- Always return generic error messages (e.g., "Invalid username or password"). Keep timing consistent to prevent account enumeration.
- **Support password managers**: `<input type="password">`, allow paste, no JS blocks.
- The registration also gives the same answer for an address that has an account and for one that has none.

## Password Policy

- Accept passphrases and full Unicode; minimum 8 characters with MFA (15 if the only factor); avoid composition rules. Set only a reasonable maximum length (64+).
- Check new passwords against breach corpora (e.g., k-anonymity APIs); reject breached/common passwords.

## Password Storage (Hashing)

- Hash, do not encrypt. Use slow, memory-hard algorithms with unique per-user salts and constant-time comparison.
- Preferred order and parameters (tune to your hardware; target <1s on server):
  - **Argon2id**: m=19–46 MiB, t=2–1, p=1 (or equivalent security trade-offs)
  - scrypt: N=2^17, r=8, p=1 (or equivalent)
  - bcrypt (legacy only): cost ≥10, be aware of 72-byte input limit: refuse a longer password with a clear message
  - **PBKDF2 (FIPS)**: PBKDF2-HMAC-SHA-256 ≥600k or SHA-512 ≥220k; SHA-1 (≥1.4M) for legacy systems only
- **Optional pepper**: store outside DB (KMS/HSM); if used, apply via HMAC or pre-hashing. Plan for user resets if pepper rotates.
- Unicode and null bytes must be supported end-to-end by the library.
- For an old table with fast hashes, hash each old value again with the slow hash. Replace it at the next login of the user.
- A slow hash can block an event loop. Use its asynchronous form in a server.

## Authentication Flow Hardening

- Enforce TLS for all auth endpoints and token transport; enable HSTS.
- Implement rate limits per IP, account, and globally; add proof-of-work or CAPTCHA only as last resort.
- **Lockouts/throttling**: progressive backoff; avoid permanent lockout via resets/alerts.
- Uniform responses and code paths to reduce oracle/timing signals.
- If the app runs in more than one copy, the counter of the attempts is in a shared store.
- For an account that does not exist, do the same work: check the password against a fixed hash.

## Multi-Factor Authentication (MFA)

- Adopt phishing-resistant factors by default for sensitive accounts: passkeys/WebAuthn (FIDO2) or hardware U2F.
- **Acceptable**: TOTP (app-based), smart cards with PIN. Avoid for sensitive use: SMS/voice, email codes; never rely on security questions.
- **Verify one-time codes server-side**: single use, short validity, and a small per-account attempt limit; enforce MFA on every login path (web, API, mobile, legacy protocols).
- **Require MFA for**: login, password/email changes, disabling MFA, privilege elevation, high-value transactions, new devices/locations.
- **Risk-based MFA signals**: new device, geo-velocity, IP reputation, unusual time, breached credentials.
- **MFA recovery**: provide single-use backup codes, encourage multiple factors, and require strong identity verification for resets.
- **Handle failed MFA**: offer alternative enrolled methods, notify users of failures, and log context (no secrets).

## Federation and Protocols (OAuth 2.0 / OIDC / SAML)

- Use standard protocols only; do not build your own.
- OAuth 2.0/OIDC:
  - Use Authorization Code with PKCE (`S256`): required for public/native clients and recommended for confidential clients; do not use Implicit or ROPC.
  - Validate state and nonce; use exact redirect URI matching; prevent open redirects.
  - Constrain tokens to audience/scope; use DPoP or mTLS for sender-constraining when possible.
  - Rotate refresh tokens; revoke on logout or risk signals.
- SAML:
  - TLS 1.2+; sign responses/assertions; encrypt sensitive assertions.
  - Validate issuers, InResponseTo, timestamps (NotBefore/NotOnOrAfter), Recipient, Audience (this SP's entity ID), and Destination; verify only against the IdP key from local configuration, never a key embedded in the message (`KeyInfo`).
  - Prevent XML signature wrapping with strict schema validation and hardened XPath selection.
  - Keep response lifetimes short; prefer SP-initiated flows; validate RelayState; implement replay detection.

## Tokens (JWT and Opaque)

- Prefer opaque server-managed tokens for simplicity and revocation. If using JWTs:
  - Explicitly pin algorithms; reject "none"; validate iss/aud/exp/iat/nbf; use short lifetimes and rotation.
  - Store secrets/keys securely (KMS/HSM). Use strong HMAC secrets or asymmetric keys; never hardcode.
  - Consider binding tokens to a client context (e.g., fingerprint hash in cookie) to reduce replay.
  - Implement denylist/allowlist for revocation on logout and critical events.
- Require that each claim is present. Some libraries check `exp` only if the token has it.

## Recovery and Reset

- Return the same response for existing and non-existing accounts (no enumeration). Normalize timing.
- Generate 32+ byte, CSPRNG tokens; single-use; store as hashes; short expiry.
- Use HTTPS reset links to pinned, trusted domains; add referrer policy (no-referrer) on UI.
- **After reset**: require re-authentication, invalidate existing sessions, and do not auto-login.
- Never lock accounts due to reset attempts; rate-limit and monitor instead.
- Check and delete a one-time token in one atomic statement. With two statements, two requests can use the same token.
- A changed password also ends all other sessions of the user, not only a reset.

## Administrative and Internal Accounts

- Separate admin login from public forms; enforce stronger MFA and step-up auth, and add device posture checks or IP allowlists where practical.
- Use distinct session contexts and stricter timeouts for admin operations.

## Monitoring and Signals

- Log auth events (failures/successes, MFA enroll/verify, resets, lockouts) with stable fields and correlation IDs; never log secrets or raw tokens.
- **Detect credential stuffing**: high failure rates, many IPs/agents, impossible travel. Notify users of new device logins.

## Verify

- Unit/integration tests for login, MFA enroll/verify, resets, and lockouts with uniform errors.
- **Protocol tests**: PKCE, state/nonce, redirect URI validation, token audience/scope.
- Dynamic tests for credential stuffing resistance and token replay; validate revocation after logout and role change.
- Log in with an unknown name, then with a wrong password. The status, the text, the headers and the work are the same.
- Send a JWT with a changed `sub`, with the algorithm `none`, with an old `exp`, with no `exp`, and with the audience of another app. The app refuses each one.
- Use a reset link two times, and one after its end. The app refuses both.
