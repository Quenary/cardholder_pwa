import os

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from PIL import Image, UnidentifiedImageError
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from backend.core import photo_store
from backend.core.auth_core import is_user
from backend.db.models.card_model import CardModel
from backend.db.models.card_photo_model import CardPhotoModel, PhotoKeepModel
from backend.db.models.user_model import UserModel
from backend.db.session import get_async_session

router = APIRouter(tags=["card photos"], prefix="/card-photos")

MAX_UPLOAD = 4
MAX_PER_CARD = 8
MAX_PHOTO_BYTES = 15 * 1024 * 1024


class KeepBody(BaseModel):
    days: int = Field(ge=photo_store.FOREVER, le=36500)


async def _summary(session: AsyncSession, user_id: int) -> dict:
    count = await session.scalar(
        select(func.count(CardPhotoModel.id)).where(CardPhotoModel.user_id == user_id)
    )
    return {"days": await photo_store.keep_days(session, user_id), "count": count}


async def _own_card(card_id: int, session: AsyncSession, user_id: int) -> None:
    card = await session.get(CardModel, card_id)
    if card is None or card.user_id != user_id:
        raise HTTPException(404, "Card not found")


async def _own_photo(
    photo_id: int, session: AsyncSession, user_id: int
) -> CardPhotoModel:
    photo = await session.get(CardPhotoModel, photo_id)
    if photo is None or photo.user_id != user_id:
        raise HTTPException(404, "Photo not found")
    return photo


@router.get("/settings")
async def get_settings(
    session: AsyncSession = Depends(get_async_session),
    user: UserModel = Depends(is_user),
):
    await photo_store.purge(session)
    return await _summary(session, user.id)


@router.put("/settings")
async def put_settings(
    body: KeepBody,
    session: AsyncSession = Depends(get_async_session),
    user: UserModel = Depends(is_user),
):
    row = await session.get(PhotoKeepModel, user.id)
    if row is None:
        session.add(PhotoKeepModel(user_id=user.id, days=body.days))
    else:
        row.days = body.days
    await session.commit()
    await photo_store.purge(session)
    return await _summary(session, user.id)


@router.delete("")
async def delete_all(
    session: AsyncSession = Depends(get_async_session),
    user: UserModel = Depends(is_user),
):
    await photo_store.delete_where(session, CardPhotoModel.user_id == user.id)
    return await _summary(session, user.id)


@router.get("/card/{card_id}")
async def list_photos(
    card_id: int,
    session: AsyncSession = Depends(get_async_session),
    user: UserModel = Depends(is_user),
):
    await _own_card(card_id, session, user.id)
    await photo_store.purge(session)
    days = await photo_store.keep_days(session, user.id)
    rows = await session.execute(
        select(CardPhotoModel)
        # Ids of deleted rows are reused: never show another person's photo.
        .where(CardPhotoModel.card_id == card_id, CardPhotoModel.user_id == user.id)
        .order_by(CardPhotoModel.id)
    )
    return [
        {
            "id": p.id,
            "created_at": p.created_at,
            "expires_at": photo_store.expires_at(p.created_at, days),
        }
        for p in rows.scalars()
    ]


@router.post("/card/{card_id}")
async def add_photos(
    card_id: int,
    files: list[UploadFile] = File(...),
    session: AsyncSession = Depends(get_async_session),
    user: UserModel = Depends(is_user),
):
    await _own_card(card_id, session, user.id)
    if len(files) > MAX_UPLOAD:
        raise HTTPException(422, f"At most {MAX_UPLOAD} photos")
    if await photo_store.keep_days(session, user.id) == 0:
        return {"stored": 0}
    raws = [await f.read(MAX_PHOTO_BYTES + 1) for f in files]
    if any(len(raw) > MAX_PHOTO_BYTES for raw in raws):
        raise HTTPException(413, "Photo too large")
    try:
        names = [await run_in_threadpool(photo_store.save, raw) for raw in raws]
    except (UnidentifiedImageError, Image.DecompressionBombError, OSError) as exc:
        raise HTTPException(422, "These files are not photos") from exc
    for name in names:
        session.add(
            CardPhotoModel(
                card_id=card_id,
                user_id=user.id,
                file_name=name,
                created_at=photo_store.now(),
            )
        )
    await session.commit()
    # Only the latest few are worth keeping for one card.
    older = await session.execute(
        select(CardPhotoModel.id)
        .where(CardPhotoModel.card_id == card_id)
        .order_by(CardPhotoModel.id.desc())
        .offset(MAX_PER_CARD)
    )
    extra = list(older.scalars())
    if extra:
        await photo_store.delete_where(session, CardPhotoModel.id.in_(extra))
    return {"stored": len(names)}


@router.get("/{photo_id}")
async def get_photo(
    photo_id: int,
    session: AsyncSession = Depends(get_async_session),
    user: UserModel = Depends(is_user),
):
    photo = await _own_photo(photo_id, session, user.id)
    path = photo_store.path(photo.file_name)
    # A restored database can name files that were not in the backup.
    if not os.path.isfile(path):
        raise HTTPException(404, "Photo not found")
    return FileResponse(
        path,
        media_type="image/jpeg",
        headers={"Cache-Control": "private, no-store"},
    )


@router.delete("/{photo_id}")
async def delete_photo(
    photo_id: int,
    session: AsyncSession = Depends(get_async_session),
    user: UserModel = Depends(is_user),
):
    await _own_photo(photo_id, session, user.id)
    await photo_store.delete_where(session, CardPhotoModel.id == photo_id)
    return {"detail": "Photo deleted"}
