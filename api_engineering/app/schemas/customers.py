from pydantic import BaseModel, Field


class CustomerInfo(BaseModel):
    name: str
    email: str
    password: str = Field(min_length=8)


class CustomerOut(BaseModel):
    id: int
    name: str
    email: str
