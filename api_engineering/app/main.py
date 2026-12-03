"""Application factory: wires settings, middleware, lifespan and routers."""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.db.session import create_tables, engine, seed_menu
from app.routers import auth, customers, items, menu, orders, root


@asynccontextmanager
async def lifespan(app: FastAPI):
    await create_tables()
    if settings.seed_menu:
        await seed_menu()
    yield
    await engine.dispose()  # close pooled connections on shutdown


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.app_title,
        description=settings.app_description,
        version=settings.app_version,
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    for module in (root, items, menu, orders, customers, auth):
        app.include_router(module.router)
    return app


app = create_app()
