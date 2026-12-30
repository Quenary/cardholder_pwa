"""Verification of the identity token added by Cloudflare Access.

Enabled only when both CF_ACCESS_TEAM_DOMAIN (e.g. myteam.cloudflareaccess.com)
and CF_ACCESS_AUD (the application audience tag) are set.
"""

import os
from functools import lru_cache

import jwt


def is_enabled() -> bool:
    return bool(os.getenv("CF_ACCESS_TEAM_DOMAIN") and os.getenv("CF_ACCESS_AUD"))


@lru_cache(maxsize=1)
def _jwk_client(team_domain: str) -> jwt.PyJWKClient:
    return jwt.PyJWKClient(f"https://{team_domain}/cdn-cgi/access/certs")


def verify(token: str) -> str:
    """Return the email inside a valid Access token, or raise jwt.PyJWTError."""
    team = os.environ["CF_ACCESS_TEAM_DOMAIN"]
    key = _jwk_client(team).get_signing_key_from_jwt(token)
    claims = jwt.decode(
        token,
        key.key,
        algorithms=["RS256"],
        audience=os.environ["CF_ACCESS_AUD"],
        issuer=f"https://{team}",
        options={"require": ["exp", "aud", "iss"]},
    )
    email = claims.get("email")
    if not email:
        raise jwt.InvalidTokenError("No email in token")
    return email
