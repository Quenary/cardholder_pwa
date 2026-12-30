"""Shop logos, editable from the settings.

The listed Italian chains are preloaded exactly as if their logo had been
uploaded by hand, so they can be replaced the same way.
"""

import urllib.parse

from fastapi import APIRouter, Depends, File, HTTPException, Response, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from backend.api.brand_api import BrandBody
from backend.config import Config
from backend.core import brands, remote_image
from backend.core.auth_core import is_user
from backend.db.models.card_model import CardModel
from backend.db.models.saved_logo_model import SavedLogoModel
from backend.db.models.user_model import UserModel
from backend.db.session import get_async_session
from backend.helpers.logo_storage import (
    LogoError,
    copy_logo,
    delete_logo,
    logo_path,
    save_logo,
)

router = APIRouter(tags=["shop"], prefix="/shops")
links = APIRouter(tags=["shop"], prefix="/logos")


def _public(row: SavedLogoModel) -> dict:
    return {
        "id": row.id,
        "name": brands.display_name(row.shop),
        "color": row.color,
        "version": row.logo_file,
    }


async def _rows(session: AsyncSession, user_id: int) -> list[SavedLogoModel]:
    result = await session.execute(
        select(SavedLogoModel).where(SavedLogoModel.user_id == user_id)
    )
    return list(result.scalars())


async def _preload(session: AsyncSession, user_id: int) -> None:
    """Add the listed chains that have no saved logo yet."""
    have = {row.shop for row in await _rows(session, user_id)}
    for domain, color in sorted(set(brands.KNOWN.values())):
        raw = brands.bundled(domain)
        if domain in have or not raw:
            continue
        session.add(
            SavedLogoModel(
                user_id=user_id,
                shop=domain,
                brand_domain=domain,
                color=color,
                logo_file=await run_in_threadpool(save_logo, raw),
            )
        )
    await session.commit()


async def _own(shop_id: int, session: AsyncSession, user: UserModel):
    row = await session.get(SavedLogoModel, shop_id)
    if not row or row.user_id != user.id:
        raise HTTPException(404, "Shop not found")
    return row


async def _replace(
    row: SavedLogoModel,
    file_name: str,
    domain: str | None,
    color: str | None,
    session: AsyncSession,
) -> dict:
    """New logo for a shop: saved, and copied on every card of that shop."""
    old = [row.logo_file]
    row.logo_file, row.brand_domain, row.color = file_name, domain, color
    cards = (
        await session.execute(select(CardModel).where(CardModel.user_id == row.user_id))
    ).scalars()
    for card in cards:
        if brands.shop_key(card.name) != row.shop:
            continue
        old.append(card.logo_file)
        card.logo_file = copy_logo(file_name)
        card.brand_domain, card.color = domain, color
        card.logo_pending = False
    await session.commit()
    await session.refresh(row)
    for name in old:
        delete_logo(name)
    return _public(row)


async def _fetch(domain: str) -> tuple[str, str | None]:
    try:
        raw, color = await run_in_threadpool(brands.fetch, domain)
        if not raw:
            raise HTTPException(404, "This brand has no logo")
        file_name = await run_in_threadpool(save_logo, raw)
    except (OSError, ValueError, KeyError) as exc:
        raise HTTPException(503, "Brand service unavailable") from exc
    return file_name, color or brands.dominant_color(raw)


@router.get("")
async def get_shops(
    session: AsyncSession = Depends(get_async_session),
    user: UserModel = Depends(is_user),
):
    await _preload(session, user.id)
    shops = [_public(r) for r in await _rows(session, user.id) if r.logo_file]
    return sorted(shops, key=lambda s: s["name"].lower())


@router.get("/{shop_id}/logo")
async def get_shop_logo(
    shop_id: int,
    session: AsyncSession = Depends(get_async_session),
    user: UserModel = Depends(is_user),
):
    row = await _own(shop_id, session, user)
    path = logo_path(row.logo_file) if row.logo_file else None
    if not path:
        raise HTTPException(404, "No logo")
    return FileResponse(path, media_type="image/webp")


@router.post("/{shop_id}/logo")
async def upload_shop_logo(
    shop_id: int,
    file: UploadFile = File(...),
    session: AsyncSession = Depends(get_async_session),
    user: UserModel = Depends(is_user),
):
    row = await _own(shop_id, session, user)
    raw = await file.read(Config.LOGO_MAX_UPLOAD_BYTES + 1)
    try:
        file_name = await run_in_threadpool(save_logo, raw)
    except LogoError as exc:
        raise HTTPException(422, str(exc)) from exc
    color = row.color or brands.dominant_color(raw)
    return await _replace(row, file_name, None, color, session)


@router.post("/{shop_id}/brand")
async def set_shop_brand(
    shop_id: int,
    body: BrandBody,
    session: AsyncSession = Depends(get_async_session),
    user: UserModel = Depends(is_user),
):
    row = await _own(shop_id, session, user)
    file_name, color = await _fetch(body.domain)
    return await _replace(row, file_name, body.domain, color, session)


@router.post("/{shop_id}/reset")
async def reset_shop_logo(
    shop_id: int,
    session: AsyncSession = Depends(get_async_session),
    user: UserModel = Depends(is_user),
):
    """Back to the preloaded logo (or look the shop up again)."""
    row = await _own(shop_id, session, user)
    domain = row.shop if "." in row.shop else row.brand_domain
    if not domain:
        raise HTTPException(404, "No default logo for this shop")
    file_name, color = await _fetch(domain)
    return await _replace(row, file_name, domain, color, session)


class LinkBody(BaseModel):
    url: str = Field(max_length=2000)


def _logo_from_link(url: str) -> bytes:
    """The image at a link; for a web page, the logo of that site's brand."""
    url = url.strip()
    if "://" not in url:
        url = "https://" + url
    host = (urllib.parse.urlsplit(url).hostname or "").removeprefix("www.")
    try:
        body, kind = remote_image.fetch(url, Config.LOGO_MAX_UPLOAD_BYTES)
    except (OSError, ValueError):
        body, kind = b"", "text/html"
    if kind == "text/html":
        if not brands.is_enabled() or "." not in host:
            raise LogoError("No image at this link")
        body = brands.fetch(host)[0] or b""
    return body


@links.post("/from-url")
async def get_logo_from_link(body: LinkBody, user: UserModel = Depends(is_user)):
    """A clean copy of the image, for the app to upload like any other file."""
    try:
        raw = await run_in_threadpool(_logo_from_link, body.url)
        file_name = await run_in_threadpool(save_logo, raw)
    except (LogoError, OSError, ValueError, KeyError) as exc:
        raise HTTPException(422, "No usable image at this link") from exc
    path = logo_path(file_name)
    try:
        with open(path or "", "rb") as image:
            return Response(image.read(), media_type="image/webp")
    finally:
        delete_logo(file_name)
