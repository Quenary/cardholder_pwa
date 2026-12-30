from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from backend.core import nearby
from backend.core.auth_core import is_user
from backend.db.models.card_model import CardModel
from backend.db.models.user_model import UserModel
from backend.db.session import get_async_session

router = APIRouter(tags=["nearby"])


@router.get("/nearby")
async def get_nearby_cards(
    lat: float = Query(ge=-90, le=90),
    lon: float = Query(ge=-180, le=180),
    radius: int = Query(nearby.RADIUS_M, ge=50, le=3000),
    session: AsyncSession = Depends(get_async_session),
    user: UserModel = Depends(is_user),
):
    """Cards usable in a shop within ``radius``. The position is not stored."""
    result = await session.execute(
        select(CardModel).where(CardModel.user_id == user.id)
    )
    cards = [
        (c.id, f"{c.name} . {c.description or ''} . {c.notes or ''}")
        for c in result.scalars().all()
    ]
    if not cards:
        return []
    try:
        shops = await run_in_threadpool(nearby.fetch_shops, lat, lon, radius)
    except OSError:
        raise HTTPException(503, "Map service unavailable") from None
    return nearby.nearby_cards(cards, shops, lat, lon, radius)
