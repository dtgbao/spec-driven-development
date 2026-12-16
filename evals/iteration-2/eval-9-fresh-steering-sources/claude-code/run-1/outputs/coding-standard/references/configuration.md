# Configuration

Settings of the API (`backend/`) and environment variables of the Next.js app (`frontend/`). For secrets in the browser see `references/security-policies.md`.

| ID | Impact | Rule |
|---|---|---|
| `config-pydantic-settings-package` | HIGH | Import `BaseSettings` from `pydantic_settings`, and pin that package. |
| `config-cached-settings-dependency` | MEDIUM | Read settings through a cached `get_settings` dependency. |
| `config-next-public-build-time` | MEDIUM | Treat a `NEXT_PUBLIC_` variable as a constant of the build. |

## `config-pydantic-settings-package`: Import `BaseSettings` from `pydantic_settings`, and pin that package.

**Impact:** HIGH. In Pydantic v2 `BaseSettings` moved to the separate package `pydantic-settings`. `from pydantic import BaseSettings` fails. The package is not yet in `backend/pyproject.toml`.

**Evidence:** user, 2026-12-16, https://pydantic.dev/docs/validation/2.11/get-started/migration/, https://pydantic.dev/docs/validation/2.11/concepts/pydantic_settings/, `backend/pyproject.toml:11`

**Incorrect (v1 import):**

```python
from pydantic import BaseSettings
```

**Correct (the import of the docs; add `pydantic-settings==<version>` to the dependencies with an exact pin, see `dep-exact-pins`):**

```python
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    database_url: str
    model_config = SettingsConfigDict(env_file=".env")
```

## `config-cached-settings-dependency`: Read settings through a cached `get_settings` dependency.

**Impact:** MEDIUM. `Settings()` in each call reads the environment and the `.env` file again. A module-level `settings` object cannot be replaced in a test.

**Evidence:** user, 2026-12-16, https://fastapi.tiangolo.com/advanced/settings/

**Incorrect (a module-level object):**

```python
settings = Settings()

@router.get("/info")
def info():
    return {"db": settings.database_url}
```

**Correct (the form of the docs; a test replaces it with `app.dependency_overrides[get_settings]`, see `test-override-dependencies`):**

```python
@lru_cache
def get_settings() -> Settings:
    return Settings()

@router.get("/info")
def info(settings: Annotated[Settings, Depends(get_settings)]):
    ...
```

## `config-next-public-build-time`: Treat a `NEXT_PUBLIC_` variable as a constant of the build.

**Impact:** MEDIUM. Next.js inlines the value at `next build`. A change of the variable in the environment of a running server does not reach the browser. A dynamic lookup such as `process.env[name]` is not inlined.

**Evidence:** user, 2026-12-16, https://nextjs.org/docs/15/app/guides/environment-variables

**Incorrect (a dynamic key for a browser value):**

```ts
const url = process.env[`NEXT_PUBLIC_${name}`]
```

**Correct (a static key):**

```ts
const url = process.env.NEXT_PUBLIC_API_URL
```

## Open

- The `.env.example` file, the names of the variables, and the feature flags: not decided. No file exists.
- The base URL of the API in each environment, and whether the browser calls it or only the server of Next.js: not decided.
