"""Password hashing (bcrypt) and JWT creation/verification (HS256)."""
from datetime import timedelta
from typing import Optional

import bcrypt
import jwt

from app.config.settings import Settings
from app.utils.timeutil import utcnow


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, hashed: str) -> bool:
    if len(password.encode()) > 72: return False
    try:
        return bcrypt.checkpw(password.encode("utf-8")[:72], hashed.encode("utf-8"))
    except ValueError:
        return False


def create_access_token(user_id: str, role: str, settings: Settings, version: int = 0) -> tuple[str, int]:
    expires = timedelta(minutes=settings.access_token_expire_minutes)
    now = utcnow()
    payload = {"ver": version, "sub": user_id, "role": role, "iat": now, "exp": now + expires}
    token = jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)
    return token, int(expires.total_seconds())


def decode_token(token: str, settings: Settings) -> Optional[dict]:
    try:
        return jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
    except jwt.PyJWTError:
        return None
