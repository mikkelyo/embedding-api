"""Tests for the authentication dependency and the last-resort handler."""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from embedding_api.presentation.api.security import AUTH
from embedding_api.presentation.api.v1.exception_handlers import (
    register_exception_handlers,
)

AUTH_HEADERS = {"Authorization": "Bearer test-service-api-key"}


@pytest.fixture
def client() -> TestClient:
    """Serve a protected route, plus a route that always fails."""
    app = FastAPI()
    register_exception_handlers(app)

    @app.get("/protected", dependencies=AUTH)
    async def protected() -> dict[str, bool]:
        return {"ok": True}

    @app.get("/boom", dependencies=AUTH)
    async def boom() -> dict[str, bool]:
        raise ValueError("nothing anticipated this")

    # Starlette re-raises an unhandled error after the last-resort handler responds.
    return TestClient(app, raise_server_exceptions=False)


class TestAuth:
    """Cases for the bearer-token check."""

    def test_serves_a_caller_with_the_right_token(self, client: TestClient) -> None:
        """The configured token unlocks the route."""
        response = client.get("/protected", headers=AUTH_HEADERS)

        assert response.status_code == 200

    def test_rejects_a_missing_token(self, client: TestClient) -> None:
        """No token renders through the error contract as a 401."""
        response = client.get("/protected")

        assert response.status_code == 401
        assert response.json()["ErrorCode"] == "api/authentication-error"

    def test_rejects_a_wrong_token(self, client: TestClient) -> None:
        """A token that does not match is treated like no token."""
        response = client.get(
            "/protected", headers={"Authorization": "Bearer wrong-token"}
        )

        assert response.status_code == 401


class TestUnhandledExceptions:
    """Cases for failures no handler anticipated."""

    def test_renders_through_the_shared_error_contract(
        self, client: TestClient
    ) -> None:
        """Callers never see a bare 500 outside the documented error DTO."""
        response = client.get("/boom", headers=AUTH_HEADERS)

        assert response.status_code == 500
        assert response.json() == {
            "Type": "https://httpstatuses.com/500",
            "Title": "Internal Server Error",
            "Status": 500,
            "Detail": "An unexpected error occurred.",
            "ErrorCode": "api/error",
        }
