from collections import defaultdict
from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import os
import threading
import time
import jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session
from app.core.config import settings
from app.core.database import get_db
from app.models.cashflow import UserAccount

security = HTTPBearer(auto_error=False)

_LOGIN_ATTEMPTS: dict[str, list[float]] = defaultdict(list)
_RATE_LOCK = threading.Lock()
_RATE_WINDOW_SEC = 60.0
_RATE_MAX_ATTEMPTS = 15


def check_login_rate_limit(request: Request, email: str) -> None:
    """Sliding-window rate limiter per client IP + email."""
    ip = request.client.host if request.client else "unknown"
    key = f"{ip}:{email.strip().lower()}"
    now = time.monotonic()
    with _RATE_LOCK:
        recent = [t for t in _LOGIN_ATTEMPTS[key] if now - t < _RATE_WINDOW_SEC]
        if len(recent) >= _RATE_MAX_ATTEMPTS:
            _LOGIN_ATTEMPTS[key] = recent
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many login attempts. Please wait before retrying.",
            )
        recent.append(now)
        _LOGIN_ATTEMPTS[key] = recent


def hash_password(password: str) -> str:
    salt = os.urandom(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 120_000)
    return f"pbkdf2_sha256$120000${salt.hex()}${dk.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    parts = stored_hash.split("$")
    if len(parts) != 4 or parts[0] != "pbkdf2_sha256":
        return False
    try:
        iters = int(parts[1])
        salt = bytes.fromhex(parts[2])
        expected = bytes.fromhex(parts[3])
    except ValueError:
        return False
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, iters)
    return hmac.compare_digest(dk, expected)


def create_access_token(email: str, role: str) -> str:
    payload = {
        "sub": email,
        "role": role,
        "exp": datetime.now(timezone.utc) + timedelta(hours=8),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm="HS256")


def get_current_user(
    creds: HTTPAuthorizationCredentials | None = Depends(security),
    db: Session = Depends(get_db),
) -> dict:
    if not creds:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing token")
    try:
        payload = jwt.decode(creds.credentials, settings.jwt_secret, algorithms=["HS256"])
        email = payload.get("sub")
        if not email:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
    except jwt.PyJWTError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token") from exc

    acc = db.query(UserAccount).filter_by(email=email).first()
    if not acc or not acc.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User inactive or not found")
    return {"id": acc.id, "email": acc.email, "role": acc.role, "full_name": acc.full_name}


def require_planner(user: dict = Depends(get_current_user)) -> dict:
    if user["role"] not in {"OWNER", "FINANCE_MANAGER"}:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Read-only role")
    return user
