from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import CartLine, GuestSession, Order, OrderLine, Product
from app.payment import charge
from app.schemas import OrderLineOut, OrderOut, ShippingAddress
from app.session import guest_session

router = APIRouter()


@router.post("/checkout", response_model=OrderOut, status_code=201)
def checkout(
    address: ShippingAddress,
    guest: GuestSession = Depends(guest_session),
    db: Session = Depends(get_db),
):
    session_id = guest.id
    db.execute(select(GuestSession.id).where(GuestSession.id == session_id).with_for_update())
    rows = db.execute(
        select(CartLine.quantity, Product)
        .join(Product, CartLine.product_id == Product.id)
        .where(CartLine.session_id == session_id)
        .order_by(CartLine.product_id)
    ).all()
    if not rows:
        db.rollback()
        raise HTTPException(409, "cart is empty")

    lines = [(quantity, product.id, product.name, product.price) for quantity, product in rows]
    total = Decimal("0")
    for quantity, product_id, name, price in lines:
        result = db.execute(
            update(Product)
            .where(Product.id == product_id, Product.stock >= quantity)
            .values(stock=Product.stock - quantity)
        )
        if result.rowcount == 0:
            db.rollback()
            raise HTTPException(409, f"not enough stock: {name}")
        total += price * quantity

    if not charge(total):
        db.rollback()
        raise HTTPException(402, "payment failed")

    order = Order(session_id=session_id, total=total, **address.model_dump())
    db.add(order)
    db.flush()
    for quantity, product_id, _name, price in lines:
        db.add(OrderLine(order_id=order.id, product_id=product_id, unit_price=price, quantity=quantity))
    db.query(CartLine).filter(CartLine.session_id == session_id).delete()
    db.commit()
    db.refresh(order)
    return OrderOut(
        **address.model_dump(),
        id=order.id,
        created_at=order.created_at,
        total=order.total,
        lines=[
            OrderLineOut(product_id=pid, name=name, unit_price=price, quantity=quantity)
            for quantity, pid, name, price in lines
        ],
    )
