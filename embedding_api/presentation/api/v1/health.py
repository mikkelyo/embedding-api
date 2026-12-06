"""Liveness and readiness probes, unauthenticated so load balancers can call them."""

from fastapi import APIRouter
from fastapi.responses import PlainTextResponse

from embedding_api.constants.static_messages import StaticMessages
from embedding_api.di_container import container
from embedding_api.presentation.api.v1.error_responses import ERROR_RESPONSES

router = APIRouter(prefix="/health", tags=["health"])


@router.get("/live", response_class=PlainTextResponse)
async def live() -> str:
    """Report that the process is up; does no work."""
    return StaticMessages.HEALTH_OK


@router.get("/ready", response_class=PlainTextResponse, responses=ERROR_RESPONSES)
async def ready() -> str:
    """Report that the model can embed a text right now."""
    await container.services.health_service().check_ready()
    return StaticMessages.HEALTH_OK
