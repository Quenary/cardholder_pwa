import asyncio
import logging

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from backend.core import brands
from backend.core.auth_core import is_user
from backend.db.models.card_model import CardModel
from backend.db.models.saved_logo_model import SavedLogoModel
from backend.db.models.user_model import UserModel
from backend.db.session import _async_session_maker, get_async_session
from backend.helpers.logo_storage import (
    LogoError,
    copy_logo,
    delete_logo,
    logo_path,
    save_logo,
)
from backend.schemas.card_schema import CardSchema

router = APIRouter(tags=["brand"])
logger = logging.getLogger(__name__)

RETRY_SECONDS = 6 * 3600
_queue_lock = asyncio.Lock()


class BrandBody(BaseModel):
    domain: str = Field(max_length=200, pattern=r"^[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)+$")


@router.get("/brands")
async def search_brands(
    q: str = Query(min_length=2, max_length=80),
    _: UserModel = Depends(is_user),
):
    if not brands.is_enabled():
        return []
    try:
        return await run_in_threadpool(brands.search, q)
    except (OSError, ValueError, KeyError):
        raise HTTPException(503, "Brand service unavailable") from None


async def apply_brand(card: CardModel, domain: str, session: AsyncSession) -> None:
    """Store the brand logo and color on a card. Raises on any failure."""
    raw, color = await run_in_threadpool(brands.fetch, domain)
    color = next((c for d, c in brands.KNOWN.values() if d == domain), color)
    previous = None
    if raw:
        previous, card.logo_file = (
            card.logo_file,
            await run_in_threadpool(save_logo, raw),
        )
        color = color or brands.dominant_color(raw)
    if color:
        card.color = color
    card.brand_domain = domain
    card.logo_pending = False
    await session.commit()
    await session.refresh(card)
    delete_logo(previous)


async def saved_logo(card: CardModel, session: AsyncSession) -> SavedLogoModel | None:
    """The family's own choice for the shop of a card."""
    return await session.scalar(
        select(SavedLogoModel).where(
            SavedLogoModel.user_id == card.user_id,
            SavedLogoModel.shop == brands.shop_key(card.name),
        )
    )


async def forget(card: CardModel, session: AsyncSession) -> None:
    saved = await saved_logo(card, session)
    if saved:
        file_name = saved.logo_file
        await session.delete(saved)
        await session.commit()
        delete_logo(file_name)


async def spread(card: CardModel, session: AsyncSession) -> None:
    """Give the logo of a card to every other card of the same shop."""
    key = brands.shop_key(card.name)
    others = (
        await session.execute(
            select(CardModel).where(
                CardModel.user_id == card.user_id, CardModel.id != card.id
            )
        )
    ).scalars()
    old = []
    for other in others:
        if brands.shop_key(other.name) != key:
            continue
        old.append(other.logo_file)
        other.logo_file = copy_logo(card.logo_file)
        other.brand_domain = card.brand_domain
        other.color = card.color
        other.logo_pending = card.logo_pending
    await session.commit()
    for file_name in old:
        delete_logo(file_name)
    await session.refresh(card)


async def remember(card: CardModel, session: AsyncSession) -> None:
    """A logo chosen by hand: keep it for the shop and apply it everywhere."""
    saved = await saved_logo(card, session)
    if not saved:
        saved = SavedLogoModel(user_id=card.user_id, shop=brands.shop_key(card.name))
        session.add(saved)
    previous = saved.logo_file
    saved.logo_file = copy_logo(card.logo_file)
    saved.brand_domain = card.brand_domain
    saved.color = card.color
    await session.commit()
    delete_logo(previous)
    await spread(card, session)


async def use_saved(card: CardModel, session: AsyncSession) -> bool:
    saved = await saved_logo(card, session)
    if not saved or not saved.logo_file or not logo_path(saved.logo_file):
        if saved and saved.brand_domain and not card.brand_domain:
            card.brand_domain = saved.brand_domain
        return False
    previous, card.logo_file = card.logo_file, copy_logo(saved.logo_file)
    card.brand_domain = saved.brand_domain
    card.color = card.color or saved.color
    card.logo_pending = False
    await session.commit()
    await session.refresh(card)
    delete_logo(previous)
    return True


async def auto_brand(card: CardModel, session: AsyncSession) -> bool:
    """Best effort: a card is saved with or without a logo.

    Returns False when the service is unavailable, so the card stays queued.
    """
    if await use_saved(card, session):
        return True
    # Listed chains have their logo in the app: no key needed for them.
    if not brands.is_enabled() and not brands.known(card.name):
        return True
    try:
        domain = card.brand_domain or (brands.known(card.name) or (None,))[0]
        if not domain:
            # The name the user gave the card is all there is to go on.
            shop = brands.shop_name(card.name)
            results = await run_in_threadpool(brands.search, shop)
            domain = brands.best_domain(shop, results)
        if domain:
            chosen = card.color
            await apply_brand(card, domain, session)
            if chosen:
                card.color = chosen
        card.logo_pending = False
    except brands.Unavailable as exc:
        logger.warning("Logo queued, brand service unavailable: %s", exc)
        card.logo_pending = True
    except (OSError, ValueError, KeyError, LogoError) as exc:
        logger.warning("No automatic brand: %s", type(exc).__name__)
        card.logo_pending = False
    queued = card.logo_pending
    await session.commit()
    await session.refresh(card)
    return not queued


async def rebrand(card: CardModel, session: AsyncSession) -> None:
    """After a rename: drop the automatic logo and look for the new shop's one."""
    if not brands.is_enabled() or (card.logo_file and not card.brand_domain):
        return  # nothing to look up, or a logo uploaded by hand
    previous, card.logo_file = card.logo_file, None
    card.brand_domain = card.color = None
    await session.commit()
    delete_logo(previous)
    await auto_brand(card, session)


async def retry_pending() -> None:
    """Work through the queue, stopping as soon as the quota is out again."""
    async with _queue_lock, _async_session_maker() as session:
        ids = (
            (
                await session.execute(
                    select(CardModel.id).where(CardModel.logo_pending.is_(True))
                )
            )
            .scalars()
            .all()
        )
        for card_id in ids:
            card = await session.get(CardModel, card_id)
            if card and not await auto_brand(card, session):
                break


async def brand_queue() -> None:
    """Background task: retry the queued logos now and then."""
    while True:
        try:
            await retry_pending()
        except Exception:
            logger.exception("Logo queue failed")
        await asyncio.sleep(RETRY_SECONDS)


async def _pending(session: AsyncSession, user_id: int) -> int:
    return await session.scalar(
        select(func.count())
        .select_from(CardModel)
        .where(CardModel.user_id == user_id, CardModel.logo_pending.is_(True))
    )


@router.get("/brands/status")
async def queue_status(
    session: AsyncSession = Depends(get_async_session),
    user: UserModel = Depends(is_user),
):
    return {"pending": await _pending(session, user.id)}


@router.post("/brands/reload")
async def reload_logos(
    tasks: BackgroundTasks,
    session: AsyncSession = Depends(get_async_session),
    user: UserModel = Depends(is_user),
):
    """Fetch brand logos again. Logos uploaded by hand are left alone."""
    if not brands.is_enabled():
        raise HTTPException(404, "Not enabled")
    cards = (
        await session.execute(select(CardModel).where(CardModel.user_id == user.id))
    ).scalars()
    for card in cards:
        if card.brand_domain:
            card.color = None
            card.logo_pending = True
        elif not card.logo_file:
            card.logo_pending = True
    await session.commit()
    queued = await _pending(session, user.id)
    tasks.add_task(retry_pending)
    return {"pending": queued}


@router.post("/cards/{card_id}/brand", response_model=CardSchema)
async def set_card_brand(
    card_id: int,
    body: BrandBody,
    session: AsyncSession = Depends(get_async_session),
    user: UserModel = Depends(is_user),
):
    card = await session.get(CardModel, card_id)
    if not card or card.user_id != user.id:
        raise HTTPException(404, "Card not found")
    if not brands.is_enabled():
        raise HTTPException(404, "Not enabled")
    try:
        await apply_brand(card, body.domain, session)
    except brands.Unavailable as exc:
        # Remember the choice: the queue applies it when the quota is back.
        logger.warning("Logo queued, brand service unavailable: %s", exc)
        card.brand_domain = body.domain
        card.logo_pending = True
        await session.commit()
        await session.refresh(card)
    except (OSError, ValueError, KeyError) as exc:
        logger.warning("Brand lookup failed: %s", type(exc).__name__)
        raise HTTPException(503, "Brand service unavailable") from None
    await remember(card, session)
    return card


@router.post("/cards/{card_id}/brand/reload", response_model=CardSchema)
async def reload_card_logo(
    card_id: int,
    session: AsyncSession = Depends(get_async_session),
    user: UserModel = Depends(is_user),
):
    """Forget the choice made by hand and look the logo up again."""
    card = await session.get(CardModel, card_id)
    if not card or card.user_id != user.id:
        raise HTTPException(404, "Card not found")
    await forget(card, session)
    card.brand_domain = card.color = None
    await session.commit()
    await session.refresh(card)
    await auto_brand(card, session)
    if card.brand_domain:
        await spread(card, session)
    return card
