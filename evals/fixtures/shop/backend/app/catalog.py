from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Category, Product
from app.schemas import ProductOut

router = APIRouter()


def escape_like(term: str) -> str:
    return term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def to_out(p: Product, category: str) -> ProductOut:
    return ProductOut(
        id=p.id, name=p.name, description=p.description,
        category=category, price=p.price, stock=p.stock,
    )


def product_query():
    return select(Product, Category.name).join(Category, Product.category_id == Category.id)


@router.get("/products", response_model=list[ProductOut])
def list_products(q: str = "", db: Session = Depends(get_db)):
    stmt = product_query().order_by(Product.id)
    if q:
        stmt = stmt.where(Product.name.ilike(f"%{escape_like(q)}%", escape="\\"))
    return [to_out(p, category) for p, category in db.execute(stmt)]


@router.get("/products/{product_id}", response_model=ProductOut)
def get_product(product_id: int, db: Session = Depends(get_db)):
    row = db.execute(product_query().where(Product.id == product_id)).first()
    if row is None:
        raise HTTPException(404, f"product not found: {product_id}")
    return to_out(*row)
