from fastapi.testclient import TestClient

from backend.app import app
from backend.config import Config


def test_server_root_path_prefixes_routes() -> None:
    """The app publishes API_PATH. The proxy forwards that prefix unchanged."""
    with TestClient(app) as client:
        prefixed = client.get(f"{Config.API_PATH}/user")
        bare = client.get("/user")

    assert prefixed.status_code == 401
    assert bare.status_code == 401
