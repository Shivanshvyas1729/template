from fastapi import APIRouter, HTTPException, Request, status

from app.config import settings
from app.db import get_db_conn
from app.middleware.auth import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.middleware.rate_limiter import is_allowed_ip
from app.models import LoginRequest, RefreshRequest, RegisterRequest, TokenResponse

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(request: Request, body: RegisterRequest) -> TokenResponse:
    # Limit registration attempts per IP to stop bot spam
    client_ip = request.client.host if request.client else "unknown"
    allowed, _, _ = is_allowed_ip(
        client_ip,
        "/auth/register",
        limit=settings.auth_register_rate_limit_per_hour,
        window_seconds=3600,
    )
    if not allowed:
        raise HTTPException(status_code=429, detail="Rate limit exceeded")

    password_hash = hash_password(body.password)
    with get_db_conn() as conn:
        existing = conn.execute(
            "SELECT 1 FROM users WHERE username = %s",
            (body.username,),
        ).fetchone()
        if existing:
            raise HTTPException(status_code=409, detail="User already exists")

        conn.execute(
            "INSERT INTO users (username, password_hash, role) VALUES (%s, %s, %s)",
            (body.username, password_hash, "user"),
        )
        conn.commit()

    return TokenResponse(
        access_token=create_access_token(body.username, role="user"),
        refresh_token=create_refresh_token(body.username, role="user"),
    )


@router.post("/login", response_model=TokenResponse)
def login(request: Request, body: LoginRequest) -> TokenResponse:
    # Limit login attempts per IP to prevent password brute-forcing
    client_ip = request.client.host if request.client else "unknown"
    allowed, _, _ = is_allowed_ip(
        client_ip,
        "/auth/login",
        limit=settings.auth_login_rate_limit_per_min,
        window_seconds=60,
    )
    if not allowed:
        raise HTTPException(status_code=429, detail="Rate limit exceeded")

    with get_db_conn() as conn:
        row = conn.execute(
            "SELECT password_hash, role FROM users WHERE username = %s",
            (body.username,),
        ).fetchone()

    if row is None or not verify_password(body.password, row[0]):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    role = str(row[1] or "user")
    return TokenResponse(
        access_token=create_access_token(body.username, role=role),
        refresh_token=create_refresh_token(body.username, role=role),
    )


@router.post("/refresh", response_model=TokenResponse)
def refresh_token(body: RefreshRequest) -> TokenResponse:
    # Exchange a valid refresh token for a brand-new access token
    user = decode_token(body.refresh_token, expected_type="refresh")
    return TokenResponse(
        access_token=create_access_token(user.username, role=user.role),
        refresh_token=body.refresh_token,
    )
