"""Database table models."""
from sqlmodel import Field, SQLModel


class MenuItem(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    name: str = Field(index=True, min_length=1, max_length=100)
    price: float = Field(gt=0)
    available: bool = True
    description: str | None = None
