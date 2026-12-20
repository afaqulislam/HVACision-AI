"""Authentication and ownership helpers.

Passwords use PBKDF2-HMAC-SHA256 with per-user salts. Tokens are signed HS256
JWTs with the server-only SECRET_KEY. In the browser, tokens are stored in httpOnly cookies with Secure in HTTPS mode
and SameSite=None across deployed frontend/backend domains; API clients may use
a Bearer header. In production guest access is disabled.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any

import jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.responses import Response
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from .config import settings
from .database import GUEST_USER_ID, get_db
from .models import User

ACCESS_COOKIE = "hv_access"
REFRESH_COOKIE = "hv_refresh"
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login", auto_error=False)


def signing_key() -> str:
    return settings.secret_key or "development-only-insecure-key-change-me"


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    iterations = settings.auth_pbkdf2_iterations
    derived = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
    return "pbkdf2_sha256${}${}${}".format(
        iterations,
        base64.urlsafe_b64encode(salt).decode(),
        base64.urlsafe_b64encode(derived).decode(),
    )


def verify_password(password: str, stored: str | None) -> bool:
    if not stored:
        return False
    try:
        algorithm, iterations, salt_b64, hash_b64 = stored.split("$")
        if algorithm != "pbkdf2_sha256":
            return False
        derived = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            base64.urlsafe_b64decode(salt_b64),
            int(iterations),
        )
        return hmac.compare_digest(derived, base64.urlsafe_b64decode(hash_b64))
    except (ValueError, TypeError):
        return False


def _token(user_id: str, token_type: str, expires: datetime) -> str:
    payload = {
        "sub": user_id,
        "type": token_type,
        "iat": datetime.now(timezone.utc),
        "exp": expires,
        "jti": secrets.token_hex(8),
    }
    return jwt.encode(payload, signing_key(), algorithm="HS256")


def create_access_token(user_id: str) -> str:
    return _token(
        user_id,
        "access",
        datetime.now(timezone.utc) + timedelta(minutes=settings.access_token_expire_minutes),
    )


def create_refresh_token(user_id: str) -> str:
    return _token(
        user_id,
        "refresh",
        datetime.now(timezone.utc) + timedelta(days=settings.refresh_token_expire_days),
    )


def decode_token(token: str, expected_type: str) -> str | None:
    try:
        payload: dict[str, Any] = jwt.decode(token, signing_key(), algorithms=["HS256"])
    except jwt.PyJWTError:
        return None
    if payload.get("type") != expected_type:
        return None
    subject = payload.get("sub")
    return str(subject) if subject else None


def set_auth_cookies(response: Response, access: str, refresh: str) -> None:
    secure = settings.https_only
    samesite = settings.cookie_samesite_value
    response.set_cookie(
        ACCESS_COOKIE,
        access,
        max_age=settings.access_token_expire_minutes * 60,
        httponly=True,
        secure=secure,
        samesite=samesite,
        path="/",
    )
    response.set_cookie(
        REFRESH_COOKIE,
        refresh,
        max_age=settings.refresh_token_expire_days * 86400,
        httponly=True,
        secure=secure,
        samesite=samesite,
        path="/api/auth",
    )


def clear_auth_cookies(response: Response) -> None:
    secure = settings.https_only
    samesite = settings.cookie_samesite_value
    response.delete_cookie(ACCESS_COOKIE, path="/", secure=secure, samesite=samesite)
    response.delete_cookie(REFRESH_COOKIE, path="/api/auth", secure=secure, samesite=samesite)


def token_from_request(request: Request, bearer: str | None) -> str | None:
    if bearer:
        return bearer
    return request.cookies.get(ACCESS_COOKIE)


def _ensure_guest(db: Session) -> User:
    guest = db.get(User, GUEST_USER_ID)
    if guest is None:
        guest = User(
            id=GUEST_USER_ID,
            name="Guest",
            email="guest@hvacision.local",
            hashed_password=None,
        )
        db.add(guest)
        db.commit()
    return guest


def current_user(
    request: Request,
    token: str | None = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Require an authenticated user (or a guest only when explicitly allowed)."""
    raw = token_from_request(request, token)
    if not raw:
        if settings.allow_guest:
            return _ensure_guest(db)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    user_id = decode_token(raw, "access")
    user = db.get(User, user_id) if user_id else None
    if user is None or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token")
    return user


def optional_user(
    request: Request,
    token: str | None = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User | None:
    """Used by public endpoints such as /api/health and authentication routes."""
    raw = token_from_request(request, token)
    if not raw:
        return None
    user_id = decode_token(raw, "access")
    user = db.get(User, user_id) if user_id else None
    return user if user and user.is_active else None


def require_admin(user: User = Depends(current_user)) -> User:
    if not user.is_admin:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Administrator access required")
    return user
