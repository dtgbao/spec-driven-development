from fastapi import FastAPI

from app import cart, catalog, checkout, orders

app = FastAPI()
app.include_router(catalog.router)
app.include_router(cart.router)
app.include_router(checkout.router)
app.include_router(orders.router)
