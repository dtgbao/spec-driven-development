# Dependencies

How to add a package or an image.

Applies to: `backend/requirements.txt`, `frontend/package.json`, `docker-compose.yml`

| ID | Impact | Rule |
|---|---|---|
| `dep-exact-pins` | HIGH | Pin each package to an exact version: `==` in `requirements.txt`, no `^` or `~` in `package.json` |
| `dep-image-tag-exact` | MEDIUM | Pin a Docker image to a full version tag, never `latest` |

## `dep-exact-pins`: Pin each package to an exact version: `==` in `requirements.txt`, no `^` or `~` in `package.json` (HIGH)

- A range gives a different build on another day, and a failure that nobody changed.
- The rule covers the packages that `shadcn add` writes into `package.json`.

**Incorrect (ranges):**

```
fastapi>=0.115
```

```json
"next": "^15.3.1"
```

**Correct (`backend/requirements.txt`, `frontend/package.json`):**

```
fastapi==0.115.12
sqlalchemy==2.0.40
```

```json
"next": "15.3.1",
"react": "19.1.0"
```

## `dep-image-tag-exact`: Pin a Docker image to a full version tag, never `latest` (MEDIUM)

- A moving tag changes the database version under the tests.

**Incorrect (a moving tag):**

```yaml
image: postgres:latest
```

**Correct (`docker-compose.yml`):**

```yaml
image: postgres:17.4
```
