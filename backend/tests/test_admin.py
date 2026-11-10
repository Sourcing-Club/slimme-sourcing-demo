"""Beheer-endpoints zonder database: alleen de beheerder, en in de OpenAPI-spec zoals de frontend ze verwacht.

De inhoud (besluiten, fouten, exports) staat in test_searches_flow.py.
"""

import pytest
from fastapi.testclient import TestClient

ADMIN_PATHS = ["/api/v1/admin/model-quality", "/api/v1/admin/errors", "/api/v1/admin/exports"]


@pytest.mark.parametrize("path", ADMIN_PATHS)
def test_admin_endpoints_need_a_login(client: TestClient, path: str) -> None:
    assert client.get(path).status_code == 401


@pytest.mark.parametrize("path", ADMIN_PATHS)
def test_a_recruiter_gets_403_on_admin_endpoints(recruiter_client: TestClient, path: str) -> None:
    response = recruiter_client.get(path)

    assert response.status_code == 403
    assert response.json()["title"] == "Je hebt geen toegang tot deze gegevens"


def test_openapi_has_the_fields_of_the_frontend_types(client: TestClient) -> None:
    spec = client.get("/openapi.json").json()
    schemas = spec["components"]["schemas"]

    # Dezelfde namen als in frontend/api/types.ts, plus een paar extra velden.
    assert set(schemas["ModelQualityWeek"]["properties"]) == {
        "week",
        "reviewedCount",
        "approvedCount",
        "averageScore",
        "modelVersion",
    }
    assert {"id", "occurredAt", "message", "correlationId"} <= set(schemas["ErrorLogEntry"]["properties"])
    assert {"id", "exportedAt", "userEmail", "searchId", "vacancyTitle", "candidateCount"} <= set(
        schemas["ExportLogEntry"]["properties"]
    )
    assert set(schemas["ExportData"]["properties"]) == {"searchId", "vacancyTitle", "generatedAt", "candidates"}
    assert set(schemas["ExportCandidate"]["properties"]) == {
        "id",
        "name",
        "headline",
        "country",
        "score",
        "explanation",
        "requirements",
        "sources",
        "decision",
    }
    assert {"state", "stateReason"} <= set(schemas["SearchMethod"]["properties"])
    csv_export = spec["paths"]["/api/v1/searches/{search_id}/export.csv"]["get"]["responses"]["200"]
    assert "text/csv" in csv_export["content"]
