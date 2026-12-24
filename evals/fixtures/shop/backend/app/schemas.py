from datetime import datetime
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, Field, PlainSerializer, StringConstraints

Money = Annotated[Decimal, PlainSerializer(lambda d: f"{d:.2f}", return_type=str)]

Field100 = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]


class ProductOut(BaseModel):
    id: int
    name: str
    description: str
    category: str
    price: Money
    stock: int


class CartLineOut(BaseModel):
    product_id: int
    name: str
    unit_price: Money
    quantity: int
    stock: int


class CartOut(BaseModel):
    lines: list[CartLineOut]


class AddLine(BaseModel):
    product_id: int


class SetQuantity(BaseModel):
    quantity: int = Field(ge=1)


class ShippingAddress(BaseModel):
    full_name: Field100
    street: Field100
    city: Field100
    postal_code: Field100
    country: Field100


class OrderLineOut(BaseModel):
    product_id: int
    name: str
    unit_price: Money
    quantity: int


class OrderOut(ShippingAddress):
    id: int
    created_at: datetime
    lines: list[OrderLineOut]
    total: Money
