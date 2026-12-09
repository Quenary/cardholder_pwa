from unittest.mock import AsyncMock

from fastapi.testclient import TestClient

from backend.app import app
from backend.config import Config


def test_server_root_path_prefixes_routes(monkeypatch) -> None:
    """The app publishes API_PATH. The proxy forwards that prefix unchanged.

    Startup opens the configured database. This check is only about routing,
    so those calls stay out of the test. CI has no database file at the
    default path, and a missing directory fails the open.
    """
    monkeypatch.setattr("backend.app.warn_if_two_factor_key_unusable", AsyncMock())
    monkeypatch.setattr("backend.app.issue_owner_setup_token", AsyncMock())
    monkeypatch.setattr("backend.app.cleanup", AsyncMock())

    with TestClient(app) as client:
        prefixed = client.get(f"{Config.API_PATH}/user")
        bare = client.get("/user")

    assert prefixed.status_code == 401
    assert bare.status_code == 401
