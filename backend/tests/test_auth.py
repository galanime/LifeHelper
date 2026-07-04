from fastapi.testclient import TestClient

from app.main import app
from app import auth as auth_module


client = TestClient(app)


def test_routes_work_without_auth_when_disabled() -> None:
    response = client.get("/api/tools")
    assert response.status_code == 200


def test_routes_require_token_when_auth_enabled() -> None:
    previous_enable_auth = auth_module.settings.enable_auth
    previous_token = auth_module.settings.api_bearer_token
    auth_module.settings.enable_auth = True
    auth_module.settings.api_bearer_token = "secret-token"

    try:
        missing = client.get("/api/tools")
        invalid = client.get("/api/tools", headers={"Authorization": "Bearer wrong"})
        valid = client.get("/api/tools", headers={"Authorization": "Bearer secret-token"})

        assert missing.status_code == 401
        assert invalid.status_code == 401
        assert valid.status_code == 200
    finally:
        auth_module.settings.enable_auth = previous_enable_auth
        auth_module.settings.api_bearer_token = previous_token
