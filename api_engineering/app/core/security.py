"""Password hashing, JWT creation and the (demo) user store."""
from datetime import datetime, timedelta, timezone

import jwt
from pwdlib import PasswordHash

from app.core.config import settings

password_hash = PasswordHash.recommended()

# Demo user store. Replace with a real table before using this for anything real.
USERS = {
    "neetesh": {
        "username": "neetesh",
        "hashed_password": password_hash.hash("secret123"),  # demo password
    },
}


def authenticate_user(username: str, password: str) -> dict | None:
    user = USERS.get(username)
    if not user or not password_hash.verify(password, user["hashed_password"]):
        return None
    return user


def create_access_token(sub: str, minutes: int | None = None) -> str:
    minutes = minutes or settings.access_token_minutes
    exp = datetime.now(timezone.utc) + timedelta(minutes=minutes)
    return jwt.encode({"sub": sub, "exp": exp}, settings.secret_key, algorithm="HS256")
