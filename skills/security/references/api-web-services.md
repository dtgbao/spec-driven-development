# API & Web Services Security

Read this for: REST, GraphQL, SOAP, or microservice APIs; transport, tokens, schema validation, SSRF from outbound calls, rate limiting, or management endpoints.
See also: `authorization-access-control`, `input-validation-injection`, `xml-and-serialization`, `logging`.

Secure REST, GraphQL, and SOAP/WS services end-to-end: transport, authn/z, schema validation, SSRF controls, DoS limits, and microservice-safe patterns.

## Transport and TLS

- HTTPS only; consider mTLS for high-value/internal services. Validate certs (SAN hostname match, revocation) and prevent mixed content.
- Never disable certificate or hostname verification to make a connection work (e.g., `verify=False`, `InsecureSkipVerify`, `rejectUnauthorized: false`); fix the certificate, or configure the client to trust the private CA explicitly.

## Authentication and Tokens

- Use standard flows (OAuth2/OIDC) for clients; avoid custom schemes. For services, use mTLS or signed service tokens.
- **JWTs**: pin algorithms; validate iss/aud/exp/nbf; short lifetimes; rotation; denylist on logout/revoke. Prefer opaque tokens when revocation is required and central store is available.
- **API keys**: scope narrowly; rate limit; monitor usage; do not use alone for sensitive operations.

## Authorization

- Enforce per-endpoint, per-resource checks server-side; deny by default.
- For microservices, authorize at gateway (coarse) and service (fine) layers; propagate signed internal identity, not external tokens.

## Input and Content Handling

- **Validate inputs via contracts**: OpenAPI/JSON Schema, GraphQL SDL, XSD. Reject unknown fields and oversize payloads; set limits.
- **Content types**: enforce explicit Content-Type/Accept; reject unsupported combinations. Harden XML parsers against XXE/expansion.
- **Errors**: return a generic message with a correlation ID; never return stack traces, SQL errors, internal paths, or software versions to clients; log the details server-side.
- Validate inputs at the edge and in each service.
- If an operation fails in the middle, the data is as before: use one transaction, or undo the finished steps.

## SQL/Injection Safety in Resolvers and Handlers

- Use parameterized queries/ORM bind parameters; never concatenate user input into queries or commands.

## GraphQL-Specific Controls

- Limit query depth and overall complexity; enforce pagination; timeouts on execution; disable introspection and IDEs in production.
- Implement field/object-level authorization to prevent IDOR/BOLA; validate batching and rate limit per object type.

## SSRF Prevention for Outbound Calls

- Do not accept raw URLs. Validate domains/IPs using libraries; restrict to HTTP/HTTPS only (block file://, gopher://, ftp://, etc.).
- **Case 1 (fixed partners)**: strict allow-lists; disable redirects; network egress allow-lists.
- **Case 2 (arbitrary)**: block private/link-local/localhost ranges for IPv4 and IPv6 (including IPv4-mapped forms), checking parsed addresses rather than raw strings; disable redirects or re-validate every hop; resolve and verify all IPs are public, then connect only to the checked IP, using the hostname for TLS verification (prevents DNS rebinding); require signed tokens from the target where feasible.
- Apply the protections in the app and in the network: the worker that calls user addresses cannot reach internal systems or the metadata address of the cloud.
- Limit the time and the size of each answer.
- Do not show the answer or the error of the other server to the user.
- Send no key and no cookie of the app to a host that a user gives.
- A PDF maker, an image converter and a headless browser also load addresses from their input. Apply the same rules to them.

## SOAP/WS and XML Safety

- Validate SOAP payloads with XSD; limit message sizes; enable XML signatures/encryption where required.
- Configure parsers against XXE, entity expansion, and recursive payloads; scan attachments.

## Rate Limiting and DoS

- Apply per-IP/user/client limits, circuit breakers, and timeouts. Use server-side batching and caching to reduce load.

## Management Endpoints

- Do not expose over the Internet. Require strong auth (MFA), network restrictions, and separate ports/hosts.

## Microservices Practices

- Policy-as-code with embedded decision points; sidecar or library PDPs.
- Service identity via mTLS or signed tokens; never reuse external tokens internally.
- Centralized structured logging with correlation IDs; sanitize sensitive data.

## Webhooks

- The address of a webhook is public. Check the signature over the raw bytes of the body before you parse it, with a constant-time comparison.
- The signature also covers the time of the message. Refuse a message that is older than some minutes.
- Store the ID of each event, because the same message can arrive again. A second one changes nothing.
- Use the library of the sender if it has one, because the sender decides the form of the signature.

## Verify

- Maintain formal API definitions; drive contract tests and fuzzing from specs.
- Assess endpoints for authn/z bypass, SSRF, injection, and information leakage; log token validation failures.
- Perform tests for schema adherence; fuzzing with schema-aware tools.
- Pen tests for SSRF, IDOR/BOLA, and authz bypass; performance tests for DoS limits.
- Test all HTTP methods per endpoint; discover parameters in URL paths, headers, and structured data beyond obvious query strings.
- Automated checks for token validation and revocation behavior.
- Register `https://127.0.0.1/`, `https://[::1]/` and `https://169.254.169.254/` as an outbound address. The app refuses each one, and also a redirect to one.
- Send a webhook with a changed body, with no signature, and with an old time. The app refuses each one. Send a valid one two times: it works one time.
- Make a step in the middle of an operation fail. The data is as before.
