"""GET /api/v1/searches en de OpenAPI-spec waar de frontend zijn types uit maakt."""

from fastapi.testclient import TestClient


def test_list_searches_returns_empty_list_for_now(client: TestClient) -> None:
    response = client.get("/api/v1/searches")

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
    assert {"type", "title", "status", "detail", "correlationId", "invalidParams"} <= set(
        schemas["ProblemDetails"]["properties"]
    )
    errors = spec["paths"]["/api/v1/searches"]["get"]["responses"]["default"]
    assert "application/problem+json" in errors["content"]
    # Geen FastAPI-standaardfout: alle fouten zijn problem+json.
    assert "HTTPValidationError" not in schemas
