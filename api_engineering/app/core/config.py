"""Application settings, read from environment variables."""
import os
from dataclasses import dataclass, field


def _split(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


@dataclass(frozen=True)
class Settings:
    app_title: str = "My API"
    app_description: str = "This is a sample FastAPI application."
    app_version: str = "1.0.0"
    database_url: str = field(
        default_factory=lambda: os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./test.db")
    )
    secret_key: str = field(
        default_factory=lambda: os.getenv(
            "SECRET_KEY", "dev-only-secret-change-me-0123456789abcdef"
        )
    )
    access_token_minutes: int = 30
    cors_origins: list[str] = field(
        default_factory=lambda: _split(
            os.getenv("CORS_ORIGINS", "http://localhost:3000,http://localhost:5173")
        )
    )
    seed_menu: bool = field(
        default_factory=lambda: os.getenv("SEED_MENU", "true").lower() == "true"
    )


settings = Settings()
