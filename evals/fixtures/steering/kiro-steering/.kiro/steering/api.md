---
inclusion: fileMatch
fileMatchPattern: "src/routes/**"
---

# API rules

- Each error response has the body `{ "error": { "code": "<UPPER_SNAKE>", "message": "<text>" } }`. The shop app shows `message` and logs `code`.
- A route never sends a stack trace.
