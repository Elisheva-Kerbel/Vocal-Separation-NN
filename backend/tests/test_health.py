"""Phase 0 /health smoke tests.

Prove the endpoint is reachable, returns HTTP 200 with the minimal safe payload,
leaks no secrets, and that no out-of-scope application routes exist.
"""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_returns_ok():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "stemspace-backend"}


def test_health_exposes_no_secrets():
    # /health must never leak credentials, keys or connection strings
    # (docs/decisions/DEC-0003 + secrets policy).
    body = client.get("/health").text.lower()
    for leaked in (
        "secret",
        "password",
        "access_key",
        "s3_",
        "database_url",
        "redis",
        "postgres",
        "minio",
    ):
        assert leaked not in body


ALLOWED_PREFIXES = (
    "/health",
    "/auth/",
    "/upload",
    "/songs/",
    "/library",
    "/public/",
    "/admin/",
    "/settings",
    "/subscriptions/",
    "/quota",
)


def test_every_route_lives_under_an_allowed_prefix():
    for path in app.openapi()["paths"]:
        assert path.startswith(ALLOWED_PREFIXES), f"unexpected route: {path}"
