"""Async engine, per-request session dependency and startup helpers."""
import logging
from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import create_async_engine
from sqlmodel import SQLModel, select
from sqlmodel.ext.asyncio.session import AsyncSession

from app.core.config import settings
from app.models.menu import MenuItem

logger = logging.getLogger("uvicorn.error")  # shows in the uvicorn console

engine = create_async_engine(settings.database_url)


async def get_session():
    """One async DB session per request; logs when it opens and closes."""
    logger.info("Database session opened")
    async with AsyncSession(engine, expire_on_commit=False) as session:
        try:
            yield session
        finally:
            logger.info("Database session closed")


SessionDep = Annotated[AsyncSession, Depends(get_session)]


async def create_tables() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)


async def seed_menu() -> None:
    """Insert the starter menu the first time the table is empty."""
    async with AsyncSession(engine) as session:
        if (await session.exec(select(MenuItem))).first() is None:
            session.add_all([
                MenuItem(name="Pizza", price=12.99, description="Delicious cheese pizza"),
                MenuItem(name="Burger", price=8.99, description="Juicy beef burger with lettuce and tomato"),
                MenuItem(name="Salad", price=7.99, available=False, description="Fresh mixed salad"),
            ])
            await session.commit()
