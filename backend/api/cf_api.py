"""Password-less sign in for a household sitting behind Cloudflare Access.

Every person allowed by Access gets a session on the same shared account, so
the cards are common to the whole family.
"""

import logging
import os
import secrets

import jwt
from fastapi import APIRouter, Depends, Header, HTTPException, Request
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from backend.api.auth_api import issue_token_pair
from backend.core import cf_access
from backend.core.auth_core import get_password_hash, lock_registration
from backend.db.models.settings_model import SettingModel
from backend.db.models.user_model import UserModel
from backend.db.session import get_async_session
from backend.enums.settings_enum import ESettingKey
from backend.enums.user_role_enum import EUserRole
from backend.schemas.auth_schema import TokenResponseSchema

router = APIRouter(tags=["auth"])
logger = logging.getLogger(__name__)


async def get_household_user(session: AsyncSession) -> UserModel:
    name = os.getenv("CF_ACCESS_USERNAME", "famiglia")
    stmt = select(UserModel).where(UserModel.username == name)
    user = (await session.execute(stmt)).scalar_one_or_none()
    if user:
        return user
    await lock_registration(session)
    user = (await session.execute(stmt)).scalar_one_or_none()
    if user:
        return user
    user = UserModel(
        username=name,
        email=f"{name}@household.example.com",
        # Nobody knows it: this account is only reachable through Access.
        hashed_password=get_password_hash(secrets.token_urlsafe(32)),
        role_code=EUserRole.OWNER,
    )
    session.add(user)
    # Nobody else needs an account: close the public sign up form.
    await session.execute(
        update(SettingModel)
        .where(SettingModel.key == ESettingKey.ALLOW_REGISTRATION)
        .values(value="false")
    )
    await session.commit()
    return user


@router.post("/token/cf", response_model=TokenResponseSchema)
async def login_cloudflare_access(
    request: Request,
    cf_access_jwt_assertion: str | None = Header(default=None),
    session: AsyncSession = Depends(get_async_session),
):
    if not cf_access.is_enabled():
        raise HTTPException(404, "Not enabled")
    if not cf_access_jwt_assertion:
        raise HTTPException(401, "Missing Access token")
    try:
        email = await run_in_threadpool(cf_access.verify, cf_access_jwt_assertion)
    except jwt.PyJWTError as exc:
        logger.warning("Rejected Access token: %s", type(exc).__name__)
        raise HTTPException(401, "Invalid Access token") from None
    logger.info("Access sign in: %s", email)
    user = await get_household_user(session)
    return await issue_token_pair(request, session, user)
