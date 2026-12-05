"""Authentication dependency applied to every protected route."""

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from config import settings
from embedding_api.constants.static_messages import StaticMessages
from embedding_api.domain.exceptions.authentication_exception import (
    AuthenticationException,
)

bearer_scheme = HTTPBearer(auto_error=False)


async def require_api_key(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> None:
    """Reject requests that do not carry the configured bearer token."""
    if credentials is None or credentials.credentials != settings.service_api_key:
        raise AuthenticationException(detail=StaticMessages.INVALID_API_KEY)


AUTH = [Depends(require_api_key)]
