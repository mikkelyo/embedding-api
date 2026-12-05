"""Version 1 of the HTTP API."""

from fastapi import APIRouter

from embedding_api.presentation.api.v1 import health
from embedding_api.presentation.api.v1.exception_handlers import (
    register_exception_handlers,
)

router = APIRouter()
router.include_router(health.router)

__all__ = ["register_exception_handlers", "router"]
