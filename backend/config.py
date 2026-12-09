import base64
import binascii
import logging
import os
import secrets
from typing import ClassVar, Final, Literal

from dotenv import load_dotenv

SMTP_ENCRYPTION_TYPE = Literal["TLS", "STARTTLS", None]

_MASTER_KEY_ERROR = (
    "MASTER_KEY must be a base64 string (standard or URL-safe, padding "
    "optional) that decodes to at least 32 bytes, for example the output "
    "of `openssl rand -base64 32`"
)


def decode_master_key(raw: str) -> bytes:
    """Decode MASTER_KEY. Raises ValueError when it is not usable.

    Empty input is not handled here: the caller treats that as "not
    configured" and never logs the value.
    """
    text = raw.strip()
    padded = text + ("=" * ((-len(text)) % 4))
    try:
        try:
            decoded = base64.b64decode(padded, validate=True)
        except (binascii.Error, ValueError):
            decoded = base64.urlsafe_b64decode(padded)
    except (binascii.Error, ValueError) as exc:
        raise ValueError(_MASTER_KEY_ERROR) from exc
    if len(decoded) < 32:
        raise ValueError(_MASTER_KEY_ERROR)
    return decoded


class Config:
    _loaded: ClassVar[bool] = False

    API_PATH: ClassVar[str]
    LOG_LEVEL: ClassVar[str]
    JWT_SECRET_KEY: ClassVar[str | bytes]
    JWT_ALGORITHM: ClassVar[str]
    ACCESS_TOKEN_LIFETIME_MIN: ClassVar[float]
    REFRESH_TOKEN_LIFETIME_MIN: ClassVar[float]
    PASSWORD_RECOVERY_CODE_LIFETIME_MIN: ClassVar[float]
    # General key for secrets at rest. None means unset: 2FA is unavailable.
    # Never log this value.
    MASTER_KEY: ClassVar[bytes | None]
    TWO_FACTOR_CHALLENGE_LIFETIME_MIN: ClassVar[float]
    DB_URL: ClassVar[str]
    LOGO_DIR: ClassVar[str]
    LOGO_MAX_UPLOAD_BYTES: ClassVar[int]
    LOGO_MAX_DIMENSION: ClassVar[int]
    LOGO_SVG_TIMEOUT_SEC: ClassVar[float]
    # Browser calls this host to search brand icons. Empty disables the
    # search. Unset uses the public Iconify API.
    ICON_SEARCH_API_URL: ClassVar[str]
    DB_CLEANUP_INTERVAL_MIN: ClassVar[float]
    SMTP_DISABLED: ClassVar[bool]
    SMTP_ENCRYPTION: ClassVar[SMTP_ENCRYPTION_TYPE]
    SMTP_SERVER: ClassVar[str]
    SMTP_PORT: ClassVar[int]
    SMTP_FROM_EMAIL: ClassVar[str]
    # Display name shown next to the address in the recipient's inbox (e.g.
    # "Cardholder - Famille Bonnier"). Optional: falls back to the bare
    # address when unset, same as before this variable existed.
    SMTP_FROM_NAME: ClassVar[str]
    SMTP_USERNAME: ClassVar[str]
    SMTP_PASSWORD: ClassVar[str]
    SMTP_TIMEOUT: ClassVar[int]
    # Base URL used to build links sent by email (password reset). When set,
    # it is trusted instead of the incoming request's Host header, which an
    # attacker able to reach the app directly (bypassing the reverse proxy)
    # could otherwise spoof to point reset links at a domain they control.
    PUBLIC_URL: ClassVar[str]

    @classmethod
    def load(cls) -> None:
        if not cls._loaded:
            load_dotenv()
            cls.API_PATH = os.getenv("API_PATH", "/api")
            cls.LOG_LEVEL = (os.getenv("LOG_LEVEL") or "info").upper()
            cls.JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY") or secrets.token_urlsafe(
                32
            )
            cls.JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
            cls.ACCESS_TOKEN_LIFETIME_MIN = float(
                os.getenv("ACCESS_TOKEN_LIFETIME_MIN") or 5
            )
            cls.REFRESH_TOKEN_LIFETIME_MIN = float(
                os.getenv("REFRESH_TOKEN_LIFETIME_MIN") or 60 * 24 * 30
            )
            cls.PASSWORD_RECOVERY_CODE_LIFETIME_MIN = float(
                os.getenv("PASSWORD_RECOVERY_CODE_LIFETIME_MIN") or 15
            )
            cls.TWO_FACTOR_CHALLENGE_LIFETIME_MIN = float(
                os.getenv("TWO_FACTOR_CHALLENGE_LIFETIME_MIN") or 5
            )
            raw_master_key = (os.getenv("MASTER_KEY") or "").strip()
            # A malformed key must stop startup. Ignoring it would boot the
            # app with 2FA silently disabled, or worse, unable to read
            # secrets that are already stored.
            cls.MASTER_KEY = (
                decode_master_key(raw_master_key) if raw_master_key else None
            )
            cls.DB_URL = (
                os.getenv("DB_URL")
                or "sqlite+aiosqlite:////cardholder_pwa/cardholder_pwa.db"
            )
            cls.DB_CLEANUP_INTERVAL_MIN = float(
                os.getenv("DB_CLEANUP_INTERVAL_MIN") or 360
            )
            # Logos are stored next to the database so a single volume holds
            # all persistent state.
            cls.LOGO_DIR = os.getenv("LOGO_DIR") or "/cardholder_pwa/logos"
            # Upload cap applied before decoding, to avoid decompression bombs.
            cls.LOGO_MAX_UPLOAD_BYTES = int(
                os.getenv("LOGO_MAX_UPLOAD_BYTES") or 2 * 1024 * 1024
            )
            cls.LOGO_MAX_DIMENSION = int(os.getenv("LOGO_MAX_DIMENSION") or 1024)
            # Render time is unrelated to file size, so SVG rasterising runs in
            # a child process that is killed past this many seconds.
            cls.LOGO_SVG_TIMEOUT_SEC = float(os.getenv("LOGO_SVG_TIMEOUT_SEC") or 10)
            # None means the variable is unset. An empty string is a deliberate
            # disable and must not fall through to the public default.
            raw_icon_search_api_url = os.getenv("ICON_SEARCH_API_URL")
            if raw_icon_search_api_url is None:
                cls.ICON_SEARCH_API_URL = "https://api.iconify.design"
            else:
                cls.ICON_SEARCH_API_URL = raw_icon_search_api_url.strip().rstrip("/")

            cls.SMTP_DISABLED = os.getenv("SMTP_DISABLED", "false").lower() == "true"

            raw_smtp_encryption: Final[str] = os.getenv("SMTP_ENCRYPTION", "").upper()
            valid_smtp_encryptions: Final[set[SMTP_ENCRYPTION_TYPE]] = {
                "TLS",
                "STARTTLS",
                None,
            }

            if raw_smtp_encryption in valid_smtp_encryptions:
                cls.SMTP_ENCRYPTION = raw_smtp_encryption
            elif os.getenv("SMTP_USE_TLS", "false").lower() == "true":
                logging.warning(
                    "SMTP_USE_TLS is deprecated. "
                    "Use SMTP_ENCRYPTION instead. "
                    "STARTTLS is used as fallback."
                )
                cls.SMTP_ENCRYPTION = "STARTTLS"
            else:
                cls.SMTP_ENCRYPTION = None

            if cls.SMTP_ENCRYPTION == "TLS":
                defaultPort = 465
            elif cls.SMTP_ENCRYPTION == "STARTTLS":
                defaultPort = 587
            else:
                defaultPort = 25

            cls.SMTP_SERVER = os.getenv("SMTP_SERVER", "")
            cls.SMTP_PORT = int(os.getenv("SMTP_PORT", defaultPort))
            cls.SMTP_FROM_EMAIL = os.getenv("SMTP_FROM_EMAIL", "")
            cls.SMTP_FROM_NAME = os.getenv("SMTP_FROM_NAME", "")
            cls.SMTP_USERNAME = os.getenv("SMTP_USERNAME", "")
            cls.SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
            cls.SMTP_TIMEOUT = int(os.getenv("SMTP_TIMEOUT", 10))
            cls.PUBLIC_URL = os.getenv("PUBLIC_URL", "").rstrip("/")
            cls._loaded = True


Config.load()
