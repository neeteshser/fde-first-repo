from fastapi import APIRouter

from app.schemas.orders import Order

router = APIRouter(prefix="/orders", tags=["orders"])


@router.post("/")
async def create_order(order: Order):
    return {"message": "Order received!", "order": order}
