from fastapi.testclient import TestClient
from server.main import create_app

ALLOWED_ORIGIN = "https://allowed.example"


def preflight(client: TestClient, origin: str = ALLOWED_ORIGIN, method: str = "GET", headers: str | None = None):
    request_headers = {"Origin": origin, "Access-Control-Request-Method": method}
    if headers:
        request_headers["Access-Control-Request-Headers"] = headers
    return client.options("/health", headers=request_headers)


# ------------- Health -------------
def test_health_returns_ok(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.text == "ok"


# ------------- CORS -------------
def test_preflight_from_allowed_origin_is_accepted(client):
    response = preflight(client)

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == ALLOWED_ORIGIN
    assert response.headers["access-control-allow-credentials"] == "true"


def test_preflight_from_other_origin_is_rejected(client):
    response = preflight(client, origin="https://evil.example")

    assert response.status_code == 400
    assert "access-control-allow-origin" not in response.headers


def test_preflight_with_unlisted_method_is_rejected(client):
    response = preflight(client, method="PATCH")

    assert response.status_code == 400


def test_preflight_with_unlisted_header_is_rejected(client):
    response = preflight(client, method="POST", headers="x-other")

    assert response.status_code == 400


def test_preflight_allows_json_and_admin_key_headers(client):
    response = preflight(client, method="POST", headers="content-type,x-admin-key")

    assert response.status_code == 200


# ------------- Request Limits -------------
def test_oversized_body_is_rejected(client):
    response = client.post(
        "/health", content=b"x" * 20_000, headers={"Content-Type": "application/json"}
    )

    assert response.status_code == 413


# ------------- Docs -------------
def test_docs_are_hidden_in_production(client):
    assert client.get("/docs").status_code == 404
    assert client.get("/redoc").status_code == 404
    assert client.get("/openapi.json").status_code == 404


def test_docs_are_available_in_development(monkeypatch):
    monkeypatch.setenv("ENV", "development")
    client = TestClient(create_app())

    assert client.get("/docs").status_code == 200
    assert client.get("/redoc").status_code == 200
    assert client.get("/openapi.json").status_code == 200