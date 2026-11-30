from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.api.router import router as api_router
from backend.app.config.settings import settings
from backend.app.core.exceptions import (
    DuplicateResourceException,
    ResourceNotFoundException,
    ValidationException,
)
from backend.app.core.handlers import (
    duplicate_resource_handler,
    resource_not_found_handler,
    unhandled_exception_handler,
    validation_handler,
)
from backend.app.core.logger import logger
from backend.app.middleware.logging import LoggingMiddleware

logger.info("Strategix AI Started Successfully")


# `debug` is deliberately not passed through from settings.DEBUG:
# Starlette's debug mode returns full stack traces to API clients on
# unhandled errors. Tracebacks are logged server-side instead (see
# unhandled_exception_handler).
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
)


# ============================================================
# Middleware
# ============================================================

app.add_middleware(LoggingMiddleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)


# ============================================================
# Exception Handlers
# ============================================================

app.add_exception_handler(
    ResourceNotFoundException,
    resource_not_found_handler,
)

app.add_exception_handler(
    DuplicateResourceException,
    duplicate_resource_handler,
)

app.add_exception_handler(
    ValidationException,
    validation_handler,
)

app.add_exception_handler(
    Exception,
    unhandled_exception_handler,
)


# ============================================================
# API Routes
# ============================================================

app.include_router(api_router)


# ============================================================
# Root Endpoint
# ============================================================

@app.get("/")
async def root():
    return {
        "message": "Welcome to Strategix AI",
        "version": settings.APP_VERSION,
    }