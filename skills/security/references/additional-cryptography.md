# Additional Cryptography & TLS

Read this for: key management, encryption of data at rest, TLS server configuration, HSTS, or certificate pinning.
See also: `crypto-algorithms`, `digital-certificates`, `hardcoded-credentials`.

Apply modern, vetted cryptography for data at rest and in transit. Manage keys safely, configure TLS correctly, deploy HSTS, and consider pinning only when appropriate.

## Algorithms and Modes

- **Symmetric**: AES-GCM or ChaCha20-Poly1305 preferred. Avoid ECB. CBC/CTR only for legacy interoperability, with encrypt-then-MAC.
- **Asymmetric**: RSA ≥2048 or modern ECC (Curve25519/Ed25519). Use OAEP for RSA encryption.
- **Hashing**: SHA-256+ for integrity; avoid MD5/SHA-1.
- **RNG**: Use CSPRNG appropriate to platform (e.g., SecureRandom, crypto.randomBytes, secrets module). Never use non-crypto RNGs.
- Use vetted libraries only; no custom crypto.

## Key Management

- Generate keys within validated modules (HSM/KMS) and never directly from passwords or predictable inputs; when a passphrase is required, derive the key with a password-based KDF (e.g., Argon2id) and a random salt.
- Separate keys by purpose (encryption, signing, wrapping). Rotate on compromise, cryptoperiod, or policy.
- Store keys in KMS/HSM or vault; never hardcode; avoid plain env vars. Use KEK to wrap DEKs; store separately.
- Control access to trust stores; validate updates; audit all key access and operations.
- Give each key a version and store it with the data, so that the app can read old data after a rotation. Document the rotation.
- Each environment has its own keys. A test environment never has a key of the production.

## Data at Rest

- Encrypt sensitive data; minimize stored secrets; tokenize where possible.
- Use authenticated encryption; manage nonces/IVs properly; keep salts unique per item.
- **Protect backups**: encrypt, restrict access, test restores, manage retention.
- The key is not in the database that it protects, and not in its backup.
- Base64 is not encryption.

## TLS Configuration

- **Protocols**: TLS 1.3 preferred; allow TLS 1.2 only for legacy compatibility; disable TLS 1.0/1.1 and SSL. Enable TLS_FALLBACK_SCSV.
- **Ciphers**: prefer AEAD suites; disable NULL/EXPORT/anon. Keep libraries updated; disable compression.
- **Key exchange groups**: prefer x25519/secp256r1, with hybrid ML-KEM groups where supported (see [crypto-algorithms](crypto-algorithms.md)); use FFDHE only with TLS 1.3 (RFC 7919 groups), never TLS 1.2 DHE suites.
- **Certificates**: 2048-bit+ keys, SHA-256, correct SAN entries. Manage lifecycle and revocation (CRLs, or OCSP stapling where the CA provides OCSP).
- **Application**: HTTPS site-wide; redirect HTTP→HTTPS; prevent mixed content; set cookies `Secure`.

## HSTS

- Send Strict-Transport-Security only over HTTPS. Phase rollout:
  - **Test**: short max-age (e.g., 86400) with includeSubDomains
  - **Prod**: ≥1 year max-age; includeSubDomains when safe
  - Optional preload once mature; understand permanence and subdomain impact

## Pinning

- Avoid browser HPKP. Consider pinning only for controlled clients (e.g., mobile) and when you own both ends.
- Prefer SPKI pinning with backup pins; plan secure update channels; never allow user bypass.
- Thoroughly test rotation and failure handling; understand operational risk.

## Verify

- Automated config scans (e.g., SSL Labs, testssl.sh) for protocol/cipher/HSTS.
- Code review for crypto API misuse; tests for key rotation, backup/restore.
- Pinning simulations for rotation/failures if deployed.
- Read the encrypted column directly. It does not have the text. Change one byte: the app refuses the value.
