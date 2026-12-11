import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from loguru import logger

from app.api import auth, health, items
from app.config import settings
from app.db import close_db_pool


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup hook (DB pool initializes lazily on first query, or call init_db_pool() here)
    logger.info("Starting {}", settings.app_name)
    yield
    # Shutdown hook: cleanly close pooled DB connections
    close_db_pool()
    logger.info("Stopped {}", settings.app_name)


app = FastAPI(title=settings.app_name, version="0.1.0", lifespan=lifespan)

# Allow frontend browsers to call this API (lock down CORS_ORIGINS in production)
origins = [o.strip() for o in settings.cors_origins.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def attach_request_id(request: Request, call_next):
    # Attach a unique X-Request-ID to every request/response for easy log tracing
    request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
    request.state.request_id = request_id
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    return response


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    # Catch unexpected crashes so stack traces are logged privately, never leaked to users
    request_id = getattr(request.state, "request_id", "unknown")
    logger.exception("Unhandled error [request_id={}]: {}", request_id, exc)
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error", "request_id": request_id},
    )


# Register modular routers (delete any line below if you remove that feature)
app.include_router(health.router)
app.include_router(auth.router)
app.include_router(items.router)
