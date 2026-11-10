"""Grens op de grootte van een verzoek: een te groot bestand krijgt 413, ook zonder Content-Length."""

from collections.abc import Iterator

from fastapi.testclient import TestClient

from app.core.body_limit import MAX_REQUEST_BYTES


def _assert_too_large(response) -> None:
    assert response.status_code == 413
    assert response.headers["content-type"].startswith("application/problem+json")
    assert response.json()["title"] == "Het bestand is te groot"


def test_too_large_upload_gets_413(recruiter_client: TestClient) -> None:
    response = recruiter_client.post(
        "/api/v1/searches",
        data={"region": "nl", "methodIds": ["linkedin-xray"]},
        files={"vacancyFile": ("vacature.pdf", b"0" * (MAX_REQUEST_BYTES + 1), "application/pdf")},
    )

    _assert_too_large(response)


def _upload_without_length(total: int) -> Iterator[bytes]:
    yield b'--grens\r\nContent-Disposition: form-data; name="vacancyFile"; filename="vacature.pdf"\r\n'
    yield b"Content-Type: application/pdf\r\n\r\n"
    chunk = b"0" * 65536
    for _ in range(total // len(chunk) + 1):
        yield chunk


def test_too_large_upload_without_content_length_also_gets_413(recruiter_client: TestClient) -> None:
    # Zonder Content-Length (chunked) telt de backend wat er binnenkomt.
    response = recruiter_client.post(
        "/api/v1/searches",
        content=_upload_without_length(MAX_REQUEST_BYTES),
        headers={"Content-Type": "multipart/form-data; boundary=grens"},
    )

    _assert_too_large(response)


def test_normal_requests_are_not_affected(recruiter_client: TestClient) -> None:
    response = recruiter_client.post("/api/v1/searches", data={"region": "nl"})

    assert response.status_code == 422
