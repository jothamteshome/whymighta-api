import pytest
import secrets
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
from server.main import create_app

ALLOWED_ORIGIN = "https://allowed.example"

@pytest.fixture(autouse=True)
def env(monkeypatch, tmp_path):
    monkeypatch.setenv("ENV", "production")
    monkeypatch.setenv("CORS_ORIGINS", ALLOWED_ORIGIN)
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    monkeypatch.setenv("SECRET_SANTA_ADMIN_KEY", secrets.token_urlsafe(32))
    monkeypatch.setenv("SECRET_SANTA_JOIN_CODE", "test-join-code")
    monkeypatch.setenv("SECRET_SANTA_STATE_KEY", Fernet.generate_key().decode())


@pytest.fixture
def client():
    return TestClient(create_app(), base_url="https://testserver")