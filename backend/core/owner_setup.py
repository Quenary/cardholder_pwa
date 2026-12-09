import hmac
import logging
import secrets
import threading
from datetime import UTC, datetime, timedelta

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.db.models.user_model import UserModel

logger = logging.getLogger(__name__)

_TTL = timedelta(minutes=5)
_lock = threading.Lock()
_token: str | None = None
_expires_at: datetime | None = None
_issued = False


async def issue_owner_setup_token(session: AsyncSession) -> None:
    """Log a one-time owner token when the database has no users.

    A token is issued at most once per process. An expired token is not
    replaced until the process starts again.
    """
    global _token, _expires_at, _issued
    count = await session.scalar(select(func.count()).select_from(UserModel))
    if count:
        return

    with _lock:
        if _issued:
            return
        token = secrets.token_hex(16)
        _token = token
        _expires_at = datetime.now(UTC) + _TTL
        _issued = True

    # critical, not warning: LOG_LEVEL=error would otherwise hide the only copy.
    logger.critical(
        "\n========================================================"
        "\nOwner setup token: %s"
        "\nValid for: 5 minutes"
        "\nRestart the container to generate a new token"
        "\n========================================================",
        token,
    )


def assert_owner_setup_token(provided: str | None) -> None:
    """Raise 403 when the token is missing, wrong, or expired.

    Does not consume the token. The caller drops it after the owner row commits.
    """
    with _lock:
        expected = _token
        expires_at = _expires_at
        if expected is None or expires_at is None or datetime.now(UTC) >= expires_at:
            raise HTTPException(
                403,
                "Owner setup token has expired. Please restart the instance.",
            )
        if not _token_matches(expected, provided):
            raise HTTPException(403, "Invalid or missing owner setup token")


def consume_owner_setup_token() -> None:
    """Drop the token after the owner account is stored."""
    global _token, _expires_at
    with _lock:
        _token = None
        _expires_at = None


def _token_matches(expected: str, provided: str | None) -> bool:
    if not provided:
        return False
    try:
        return hmac.compare_digest(expected, provided)
    except TypeError:
        # compare_digest rejects a non-ASCII str. That is a wrong token.
        return False
