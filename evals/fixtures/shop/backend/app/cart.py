from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import CartLine, GuestSession, Product
from app.schemas import AddLine, CartLineOut, CartOut, SetQuantity
from app.session import guest_session

router = APIRouter()


def cart_out(db: Session, session_id: str) -> CartOut:
    rows = db.execute(
        select(CartLine, Product)
        .join(Product, CartLine.product_id == Product.id)
        .where(CartLine.session_id == session_id)
        .order_by(CartLine.product_id)
    )
    return CartOut(lines=[
        CartLineOut(product_id=p.id, name=p.name, unit_price=p.price, quantity=l.quantity, stock=p.stock)
        for l, p in rows
    ])


@router.get("/cart", response_model=CartOut)
def get_cart(guest: GuestSession = Depends(guest_session), db: Session = Depends(get_db)):
    return cart_out(db, guest.id)


@router.post("/cart/lines", response_model=CartOut)
def add_line(body: AddLine, guest: GuestSession = Depends(guest_session), db: Session = Depends(get_db)):
    product = db.get(Product, body.product_id)
    if product is None:
        raise HTTPException(404, f"product not found: {body.product_id}")
    line = db.get(CartLine, (guest.id, product.id))
    quantity = (line.quantity if line else 0) + 1
    if quantity > product.stock:
        raise HTTPException(409, f"not enough stock: {product.name}")
    if line is None:
        db.add(CartLine(session_id=guest.id, product_id=product.id, quantity=quantity))
    else:
        line.quantity = quantity
    db.commit()
    return cart_out(db, guest.id)


@router.patch("/cart/lines/{product_id}", response_model=CartOut)
def set_quantity(
    product_id: int,
    body: SetQuantity,
    guest: GuestSession = Depends(guest_session),
    db: Session = Depends(get_db),
):
    line = db.get(CartLine, (guest.id, product_id))
    product = db.get(Product, product_id)
    if body.quantity > product.stock:
        raise HTTPException(409, f"not enough stock: {product.name}")
    line.quantity = body.quantity
    db.commit()
    return cart_out(db, guest.id)


@router.delete("/cart/lines/{product_id}", response_model=CartOut)
def remove_line(
    product_id: int,
    guest: GuestSession = Depends(guest_session),
    db: Session = Depends(get_db),
):
    line = db.get(CartLine, (guest.id, product_id))
    if line is None:
        raise HTTPException(404, f"line not in cart: {product_id}")
    db.delete(line)
    db.commit()
    return cart_out(db, guest.id)
