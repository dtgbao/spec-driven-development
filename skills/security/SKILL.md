---
name: security
description: "Checklists for secure code, configuration and infrastructure: input, APIs, browser code, files, login, sessions, access rights, secrets, cryptography, certificates, databases, privacy, logs, dependencies, CI/CD, containers, cloud, native code, firmware, mobile apps, MCP and LLM apps. Use when a change touches one of these, for example a route, a form, an upload, a key, a package or an outside call. Use also when the user asks if something is secure, or how to fix a weakness. Not for how to build a pipeline or which scanner to select."
---

# Security

A weakness is a flaw that lets a person do or read what the system does not permit. A safeguard prevents it, or limits its damage. Each file of `references/` is a checklist for one topic. Its last part, "Verify", has the tests, because code that looks safe is not a proof.

If another workflow sent you here, its steps, questions and formats win over the sections below.

## Protect a change

1. Do the task that the user asked for. Keep its behavior, its scope and its output format.
2. List the entries of the change: routes, forms, messages, files, webhooks, tool calls, ports, jobs. For each one, write who can call it and what it reads or changes.
3. Write the misuse in one sentence for each entry: "A member reads the invoice of another member." Think of a stranger, a normal user with bad intent, and a stolen account.
4. Compare the change with the topics below. Read each file that matches, and only these files. If no file matches, the rules below are sufficient.
5. Find what the repository and its framework do already, with one `file:line`. Use that safeguard, and do not build your own copy of it.
6. Compare the change with each rule of the files. Skip a rule that does not apply. Add the tests of "Verify" that match.
7. Name a safeguard that costs money, adds a step for users or refuses a normal input. It is a decision of the user.
8. Report the result. See "Report". If no code exists yet, give one row for each misuse instead: weakness, safeguard, place, test.

## Check what exists

Check the files that the user names, and the code that they reach. For a full repository, ask for the part with the most risk first. Change no file, unless the user asks for it.

1. Follow each input from its entry to the place where it does something: a query, a command, a file, a page, a request, a tool.
2. Read the files of the topics that match, and compare each place with their rules.
3. Prove each finding: the input, the path through the code, and what the person gets. Run the proof on a local copy only, never on a system in use.
4. Report the findings. Then name what you checked and found safe, and what you did not check.

## Rules

- **The server decides**: a check in a browser or an app only helps the user. A person can send any request without it.
- **Permit, do not block**: name what is permitted. A list of bad words or bad characters always misses one.
- **Take, do not build**: use the safeguard of the framework or a known library for passwords, tokens, encryption and output.
- **Refuse if in doubt**: an error, a missing rule or an unknown value gives no access. Never use an unsafe fallback and say nothing.
- **Fewest rights**: a user, a job, a key and a database account get only what the task needs.
- **Do not keep it**: data that the app does not store cannot leak.
- **More than one layer**: a second safeguard limits the damage when the first one fails. It does not replace the first one.
- **A test proves it**: the test does the misuse, and expects the refusal. Also test that the normal use still works.

## Topics

### Input, web and APIs

| Read it for | File |
|---|---|
| Untrusted input reaching SQL, SOQL/SOSL, NoSQL, LDAP, OS commands, `eval`, or templates; or merged into JavaScript objects (prototype pollution) | `references/input-validation-injection.md` |
| REST, GraphQL, SOAP, or microservice APIs; transport, tokens, schema validation, SSRF from outbound calls, rate limiting, or management endpoints | `references/api-web-services.md` |
| Browser DOM sinks (XSS), HTML sanitizers, framework escape hatches (`dangerouslySetInnerHTML`, `v-html`), client-side prototype pollution, CSP, CSRF, clickjacking, XS-Leaks, CORS, WebSockets, browser storage, secrets in client bundles, or third-party JavaScript | `references/client-side-web-security.md` |
| File uploads and user-influenced file paths; extension and content-type checks, filenames, path traversal, content scanning, storage location, access control, size limits, or compressed files and archive extraction | `references/file-handling-and-uploads.md` |
| XML parsing (DTD/XXE), XSLT transformers, or deserialization of untrusted data | `references/xml-and-serialization.md` |

### Identity and access

| Read it for | File |
|---|---|
| Passwords and password hashing, login flows, MFA, OAuth/OIDC/SAML federation, JWT or opaque tokens, account recovery, or admin accounts | `references/authentication-mfa.md` |
| Session IDs, cookie attributes, session rotation, timeouts, logout, or cookie theft detection | `references/session-management-and-cookies.md` |
| Access checks with RBAC, ABAC, or ReBAC, IDOR, mass assignment, or step-up authorization for sensitive transactions | `references/authorization-access-control.md` |

### Secrets, cryptography and certificates

| Read it for | File |
|---|---|
| Passwords, API keys, tokens, private keys, or connection strings that could end up hardcoded in source | `references/hardcoded-credentials.md` |
| Choosing encryption, hashing, key exchange, or signature algorithms; TLS/IPsec/SSH versions, post-quantum readiness, crypto agility, or OpenSSL APIs | `references/crypto-algorithms.md` |
| Key management, encryption of data at rest, TLS server configuration, HSTS, or certificate pinning | `references/additional-cryptography.md` |
| X.509 certificates embedded in code or loaded from `.pem`, `.crt`, `.cer`, `.der`, or related files | `references/digital-certificates.md` |

### Data, privacy and logs

| Read it for | File |
|---|---|
| Database isolation, encrypted connections, database accounts and credentials, least privilege, row- and column-level permissions, backups, or engine hardening | `references/data-storage.md` |
| Personal data protection; encryption in transit and at rest, HTTPS with HSTS, certificate pinning, IP address leakage, privacy transparency, audit trails, or account enumeration | `references/privacy-data-protection.md` |
| Security logging and monitoring; what to log, redaction, log integrity, storage, detection, and alerting | `references/logging.md` |

### Build, deployment and infrastructure

| Read it for | File |
|---|---|
| Adding or updating dependencies; pinning, package hygiene, SBOM, provenance, artifact signing, integrity, private registries, vulnerability management, or compromised-package response | `references/supply-chain-security.md` |
| CI/CD pipelines, Dockerfiles and container images, Node.js in containers, virtual patching, or C/C++ toolchain hardening | `references/devops-ci-cd-containers.md` |
| Infrastructure as code; network exposure, data protection, access control, VM and container images, admin access, secrets, or backups | `references/iac-security.md` |

### Languages and platforms

| Read it for | File |
|---|---|
| Django, DRF, Laravel, Symfony, Rails, ASP.NET Core, Java/JAAS, Node.js, or PHP configuration | `references/framework-and-languages.md` |
| C, C++, unsafe Rust, or FFI and native APIs; manual allocation, raw pointers, buffer and size arithmetic, string termination, ownership and lifetime, or attacker-controlled binary parsing | `references/write-memory-safe-systems-code.md` |
| Firmware (UEFI/EDK II, BIOS, BMC, embedded); Secure/Measured Boot, capsule and firmware updates, SMM/MM handlers, MMIO and DMA, debug or manufacturing modes, firmware IPC, or CERT C/MISRA C | `references/firmware-security.md` |
| iOS, Android, React Native, or Flutter apps; Keychain/Keystore storage, biometrics, OAuth, TLS and pinning, local data leakage, intents and IPC, deep links, WebViews, or app attestation | `references/mobile-apps.md` |

### AI

| Read it for | File |
|---|---|
| A call to a language model, an agent, a tool of an agent, search for a model, or an agent with a memory | `references/llm-apps.md` |
| MCP servers or clients; workload identity, input sanitization, sandboxing, cryptographic verification of resources, transport, tool design, human-in-the-loop, logging, or deployment patterns | `references/mcp-security.md` |

## Names, numbers and versions

The rules stay. The names of functions and settings, the numbers and the versions change. Before you use one, look it up in the official docs for the version of the project. For a language, a framework or a cloud that no file has:

1. Find the safe function or setting in its official docs. Name the page.
2. If it is on by default, find the setting or the call that turns it off. Then search the code for that call.
3. Write the test of the rule. It is the same in each language.

## Other skills

This skill says what must be true. Another installed skill can say how to build a part, for example a pipeline, a cloud resource or the roles of a database. If its rule does not agree with a rule here, the other skill wins.

## Report

Use [templates/report.md](templates/report.md) for each issue that you found, fixed or prevented. Put the report after the answer to the task. Never show the value of a secret.
