# Privacy & Data Protection

Read this for: personal data protection; encryption in transit and at rest, HTTPS with HSTS, certificate pinning, IP address leakage, privacy transparency, audit trails, or account enumeration.
See also: `additional-cryptography`, `authentication-mfa`, `logging`.

Implement strong cryptography, enforce HTTPS with HSTS, limit any certificate pinning to controlled clients, and provide user privacy features to protect data and anonymity.

## Cryptography and Transport

- Use strong, up-to-date cryptographic algorithms for data in transit and at rest.
- Enforce HTTPS exclusively and implement HTTP Strict Transport Security (HSTS).
- Don't pin certificates by default; outages from certificate changes usually outweigh the benefit. Pin only in a native client you ship and control end to end, where you can update pins safely; use backup pins (see [additional-cryptography](additional-cryptography.md)).

## Minimizing Exposure

- Minimize IP address leakage by blocking third-party external content loading where feasible.
- Do not store what the app does not need. Data that is not there cannot leak.

## Transparency and Auditing

- Maintain transparency by informing users about privacy limitations and data handling policies.
- Implement privacy-focused audit trails and access logging.

## Authentication and Sessions

- Return "Invalid username or password" to prevent account enumeration.
- Securely hash passwords with established libraries: preferably Argon2id, with unique salts per user (bcrypt for legacy systems only; see [authentication-mfa](authentication-mfa.md)).
- Store sessions server-side with cryptographically random IDs.

## Verify

- Open each page and list its requests. No request goes to a third party that the user does not know about.
- Log in with an unknown name, then with a wrong password. The answers are the same.
- Delete a user. Search the database, the files and the logs for the data of that user.
