import threading
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from backend.app.api.router import router as api_router
from backend.app.config.settings import settings
from backend.app.core.exceptions import (
    DuplicateResourceException,
    InvalidFieldException,
    ResourceNotFoundException,
    ValidationException,
)
from backend.app.core.handlers import (
    duplicate_resource_handler,
    invalid_field_handler,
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
def _warm_knowledge_base() -> None:
    """Embed the knowledge base once in the background, so the first
    question does not wait for the model to load and every passage to be
    embedded (about a minute on first start, under a second after)."""
    from backend.app.database.session import SessionLocal
    from backend.app.rag.pipeline import build_knowledge_base

    db = SessionLocal()
    try:
        knowledge_base = build_knowledge_base(db=db)
        logger.info(
            "Knowledge base ready: %d passages, semantic search %s",
            len(knowledge_base.chunks),
            "on" if knowledge_base.semantic else "off",
        )
    except Exception:  # noqa: BLE001
        logger.exception("Knowledge base warm-up failed; it will be built on first use")
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    if settings.SEMANTIC_SEARCH_ENABLED:
        threading.Thread(target=_warm_knowledge_base, daemon=True).start()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    lifespan=lifespan,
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
    InvalidFieldException,
    invalid_field_handler,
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

if settings.FRONTEND_DIST and Path(settings.FRONTEND_DIST, "index.html").is_file():
    # Deployed: the built dashboard is served from the same address as the
    # API, so the session cookie needs no cross-site setup. Routing is
    # hash-based (#/...), so index.html at "/" covers every page.
    app.mount("/", StaticFiles(directory=settings.FRONTEND_DIST, html=True), name="dashboard")
else:

    @app.get("/")
    async def root():
        return {
            "message": "Welcome to Strategix AI",
            "version": settings.APP_VERSION,
        }