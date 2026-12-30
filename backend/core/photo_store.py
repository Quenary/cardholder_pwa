"""Photos kept for a while, so that a card can be checked against them.

Files live next to the logos; how long they stay is each user's choice.
"""

import io
import os
import time
import uuid
from datetime import datetime, timedelta

from PIL import Image, ImageOps
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.config import Config
from backend.db.models.card_model import CardModel
from backend.db.models.card_photo_model import CardPhotoModel, PhotoKeepModel

DEFAULT_DAYS = 30
FOREVER = -1
MAX_SIDE = 2200
# A file with no row is only removed once it is surely not being written.
ORPHAN_AGE_S = 600


def folder() -> str:
    return os.getenv("PHOTO_DIR") or os.path.join(
        os.path.dirname(Config.LOGO_DIR), "photos"
    )


def path(file_name: str) -> str:
    return os.path.join(folder(), os.path.basename(file_name))


def now() -> datetime:
    return datetime.now()


def save(raw: bytes) -> str:
    """Store a clean copy (no EXIF, so no position) and return its name."""
    with Image.open(io.BytesIO(raw)) as source:
        image = ImageOps.exif_transpose(source).convert("RGB")
    image.thumbnail((MAX_SIDE, MAX_SIDE))
    os.makedirs(folder(), mode=0o700, exist_ok=True)
    name = f"{uuid.uuid4().hex}.jpg"
    image.info.clear()
    image.save(path(name), "JPEG", quality=85)
    return name


def remove(file_name: str) -> None:
    try:
        os.remove(path(file_name))
    except OSError:
        pass


def expires_at(created: datetime, days: int) -> datetime | None:
    return None if days == FOREVER else created + timedelta(days=days)


async def keep_days(session: AsyncSession, user_id: int) -> int:
    row = await session.get(PhotoKeepModel, user_id)
    return DEFAULT_DAYS if row is None else row.days


async def delete_where(session: AsyncSession, *conditions) -> None:
    """Delete rows, then their files."""
    found = await session.execute(select(CardPhotoModel.file_name).where(*conditions))
    names = list(found.scalars())
    await session.execute(delete(CardPhotoModel).where(*conditions))
    await session.commit()
    for name in names:
        remove(name)


async def purge(session: AsyncSession) -> None:
    """Drop expired photos, photos of deleted cards and stray files."""
    rows = (
        await session.execute(
            select(CardPhotoModel, PhotoKeepModel.days, CardModel.id)
            .outerjoin(PhotoKeepModel, PhotoKeepModel.user_id == CardPhotoModel.user_id)
            .outerjoin(CardModel, CardModel.id == CardPhotoModel.card_id)
        )
    ).all()
    gone = []
    for photo, days, card in rows:
        limit = expires_at(photo.created_at, DEFAULT_DAYS if days is None else days)
        if card is None or (limit is not None and limit <= now()):
            gone.append(photo.id)
    if gone:
        await delete_where(session, CardPhotoModel.id.in_(gone))
    if not os.path.isdir(folder()):
        return
    used = set((await session.execute(select(CardPhotoModel.file_name))).scalars())
    for name in os.listdir(folder()):
        if name not in used and time.time() - os.path.getmtime(path(name)) > (
            ORPHAN_AGE_S
        ):
            remove(name)
