from fastapi import APIRouter

from app.schemas.items import Item

router = APIRouter(tags=["items"])


# NOTE: /items/latest must be declared before /items/{item_id}
@router.get("/items/latest")
async def read_latest_item():
    return {"message": "This is the latest item."}


@router.get("/items/{item_id}")
async def read_item(item_id: int, q: str | None = None):
    return {"item_id": item_id, "q": q}


@router.get("/item-names/{item_name}")
async def read_item_by_name(item_name: Item):
    return {"item_name": item_name, "message": f"You selected {item_name.value}."}


# path parameters
@router.get("/recipes/{file_path:path}")
async def read_item_by_path(file_path: str):
    return {"file_path": file_path, "message": f"You selected the path {file_path}."}


# query parameters
@router.get("/search/")
async def search_items(skip: int = 0, limit: int = 10):
    return {"item": Item["item1"].value, "skip": skip, "limit": limit}
