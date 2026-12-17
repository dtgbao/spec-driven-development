# API standards

Routes, startup and prices in `app/`.

Applies to: `app/**/*.py`, or when you add a route

| ID | Impact | Rule |
|---|---|---|
| `api-cents` | CRITICAL | Keep each price in integer cents |
| `api-lifespan` | HIGH | Load the data in a lifespan handler |

## `api-cents`: Keep each price in integer cents (CRITICAL)

- A float price showed 19.990000001 on a receipt.

**Incorrect (a float price):**

```python
price = 19.99
```

**Correct (integer cents):**

```python
price_cents = 1999
```

## `api-lifespan`: Load the data in a lifespan handler (HIGH)

- FastAPI deprecates the startup event.
- A lifespan handler disables it.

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

## Reference

- FastAPI, Lifespan Events: https://fastapi.tiangolo.com/advanced/lifespan/#use-a-lifespan-context-manager
