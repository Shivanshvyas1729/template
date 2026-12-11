from contextlib import contextmanager
from typing import Any

from psycopg_pool import ConnectionPool

from app.config import settings

# Lazy singleton connection pool so connections are reused across requests
_pool: ConnectionPool | None = None


def init_db_pool() -> ConnectionPool:
    # Create the pool once on startup (or on first DB request)
    global _pool
    if _pool is None:
        _pool = ConnectionPool(
            conninfo=settings.database_url,
            min_size=1,
            max_size=10,
            open=True,
        )
    return _pool


def close_db_pool() -> None:
    # Gracefully close all pooled connections on app shutdown
    global _pool
    if _pool is not None:
        _pool.close()
        _pool = None


@contextmanager
def get_db_conn() -> Any:
    # Borrow a connection from the pool and automatically return it when done
    pool = init_db_pool()
    with pool.connection() as conn:
        yield conn
