"""Tests for the app-level routes and the OpenAPI document."""

from fastapi.testclient import TestClient

from api import app

client = TestClient(app)


def test_root_redirects_to_the_docs() -> None:
    """Visitors to ``/`` land on Swagger instead of a 404."""
    response = client.get("/", follow_redirects=False)

    assert response.status_code == 307
    assert response.headers["location"] == "/apidocs"


def test_openapi_documents_400_not_422() -> None:
    """Validation errors are documented as the 400 ErrorResponse they really are."""
    schema = client.get("/apispec_1.json").json()

    responses = schema["paths"]["/v1/embed"]["post"]["responses"]
    assert "422" not in responses
    assert "400" in responses
    assert "HTTPValidationError" not in schema["components"]["schemas"]
