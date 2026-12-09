import pytest

from backend.config import Config


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        (None, "https://api.iconify.design"),
        ("", ""),
        ("   ", ""),
        ("https://icons.example/api/", "https://icons.example/api"),
        ("  https://icons.example/api/  ", "https://icons.example/api"),
    ],
)
def test_icon_search_api_url(
    monkeypatch: pytest.MonkeyPatch, raw: str | None, expected: str
) -> None:
    if raw is None:
        monkeypatch.delenv("ICON_SEARCH_API_URL", raising=False)
    else:
        monkeypatch.setenv("ICON_SEARCH_API_URL", raw)
    Config._loaded = False
    try:
        Config.load()
        assert Config.ICON_SEARCH_API_URL == expected
    finally:
        monkeypatch.delenv("ICON_SEARCH_API_URL", raising=False)
        Config._loaded = False
        Config.load()
