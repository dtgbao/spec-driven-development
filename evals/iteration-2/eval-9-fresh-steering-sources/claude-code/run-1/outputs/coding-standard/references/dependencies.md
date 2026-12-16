# Dependencies

How packages are added and pinned in `backend/pyproject.toml` and `frontend/package.json`.

| ID | Impact | Rule |
|---|---|---|
| `dep-exact-pins` | HIGH | Pin each dependency to one exact version. |
| `dep-test-packages-apart` | MEDIUM | Put test packages in the test group of the manifest, not in the runtime dependencies. |

## `dep-exact-pins`: Pin each dependency to one exact version.

**Impact:** HIGH. The team chose the stack and pinned it. A range lets a new minor version change the behavior, and the docs that this skill cites are those of the pinned versions.

**Evidence:** `backend/pyproject.toml:6`, `frontend/package.json:11`, commit 47eb875, user, 2026-12-16

**Incorrect (a range):**

```toml
dependencies = ["fastapi>=0.115", "sqlalchemy~=2.0"]
```

```json
"next": "^15.3.1"
```

**Correct (the form of the manifests):**

```toml
dependencies = [
    "fastapi==0.115.12",
    "sqlalchemy==2.0.40",
]
```

```json
"next": "15.3.1"
```

## `dep-test-packages-apart`: Put test packages in the test group of the manifest, not in the runtime dependencies.

**Impact:** MEDIUM. A test package in the runtime list goes into the production install.

**Evidence:** `backend/pyproject.toml:14`, `frontend/package.json:15`

**Incorrect (a test package in the runtime list):**

```toml
dependencies = ["fastapi==0.115.12", "pytest==8.3.5"]
```

**Correct (the `test` extra of the backend, `devDependencies` of the frontend):**

```toml
[project.optional-dependencies]
test = ["pytest==8.3.5", "httpx==0.28.1"]
```

## Open

- Lock files: neither `backend/` nor `frontend/` has one. The options are a `package-lock.json` and a `uv.lock` or a pip constraints file. The manifests pin the direct dependencies only.
- Dependency audit and update bot (Dependabot or Renovate), and the packages that the team refuses: not decided.
