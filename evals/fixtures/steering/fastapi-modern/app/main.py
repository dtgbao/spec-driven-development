from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException

from .schemas import Item
from .store import load_prices

PRICES: dict[str, int] = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    PRICES.update(load_prices())
    yield
    PRICES.clear()


app = FastAPI(lifespan=lifespan)


@app.get("/items/{code}")
def get_item(code: str) -> dict:
    if code not in PRICES:
        raise HTTPException(status_code=404, detail="unknown item")
    item = Item(code=code, price_cents=PRICES[code])
    return item.model_dump()
