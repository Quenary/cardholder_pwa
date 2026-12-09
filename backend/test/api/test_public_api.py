import pytest

from backend.api.public_api import settings as public_settings
from backend.config import Config


@pytest.mark.asyncio
@pytest.mark.parametrize("url", ["https://api.iconify.design", ""])
async def test_public_settings_expose_icon_search_api_url(
    db, monkeypatch: pytest.MonkeyPatch, url: str
) -> None:
    monkeypatch.setattr(Config, "ICON_SEARCH_API_URL", url, raising=False)
    rows = await public_settings(db)
    found = {row["key"]: row["value"] for row in rows}
    assert found["ICON_SEARCH_API_URL"] == url
