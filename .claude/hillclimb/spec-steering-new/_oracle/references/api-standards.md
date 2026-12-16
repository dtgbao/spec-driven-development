# API standards

Routes, startup and prices in `app/`.

| ID | Impact | Rule |
|---|---|---|
| `api-cents` | CRITICAL | Keep each price in integer cents |
| `api-lifespan` | HIGH | Load the data in a lifespan handler |

## `api-cents`: Keep each price in integer cents

**Impact:** CRITICAL. A float price showed 19.990000001 on a receipt.

**Evidence:** `app/store.py:9`, `app/schemas.py:6`

**Incorrect (a float price):**

```python
price = 19.99
```

**Correct (integer cents):**

```python
price_cents = 1999
```

## `api-lifespan`: Load the data in a lifespan handler

**Impact:** HIGH. FastAPI deprecates the startup event, and a lifespan handler disables it.

**Evidence:** `app/main.py:10`, user, 2026-12-16, https://fastapi.tiangolo.com/advanced/lifespan/#use-a-lifespan-context-manager

**Incorrect (a deprecated startup event):**

```python
@app.on_event("startup")
def startup() -> None:
    PRICES.update(load_prices())
```

**Correct (a lifespan handler, and model_dump for the body):**

```python
@asynccontextmanager
async def lifespan(app: FastAPI):
    PRICES.update(load_prices())
    yield
```
