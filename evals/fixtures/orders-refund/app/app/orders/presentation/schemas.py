from pydantic import BaseModel, ConfigDict, Field


class NewOrder(BaseModel):
    email: str = Field(pattern=r"^[^@\s]+@[^@\s]+$")
    cents: int = Field(gt=0)


class Payment(BaseModel):
    token: str


class OrderResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    cents: int
    status: str
