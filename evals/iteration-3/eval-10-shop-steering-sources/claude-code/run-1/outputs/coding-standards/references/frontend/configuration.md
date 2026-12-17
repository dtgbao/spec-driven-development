# Frontend configuration

How the Next.js app finds the backend.
Read [backend configuration](../backend/configuration.md) for the database URL.

Applies to: `frontend/next.config.ts`, `frontend/lib/api.ts`

| ID | Impact | Rule |
|---|---|---|
| `fe-config-same-origin-proxy` | HIGH | Let the browser reach the backend only through the `/api/*` rewrite of Next.js, and add no CORS |
| `fe-config-env-with-local-default` | HIGH | Read the backend address from `BACKEND_URL`, with `http://localhost:8000` as the local default |
| `fe-config-backend-url-server-only` | MEDIUM | Read `BACKEND_URL` only in server code, and let the browser use `/api` |

## `fe-config-same-origin-proxy`: Let the browser reach the backend only through the `/api/*` rewrite of Next.js, and add no CORS (HIGH)

- The browser then has one origin, so the guest session cookie is first-party.
- A second origin needs CORS with credentials, and that is more code to get wrong.

**Incorrect (the browser calls FastAPI directly):**

```ts
fetch("http://localhost:8000/cart", { credentials: "include" });
```

**Correct (`frontend/next.config.ts`):**

```ts
rewrites: async () => [{ source: "/api/:path*", destination: `${backend}/:path*` }],
```

## `fe-config-env-with-local-default`: Read the backend address from `BACKEND_URL`, with `http://localhost:8000` as the local default (HIGH)

- A fixed address can not change between a laptop and a deploy.

**Incorrect (a fixed address):**

```ts
const backend = "http://localhost:8000";
```

**Correct (`frontend/next.config.ts`):**

```ts
const backend = process.env.BACKEND_URL ?? "http://localhost:8000";
```

## `fe-config-backend-url-server-only`: Read `BACKEND_URL` only in server code, and let the browser use `/api` (MEDIUM)

- The browser reaches the backend through the rewrite, so it needs no backend address.
- `typeof window` tells the server from the browser inside `api()`.

**Incorrect (the browser gets the backend address):**

```ts
const url = process.env.NEXT_PUBLIC_BACKEND_URL;
```

**Correct (`frontend/lib/api.ts`):**

```ts
function baseUrl(): string {
  return typeof window === "undefined" ? (process.env.BACKEND_URL ?? "http://localhost:8000") : "/api";
}
```

## Reference

- Next.js 15, `rewrites`: https://nextjs.org/docs/15/app/api-reference/config/next-config-js/rewrites
