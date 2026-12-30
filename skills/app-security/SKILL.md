---
name: app-security
description: "Protect the code of an app against misuse, or check if code that exists is safe. Has rules with a wrong example, a correct example and a test for access control, authentication, sessions and tokens, injection, browser output, outbound requests, files, secrets and encryption, errors and logs, and LLM apps. Use when a change adds a route, a login, a form, an upload, a webhook, a query with user input or a call to a model. Use also when the user asks if code is secure, or how to fix a weakness. Not for CI/CD, containers or cloud resources."
---

# App security

A weakness is a flaw that lets a person do or read what the app does not permit. A safeguard prevents it, or limits its damage. Each safeguard has a test, because code that looks safe is not a proof.

If another workflow sent you here, its steps, questions and formats win over the sections below.

## Protect a change

1. List the entries of the change: routes, forms, messages, files, webhooks, tool calls. For each one, write who can call it and what it reads or changes.
2. Write the misuse in one sentence for each entry: "A member reads the invoice of another member." Think of a stranger, a normal user with bad intent, and a stolen account.
3. Compare the change with the signals below. Read only the files that match.
4. Find what the repository and its framework do already, with one `file:line`. Use that safeguard, and do not build your own copy of it.
5. Give one row for each weakness that is real for this change:

   | Weakness | Safeguard | Place | Test |
   |---|---|---|---|
   | A member reads the invoice of another member | The query has the owner | `src/invoices.py:40` | Member A asks for an invoice of member B and gets 404 |

6. Name a safeguard that costs money, adds a step for users or refuses a normal input. It is a decision of the user.

## Check what exists

Check the files that the user names, and the code that they reach. For a full repository, ask for the part with the most risk first.

1. Follow each input from its entry to the place where it does something: a query, a command, a file, a page, a request, a tool.
2. Read the files that match its signal, and compare each place with them.
3. Report a finding only if you can give the input, the path through the code and the result. Run the proof on a local copy only, never on a system in use.
4. For each finding, give the `file:line`, the input, what the person gets, and the fix. Put the largest damage first.
5. Name what you checked and found safe. Name what you did not check.

Answer in the chat. Change no file, unless the user asks for it.

## Rules

- **The server decides**: a check in a browser or an app only helps the user. A person can send any request without it.
- **Permit, do not block**: name what is permitted. A list of bad words or bad characters always misses one.
- **Take, do not build**: use the safeguard of the framework or a known library for passwords, tokens, encryption and output.
- **Refuse if in doubt**: an error, a missing rule or an unknown value gives no access.
- **Fewest rights**: a user, a job, a key and a database account get only what the task needs.
- **Do not keep it**: data that the app does not store cannot leak.
- **More than one layer**: a second safeguard limits the damage when the first one fails. It does not replace the first one.
- **A test proves it**: the test does the misuse, and expects the refusal. Also test that the normal use still works.

## Signals

| Signal in the change | File |
|---|---|
| A route, a job or a message that reads or changes an item of a user, a role, or a request body that is saved | `references/access-control.md` |
| A login, a registration, a password or a limit of attempts | `references/authentication.md` |
| A session, a cookie, a JWT, or a link with a token | `references/sessions-and-tokens.md` |
| User input in a query, a command, an expression or stored objects | `references/injection.md` |
| User input on a page, in a link or in a redirect | `references/browser-output.md` |
| A request to an address that a user gives or changes | `references/outbound-requests.md` |
| An upload, a download, a file name from a user, or a temporary file | `references/files.md` |
| A key, a password of a service, a webhook, or data that must stay private | `references/secrets-and-encryption.md` |
| An error answer, a log, or code that continues after an error | `references/errors-and-logs.md` |
| A call to a language model, an agent, a tool of an agent, or search for a model | `references/llm-apps.md` |

## Languages

The rules are for each language. The examples are in Python and TypeScript, and they use the smallest library that shows the rule. For another language or framework:

1. Find the safe function in the official docs of the framework. Name the page.
2. If the framework does it by default, find the setting or the call that turns it off. Then search the code for that call.
3. Write the test of the rule. It is the same in each language.
