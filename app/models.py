from pydantic import BaseModel, Field


class RegisterRequest(BaseModel):
    # Validated payload for user registration
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=8, max_length=128)


class LoginRequest(BaseModel):
    # Validated payload for user login
    username: str = Field(..., min_length=1, max_length=50)
    password: str = Field(..., min_length=1, max_length=128)


class RefreshRequest(BaseModel):
    # Payload to exchange a valid refresh token for a new access token
    refresh_token: str = Field(..., min_length=1)


class TokenResponse(BaseModel):
    # Standard JWT login/register response
    access_token: str
    refresh_token: str | None = None
    token_type: str = "bearer"


class PaginatedResponse[T](BaseModel):
    # Reusable pagination envelope for any list endpoint
    items: list[T]
    total: int
    limit: int
    offset: int
