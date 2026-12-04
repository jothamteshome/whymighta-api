import pytest
from fastapi.testclient import TestClient
from server.main import create_app

ALLOWED_ORIGIN = "https://allowed.example"

@pytest.fixture(autouse=True)
def env(monkeypatch, tmp_path):
    monkeypatch.setenv("ENV", "production")
    monkeypatch.setenv("CORS_ORIGINS", ALLOWED_ORIGIN)
    monkeypatch.setenv("DATA_DIR", str(tmp_path))


@pytest.fixture
def client():
    return TestClient(create_app(), base_url="https://testserver")