"""Composition root for the HTTP process: builds and serves the FastAPI app."""

import time
import uuid
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from os import getenv
from typing import Any

import uvicorn
from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse

from config import settings
from embedding_api.di_container import container
from embedding_api.infrastructure.logging.logger_factory import configure_logging
from embedding_api.presentation.api import register_exception_handlers, router

configure_logging(level=settings.log_level)
logger = container.infrastructure.logger()

APP_NAME = getenv("APP_NAME", "embedding_api")
REQUEST_ID_HEADER = "X-Request-Id"
DOCS_URL = "/apidocs"


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Load the model before serving, so no request pays for it."""
    container.infrastructure.embedding_adapter()
    logger.info("Started %s version %s.", APP_NAME, settings.version)
    yield
    logger.info("Stopped %s.", APP_NAME)


app = FastAPI(
    title=APP_NAME,
    version=settings.version,
    root_path=getenv("SCRIPT_NAME", ""),
    docs_url=DOCS_URL,
    openapi_url="/apispec_1.json",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.security_config.allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def access_log_middleware(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    """Tag each request with a correlation id and log how it was served."""
    request_id = request.headers.get(REQUEST_ID_HEADER, str(uuid.uuid4()))
    started = time.perf_counter()
    response = await call_next(request)
    logger.info(
        "%s %s -> %s in %.3fs [%s]",
        request.method,
        request.url.path,
        response.status_code,
        time.perf_counter() - started,
        request_id,
    )
    response.headers[REQUEST_ID_HEADER] = request_id
    return response


register_exception_handlers(app)
app.include_router(router)


@app.get("/", include_in_schema=False)
async def root() -> RedirectResponse:
    """Send visitors to the Swagger docs."""
    return RedirectResponse(DOCS_URL)


default_openapi = app.openapi


def openapi() -> dict[str, Any]:
    """Drop FastAPI's default 422 docs: validation errors are 400 ErrorResponses."""
    schema = default_openapi()
    for operations in schema["paths"].values():
        for operation in operations.values():
            operation["responses"].pop("422", None)
    for name in ("HTTPValidationError", "ValidationError"):
        schema["components"]["schemas"].pop(name, None)
    return schema


app.openapi = openapi  # type: ignore[method-assign]


if __name__ == "__main__":
    uvicorn.run(
        "api:app",
        host=getenv("HOST", "127.0.0.1"),
        port=int(getenv("PORT", "8080")),
        reload=settings.is_local,
    )
