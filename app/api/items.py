from fastapi import APIRouter, Depends, HTTPException, Query

from app.middleware.auth import User, get_current_user, require_role
from app.middleware.rate_limiter import is_allowed_user
from app.models import PaginatedResponse

# Example feature router — rename or delete this file for your own app's domain
router = APIRouter(prefix="/items", tags=["items"])


@router.get("/", response_model=PaginatedResponse[dict])
def list_items(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    user: User = Depends(get_current_user),
) -> PaginatedResponse[dict]:
    # Enforce per-user rate limit on authenticated endpoints
    allowed, _, _ = is_allowed_user(user.username)
    if not allowed:
        raise HTTPException(status_code=429, detail="Rate limit exceeded")

    # Replace with real DB query using limit & offset
    sample_items = [{"id": 1, "name": "Example item", "owner": user.username}]
    return PaginatedResponse(
        items=sample_items[offset : offset + limit],
        total=len(sample_items),
        limit=limit,
        offset=offset,
    )


@router.delete("/{item_id}")
def delete_item(
    item_id: int,
    admin: User = Depends(require_role("admin")),
) -> dict[str, int | str]:
    # Example admin-only endpoint protected by RBAC
    return {"deleted": item_id, "by": admin.username}
