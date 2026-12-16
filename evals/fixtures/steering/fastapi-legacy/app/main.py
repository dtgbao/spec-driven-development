from fastapi import FastAPI, HTTPException

from .schemas import Item
from .store import load_prices

app = FastAPI()
PRICES: dict[str, int] = {}


@app.on_event("startup")
def startup() -> None:
    PRICES.update(load_prices())


@app.get("/items/{code}")
def get_item(code: str) -> dict:
    if code not in PRICES:
        raise HTTPException(status_code=404, detail="unknown item")
    item = Item(code=code, price_cents=PRICES[code])
    return item.dict()
