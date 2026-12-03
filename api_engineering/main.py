"""Entry-point shim so `uvicorn main:app --reload` keeps working.

The application itself lives in the `app` package (see app/main.py).
"""
from app.main import app  # noqa: F401
