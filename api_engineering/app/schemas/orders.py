from pydantic import BaseModel, Field


class OrderItem(BaseModel):
    name: str
    quantity: int = Field(ge=1, le=20)


class Customer(BaseModel):
    name: str = Field(..., min_length=3, max_length=50)
    phone: str = Field(..., pattern=r"^\+?[1-9]\d{1,14}$")


class Order(BaseModel):
    customer: Customer
    items: list[OrderItem]
    pickup_time: str = "as soon as possible"  # Default value if not provided
    notes: str | None = None  # Optional field for additional notes
