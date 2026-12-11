import datetime

import bcrypt
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel

from app.config import settings

# Extracts "Authorization: Bearer <token>" from incoming requests
security = HTTPBearer()


class User(BaseModel):
    # Authenticated user identity decoded from JWT claims
    username: str
    role: str = "user"


def hash_password(plain_password: str) -> str:
    # One-way bcrypt hash with salt before storing in the database
    return bcrypt.hashpw(plain_password.encode("utf-8"), bcrypt.gensalt(rounds=12)).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    # Verify incoming plaintext password against stored bcrypt hash
    return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))


def create_access_token(
    subject: str,
    expires_delta_seconds: int | None = None,
    role: str = "user",
) -> str:
    # Fall back to configured default lifetime when no custom duration is passed
    if expires_delta_seconds is None:
        expires_delta_seconds = settings.jwt_expiration_minutes * 60

    now = datetime.datetime.now(datetime.UTC)
    expire = now + datetime.timedelta(seconds=expires_delta_seconds)
    payload = {"sub": subject, "exp": expire, "iat": now, "role": role, "type": "access"}
    return jwt.encode(payload, settings.jwt_secret, algorithm="HS256")


def create_refresh_token(subject: str, role: str = "user") -> str:
    # Longer-lived token used only to issue fresh access tokens
    now = datetime.datetime.now(datetime.UTC)
    expire = now + datetime.timedelta(days=settings.jwt_refresh_expiration_days)
    payload = {"sub": subject, "exp": expire, "iat": now, "role": role, "type": "refresh"}
    return jwt.encode(payload, settings.jwt_secret, algorithm="HS256")


def decode_token(token: str, expected_type: str = "access") -> User:
    # Verify signature, expiration, and token type
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=["HS256"])
        if payload.get("type", "access") != expected_type:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token type",
            )
        sub = payload.get("sub")
        if not isinstance(sub, str) or not sub:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid authentication token",
            )
        return User(username=sub, role=str(payload.get("role", "user")))
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired",
        ) from None
    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token",
        ) from None


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> User:
    # FastAPI dependency: ensures caller is logged in ("Who are you?")
    return decode_token(credentials.credentials, expected_type="access")


def require_role(*allowed_roles: str):
    # FastAPI dependency factory: enforces RBAC permissions ("What can you do?")
    def _role_checker(user: User = Depends(get_current_user)) -> User:
        if user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions",
            )
        return user

    return _role_checker
