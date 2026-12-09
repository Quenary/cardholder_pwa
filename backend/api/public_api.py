from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from backend.config import Config
from backend.core.secret_box import is_master_key_configured
from backend.db.models.settings_model import SettingModel
from backend.db.models.user_model import UserModel
from backend.db.session import get_async_session
from backend.enums.settings_enum import ESettingKey
from backend.helpers.get_setting_typed_value import get_setting_typed_value
from backend.schemas.public_settings_schema import (
    PublicSettingsItemSchema,
)
from backend.schemas.version_schema import VersionSchema

router = APIRouter(tags=["public"], prefix="/public")


@router.get("/version", response_model=VersionSchema)
def get_version():
    try:
        with open(
            "/app/version",
        ) as file:
            return {"image_version": file.readline()}
    except FileNotFoundError as e:
        raise HTTPException(404, "Version file not found") from e


@router.get("/health")
async def health(session: AsyncSession = Depends(get_async_session)):
    try:
        await session.execute(text("SELECT 1"))
        return "OK"
    except Exception as e:
        raise HTTPException(503, "db_error") from e


@router.get(
    "/settings",
    response_model=list[PublicSettingsItemSchema],
    description="Get list of several app settings and environment variables",
)
async def settings(
    session: AsyncSession = Depends(get_async_session),
):
    result_list: list[dict[str, Any]] = []

    public_keys: list[str] = [ESettingKey.ALLOW_REGISTRATION]
    stmt = select(SettingModel).where(SettingModel.key.in_(public_keys))
    result = await session.execute(stmt)
    settings = result.scalars()
    for s in settings:
        result_list.append(
            {
                "key": s.key,
                "value": get_setting_typed_value(s.value, s.value_type),
            }
        )

    public_keys = ["SMTP_DISABLED", "ICON_SEARCH_API_URL"]
    for pk in public_keys:
        value = getattr(Config, pk) if hasattr(Config, pk) else None
        result_list.append({"key": pk, "value": value})
    result_list.append(
        {"key": "TWO_FACTOR_AVAILABLE", "value": is_master_key_configured()}
    )
    user_count = await session.scalar(select(func.count()).select_from(UserModel))
    result_list.append({"key": "OWNER_SETUP_REQUIRED", "value": user_count == 0})
    return result_list
