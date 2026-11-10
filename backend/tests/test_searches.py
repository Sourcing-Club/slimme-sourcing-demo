"""GET /api/v1/searches en de OpenAPI-spec waar de frontend zijn types uit maakt."""

from fastapi.testclient import TestClient


def test_list_searches_needs_login(client: TestClient) -> None:
    response = client.get("/api/v1/searches")

    assert response.status_code == 401
    assert response.headers["content-type"].startswith("application/problem+json")
    assert response.json()["title"] == "Je bent niet (meer) ingelogd"


def test_list_searches_returns_empty_list_for_now(recruiter_client: TestClient) -> None:
    response = recruiter_client.get("/api/v1/searches")

    assert response.status_code == 200
    assert response.json() == []


def test_openapi_spec_uses_camel_case_and_problem_json(client: TestClient) -> None:
    spec = client.get("/openapi.json").json()
    schemas = spec["components"]["schemas"]

    assert set(schemas["SearchSummary"]["properties"]) == {
        "id",
        "vacancyTitle",
        "status",
        "candidateCount",
        "createdAt",
        "expiresAt",
    }
    # Dezelfde namen als de types in de frontend (docs/backend-contract.md).
    assert set(schemas["User"]["properties"]) == {"id", "email", "role"}
    assert set(schemas["LoginRequest"]["properties"]) == {"email", "password"}
    assert {"type", "title", "status", "detail", "correlationId", "invalidParams"} <= set(
        schemas["ProblemDetails"]["properties"]
    )
    errors = spec["paths"]["/api/v1/searches"]["get"]["responses"]["default"]
    assert "application/problem+json" in errors["content"]
    # Geen FastAPI-standaardfout: alle fouten zijn problem+json.
    assert "HTTPValidationError" not in schemas
