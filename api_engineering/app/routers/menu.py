from fastapi import APIRouter, HTTPException, status
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from app.db.session import SessionDep
from app.models.menu import MenuItem
from app.schemas.menu import MenuItemCreate, MenuItemUpdate

router = APIRouter(prefix="/menu", tags=["menu"])


async def get_menu_item_or_404(session: AsyncSession, item_id: int) -> MenuItem:
    item = await session.get(MenuItem, item_id)
    if item is None:
        raise HTTPException(status_code=404, detail=f"Menu item with ID {item_id} not found.")
    return item


@router.get("/", response_model=list[MenuItem])
async def read_menu(session: SessionDep, skip: int = 0, limit: int = 100):
    result = await session.exec(select(MenuItem).offset(skip).limit(limit))
    return result.all()


@router.get("/{item_id}", response_model=MenuItem)
async def read_menu_item(item_id: int, session: SessionDep):
    return await get_menu_item_or_404(session, item_id)


@router.post("/", response_model=MenuItem, status_code=status.HTTP_201_CREATED)
async def create_menu_item(new_item: MenuItemCreate, session: SessionDep):
    item = MenuItem.model_validate(new_item.model_dump())
    session.add(item)
    await session.commit()
    await session.refresh(item)
    return item


@router.put("/{item_id}", response_model=MenuItem)
async def update_menu_item(item_id: int, changes: MenuItemUpdate, session: SessionDep):
    item = await get_menu_item_or_404(session, item_id)
    item.sqlmodel_update(changes.model_dump(exclude_unset=True))
    session.add(item)
    await session.commit()
    await session.refresh(item)
    return item


@router.delete("/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_menu_item(item_id: int, session: SessionDep):
    item = await get_menu_item_or_404(session, item_id)
    await session.delete(item)
    await session.commit()
