from pydantic import BaseModel, field_validator


class Item(BaseModel):
    code: str
    price_cents: int

    @field_validator("price_cents")
    @classmethod
    def not_negative(cls, v: int) -> int:
        if v < 0:
            raise ValueError("a price cannot be negative")
        return v
