import logging

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    File,
    Form,
    HTTPException,
    UploadFile,
)
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from backend.api.brand_api import retry_pending
from backend.core import brands, importers
from backend.core.auth_core import is_user
from backend.db.models.card_model import CardModel
from backend.db.models.holder_model import HolderModel
from backend.db.models.user_model import UserModel
from backend.db.session import get_async_session
from backend.helpers.logo_storage import LogoError, save_logo
from backend.schemas.card_schema import CardCreateSchema

router = APIRouter(tags=["import"])
logger = logging.getLogger(__name__)

MAX_UPLOAD_BYTES = 25 * 1024 * 1024


@router.post("/import")
async def import_cards(
    tasks: BackgroundTasks,
    file: UploadFile = File(...),
    password: str | None = Form(None),
    session: AsyncSession = Depends(get_async_session),
    user: UserModel = Depends(is_user),
):
    """Add the cards of a backup file. Cards already there are left alone."""
    raw = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(raw) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, "File too large")
    try:
        items = await run_in_threadpool(importers.parse, raw, password)
    except importers.PasswordNeeded as exc:
        raise HTTPException(423, str(exc)) from exc
    except importers.ImportFileError as exc:
        raise HTTPException(422, str(exc)) from exc

    existing = {
        (c.name, c.code)
        for c in (
            await session.execute(select(CardModel).where(CardModel.user_id == user.id))
        ).scalars()
    }
    holders = {
        h.name: h
        for h in (
            await session.execute(
                select(HolderModel).where(HolderModel.user_id == user.id)
            )
        ).scalars()
    }
    added = skipped = invalid = 0
    for item in items:
        logo = item.pop("logo", None)
        holder_name = str(item.pop("holder", None) or "").strip()[:40]
        try:
            card = CardCreateSchema.model_validate(item | {"holder_id": None})
        except ValidationError:
            invalid += 1
            continue
        if not card.name.strip() or not card.code:
            invalid += 1
            continue
        if (card.name, card.code) in existing:
            skipped += 1
            continue
        existing.add((card.name, card.code))
        row = CardModel(**card.model_dump(), user_id=user.id)
        if holder_name:
            if holder_name not in holders:
                holders[holder_name] = HolderModel(name=holder_name, user_id=user.id)
                session.add(holders[holder_name])
                await session.flush()
            row.holder_id = holders[holder_name].id
        if logo:
            try:
                row.logo_file = await run_in_threadpool(save_logo, logo)
            except LogoError:
                logger.warning("Imported logo rejected")
        # Known shops get their usual logo, the others keep the file's one.
        row.logo_pending = not row.logo_file or (
            brands.known(card.name) is not None and not card.color
        )
        session.add(row)
        added += 1
    await session.commit()
    tasks.add_task(retry_pending)
    return {"added": added, "skipped": skipped, "invalid": invalid}
