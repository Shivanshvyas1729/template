from fastapi import APIRouter

from app.db import get_db_conn
from app.middleware.rate_limiter import get_redis_client

router = APIRouter(tags=["health"])


@router.get("/health")
def health_check() -> dict[str, str | bool]:
    # Check Postgres and Redis reachability without crashing if one is down
    db_ok = False
    try:
        with get_db_conn() as conn:
            conn.execute("SELECT 1")
        db_ok = True
    except Exception:
        db_ok = False

    redis_ok = False
    try:
        client = get_redis_client()
        if client is not None:
            client.ping()
            redis_ok = True
    except Exception:
        redis_ok = False

    status = "ok" if db_ok else "degraded"
    return {"status": status, "database": db_ok, "redis": redis_ok}
