from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from PIL import Image, UnidentifiedImageError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from backend.core import brands, photos
from backend.core.auth_core import is_user
from backend.db.models.saved_logo_model import SavedLogoModel
from backend.db.models.user_model import UserModel
from backend.db.session import get_async_session

router = APIRouter(tags=["photo"])

MAX_PHOTOS = 4
MAX_PHOTO_BYTES = 15 * 1024 * 1024


@router.post("/photos")
async def read_photos(
    files: list[UploadFile] = File(...),
    session: AsyncSession = Depends(get_async_session),
    user: UserModel = Depends(is_user),
):
    """Barcode and shop name from the photos of one card. Nothing is stored."""
    if len(files) > MAX_PHOTOS:
        raise HTTPException(422, f"At most {MAX_PHOTOS} photos")
    raws = [await f.read(MAX_PHOTO_BYTES + 1) for f in files]
    if any(len(raw) > MAX_PHOTO_BYTES for raw in raws):
        raise HTTPException(413, "Photo too large")
    saved = (
        await session.execute(
            select(SavedLogoModel.shop).where(SavedLogoModel.user_id == user.id)
        )
    ).scalars()
    names = [brands.display_name(shop) for shop in saved if "." not in shop]
    try:
        return await run_in_threadpool(photos.analyze, raws, names)
    except (UnidentifiedImageError, Image.DecompressionBombError, OSError) as exc:
        raise HTTPException(422, "These files are not photos") from exc
