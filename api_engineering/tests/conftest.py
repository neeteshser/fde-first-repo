import os
import tempfile
from pathlib import Path

# Must be set before `app` is imported: the engine reads DATABASE_URL at import time.
_DB_FILE = Path(tempfile.gettempdir()) / "api_engineering_pytest.db"
os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{_DB_FILE.as_posix()}"
os.environ["SECRET_KEY"] = "test-secret-key-0123456789abcdef0123456789"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402


@pytest.fixture
def client():
    """A fresh, seeded database for every test (lifespan creates + seeds it)."""
    _DB_FILE.unlink(missing_ok=True)
    with TestClient(app) as c:
        yield c
    _DB_FILE.unlink(missing_ok=True)
