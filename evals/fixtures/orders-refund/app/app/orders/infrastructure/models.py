from datetime import datetime

from sqlalchemy import BigInteger, DateTime, Identity
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class OrderModel(Base):
    __tablename__ = "orders"
    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    email: Mapped[str]
    cents: Mapped[int] = mapped_column(BigInteger)
    status: Mapped[str]
    payment_id: Mapped[str | None]
    paid_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
