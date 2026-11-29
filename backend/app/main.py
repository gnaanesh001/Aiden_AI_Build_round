"""FastAPI application entry point.

Configures middleware, error handlers, and mounts API routers.
Routers are thin—they delegate to service modules. No business logic lives here.
"""

from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.api import analysis, datasets, health, recommendations
from app.api.errors import register_error_handlers
from app.core.config import get_settings
from app.core.logging import generate_request_id, request_id_var, setup_logging
from app.db import init_db

settings = get_settings()
setup_logging(settings.LOG_LEVEL)

# Ensure DB tables exist on application startup
init_db()

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    docs_url="/docs",
    redoc_url="/redoc",
)

# --- CORS ---
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --- Request-ID middleware ---
@app.middleware("http")
async def request_id_middleware(request: Request, call_next):
    """Attach a unique request ID to every request for log correlation."""
    rid = generate_request_id()
    request_id_var.set(rid)
    response = await call_next(request)
    response.headers["X-Request-ID"] = rid
    return response


# --- Error handlers ---
register_error_handlers(app)

# --- Routers ---
app.include_router(health.router, prefix="/api")
app.include_router(datasets.router, prefix="/api")
app.include_router(analysis.router, prefix="/api")
app.include_router(recommendations.router, prefix="/api")
