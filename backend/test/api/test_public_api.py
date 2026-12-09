import pytest

from backend.api.public_api import settings as public_settings
from backend.config import Config
from backend.db.models.user_model import UserModel


@pytest.mark.asyncio
@pytest.mark.parametrize("url", ["https://api.iconify.design", ""])
async def test_public_settings_expose_icon_search_api_url(
    db, monkeypatch: pytest.MonkeyPatch, url: str
) -> None:
    monkeypatch.setattr(Config, "ICON_SEARCH_API_URL", url, raising=False)
    rows = await public_settings(db)
    found = {row["key"]: row["value"] for row in rows}
    assert found["ICON_SEARCH_API_URL"] == url


@pytest.mark.asyncio
async def test_owner_setup_required_follows_the_user_table(db) -> None:
    rows = await public_settings(db)
    found = {row["key"]: row["value"] for row in rows}
    assert found["OWNER_SETUP_REQUIRED"] is True

    db.add(
        UserModel(
            username="owner",
            email="owner@example.com",
            hashed_password="hash",
        )
    )
    await db.commit()
    rows = await public_settings(db)
    found = {row["key"]: row["value"] for row in rows}
    assert found["OWNER_SETUP_REQUIRED"] is False
