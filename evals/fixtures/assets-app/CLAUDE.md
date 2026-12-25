# CLAUDE.md

[README.md](README.md) has the start steps, the tests and the structure.

- Put a rule about an asset in `assets/asset.py`. Only `assets/bucket.py` imports boto3, and only `assets/store.py` has SQL.
- Never edit a migration. Add the next number in `assets/migrations/`.
- Raise `ApiError` or `Refused` for an error. Then each error has the form `{"error": {"code", "message"}}`.
- Get the data of the dashboard through the hooks of `dashboard/src/queries.ts`.
- The tests use a real bucket in Docker. Do not mock it.
