from fastapi import Request
from fastapi.responses import JSONResponse

from backend.app.core.exceptions import (
    DuplicateResourceException,
    InvalidFieldException,
    ResourceNotFoundException,
    ValidationException,
)
from backend.app.core.logger import logger


async def resource_not_found_handler(
    request: Request,
    exc: ResourceNotFoundException,
):
    return JSONResponse(
        status_code=404,
        content={
            "detail": f"{exc.resource} not found"
        },
    )


async def duplicate_resource_handler(
    request: Request,
    exc: DuplicateResourceException,
):
    return JSONResponse(
        status_code=409,
        content={
            "detail": f"{exc.resource} already exists"
        },
    )


async def invalid_field_handler(
    request: Request,
    exc: InvalidFieldException,
):
    # Same shape as FastAPI's own validation errors, so clients handle both alike.
    return JSONResponse(
        status_code=422,
        content={
            "detail": [
                {
                    "type": "value_error",
                    "loc": ["body", exc.field],
                    "msg": exc.message,
                }
            ]
        },
    )


async def validation_handler(
    request: Request,
    exc: ValidationException,
):
    return JSONResponse(
        status_code=400,
        content={
            "detail": exc.message
        },
    )


async def unhandled_exception_handler(
    request: Request,
    exc: Exception,
):
    # Full traceback goes to the server log only; the client gets a
    # generic message with no internals, paths, or configuration.
    logger.exception(
        "Unhandled error on %s %s", request.method, request.url.path
    )

    return JSONResponse(
        status_code=500,
        content={
            "detail": "Internal server error"
        },
    )
