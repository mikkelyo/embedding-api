"""Composition root for the HTTP process: builds and serves the FastAPI app."""

import time
import uuid
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from os import getenv

import uvicorn
from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware

from config import settings
from embedding_api.di_container import container
from embedding_api.infrastructure.logging.logger_factory import configure_logging
from embedding_api.presentation.api import register_exception_handlers, router

configure_logging(level=settings.log_level)
logger = container.infrastructure.logger()

APP_NAME = getenv("APP_NAME", "embedding_api")
REQUEST_ID_HEADER = "X-Request-Id"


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
    docs_url="/apidocs",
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


if __name__ == "__main__":
    uvicorn.run(
        "api:app",
        host=getenv("HOST", "127.0.0.1"),
        port=int(getenv("PORT", "8080")),
        reload=settings.is_local,
    )
