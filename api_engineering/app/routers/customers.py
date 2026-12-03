from fastapi import APIRouter, status

from app.schemas.customers import CustomerInfo, CustomerOut

router = APIRouter(prefix="/customers", tags=["customers"])


@router.post("/", response_model=CustomerOut, status_code=status.HTTP_201_CREATED)
async def create_customer(customer: CustomerInfo):
    # Simulated: a real version would save to the database and generate the ID.
    return {"id": 7, "name": customer.name, "email": customer.email}
