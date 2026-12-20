"""Authentication endpoints.

Passwords are stored as salted PBKDF2 hashes. Successful logins set
httpOnly/Secure/SameSite=Strict cookies for the browser and also return the
tokens in the body for API clients and automated tests.
"""

from __future__ import annotations

import threading
import time
from collections import defaultdict, deque

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..audit import log_action
from ..auth import (
    REFRESH_COOKIE,
    clear_auth_cookies,
    create_access_token,
    create_refresh_token,
    current_user,
    decode_token,
    hash_password,
    optional_user,
    set_auth_cookies,
    verify_password,
)
from ..config import settings
from ..database import get_db
from ..models import User
from ..schemas import (
    LoginRequest,
    RefreshRequest,
    RegisterRequest,
    TokenResponse,
    UserResponse,
)

router = APIRouter(prefix="/api/auth", tags=["auth"])

# Minimal per-account brute-force protection. A shared Redis counter should
# replace this when the API runs on more than one instance.
_failures: dict[str, deque[float]] = defaultdict(deque)
_lock = threading.Lock()
MAX_FAILURES = 8
LOCKOUT_SECONDS = 300


def _client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def _check_lockout(key: str) -> None:
    now = time.time()
    with _lock:
        attempts = _failures[key]
        while attempts and now - attempts[0] >= LOCKOUT_SECONDS:
            attempts.popleft()
        if len(attempts) >= MAX_FAILURES:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many failed attempts. Try again in a few minutes.",
            )


def _record_failure(key: str) -> None:
    with _lock:
        _failures[key].append(time.time())


def _clear_failures(key: str) -> None:
    with _lock:
        _failures.pop(key, None)


def _tokens(user: User) -> tuple[str, str, TokenResponse]:
    access = create_access_token(user.id)
    refresh = create_refresh_token(user.id)
    body = TokenResponse(
        access_token=access,
        refresh_token=refresh,
        expires_in=settings.access_token_expire_minutes * 60,
        user=UserResponse.model_validate(user),
    )
    return access, refresh, body


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(
    payload: RegisterRequest, request: Request, response: Response, db: Session = Depends(get_db)
) -> TokenResponse:
    if settings.is_production and not settings.allow_guest and not getattr(settings, "allow_signup", True):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Sign-up is disabled")
    email = payload.email.lower()
    exists = db.scalar(select(User).where(User.email == email))
    if exists is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email is already registered")
    user = User(
        name=payload.name.strip(),
        email=email,
        hashed_password=hash_password(payload.password),
        is_active=True,
    )
    db.add(user)
    db.flush()
    log_action(db, "auth.register", user.id, user.id, "account created")
    db.commit()

    access, refresh, body = _tokens(user)
    set_auth_cookies(response, access, refresh)
    return body


@router.post("/login", response_model=TokenResponse)
def login(
    payload: LoginRequest, request: Request, response: Response, db: Session = Depends(get_db)
) -> TokenResponse:
    email = payload.email.lower()
    key = f"{email}:{_client_ip(request)}"
    _check_lockout(key)
    user = db.scalar(select(User).where(User.email == email))
    if user is None or not user.is_active or not verify_password(payload.password, user.hashed_password):
        _record_failure(key)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")
    _clear_failures(key)
    log_action(db, "auth.login", user.id, user.id, "successful login")
    db.commit()
    access, refresh, body = _tokens(user)
    set_auth_cookies(response, access, refresh)
    return body


@router.post("/refresh", response_model=TokenResponse)
def refresh(
    request: Request,
    response: Response,
    payload: RefreshRequest | None = None,
    db: Session = Depends(get_db),
) -> TokenResponse:
    token = (payload.refresh_token if payload else None) or request.cookies.get(REFRESH_COOKIE)
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token required")
    user_id = decode_token(token, "refresh")
    user = db.get(User, user_id) if user_id else None
    if user is None or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token")
    access, new_refresh, body = _tokens(user)
    set_auth_cookies(response, access, new_refresh)
    return body


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    response: Response,
    user: User = Depends(optional_user),
    db: Session = Depends(get_db),
) -> Response:
    if user is not None:
        log_action(db, "auth.logout", user.id, user.id, "signed out")
        db.commit()
    response.status_code = status.HTTP_204_NO_CONTENT
    clear_auth_cookies(response)
    return response


@router.get("/me", response_model=UserResponse)
def me(user: User = Depends(current_user)) -> UserResponse:
    return UserResponse.model_validate(user)
