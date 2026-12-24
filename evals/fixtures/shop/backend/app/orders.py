from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import GuestSession, Order, OrderLine, Product
from app.schemas import OrderLineOut, OrderOut
from app.session import guest_session

router = APIRouter()


@router.get("/orders", response_model=list[OrderOut])
def list_orders(guest: GuestSession = Depends(guest_session), db: Session = Depends(get_db)):
    orders = db.scalars(
        select(Order)
        .where(Order.session_id == guest.id)
        .order_by(Order.created_at.desc(), Order.id.desc())
    ).all()
    result = []
    for o in orders:
        rows = db.execute(
            select(OrderLine, Product.name)
            .join(Product, OrderLine.product_id == Product.id)
            .where(OrderLine.order_id == o.id)
            .order_by(OrderLine.product_id)
        )
        result.append(OrderOut(
            id=o.id, created_at=o.created_at, total=o.total,
            full_name=o.full_name, street=o.street, city=o.city,
            postal_code=o.postal_code, country=o.country,
            lines=[
                OrderLineOut(product_id=l.product_id, name=name, unit_price=l.unit_price, quantity=l.quantity)
                for l, name in rows
            ],
        ))
    return result
