from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core import duplicates, photo_store
from backend.core.auth_core import is_user
from backend.db.models.card_model import CardModel
from backend.db.models.card_photo_model import CardPhotoModel
from backend.db.models.card_share_model import CardShareModel
from backend.db.models.user_model import UserModel
from backend.db.session import get_async_session
from backend.helpers.logo_storage import delete_logo
from backend.schemas.card_schema import NAME_MAX_LENGTH, CardSchema

router = APIRouter(tags=["duplicate cards"], prefix="/card-duplicates")


class GroupSchema(BaseModel):
    kind: Literal["code", "name"]
    cards: list[CardSchema]


class MergeBody(BaseModel):
    keep_id: int
    remove_ids: list[int] = Field(min_length=1, max_length=200)
    fill: bool = True


class NameBody(BaseModel):
    id: int
    name: str = Field(min_length=1, max_length=NAME_MAX_LENGTH)


class RenameBody(BaseModel):
    names: list[NameBody] = Field(min_length=1, max_length=200)


@router.get("", response_model=list[GroupSchema])
async def find_duplicates(
    session: AsyncSession = Depends(get_async_session),
    user: UserModel = Depends(is_user),
):
    cards = await session.execute(select(CardModel).where(CardModel.user_id == user.id))
    return [
        {"kind": kind, "cards": same}
        for kind, same in duplicates.find(list(cards.scalars()))
    ]


@router.post("/rename")
async def rename(
    body: RenameBody,
    session: AsyncSession = Depends(get_async_session),
    user: UserModel = Depends(is_user),
):
    """Number cards of one shop. Unlike an edit, the logo stays as it is."""
    for item in body.names:
        card = await session.get(CardModel, item.id)
        if card is None or card.user_id != user.id:
            raise HTTPException(404, "Card not found")
        card.name = item.name.strip()
    await session.commit()
    return {"renamed": len(body.names)}


@router.post("/merge")
async def merge(
    body: MergeBody,
    session: AsyncSession = Depends(get_async_session),
    user: UserModel = Depends(is_user),
):
    ids = set(body.remove_ids)
    if body.keep_id in ids:
        raise HTTPException(422, "The kept card cannot also be removed")
    found = await session.execute(
        select(CardModel).where(
            CardModel.id.in_({*ids, body.keep_id}), CardModel.user_id == user.id
        )
    )
    cards = {card.id: card for card in found.scalars()}
    if len(cards) != len(ids) + 1:
        raise HTTPException(404, "Card not found")
    keep = cards.pop(body.keep_id)
    shared = await session.execute(
        select(CardShareModel.shared_with_user_id).where(
            CardShareModel.card_id == keep.id
        )
    )
    already = set(shared.scalars())
    orphan_logos = []
    for card in cards.values():
        if body.fill:
            duplicates.absorb(keep, card)
            # Whoever saw the removed card goes on seeing the kept one.
            shares = await session.execute(
                select(CardShareModel).where(CardShareModel.card_id == card.id)
            )
            for share in shares.scalars():
                if share.shared_with_user_id not in already:
                    already.add(share.shared_with_user_id)
                    share.card = keep
            await session.execute(
                update(CardPhotoModel)
                .where(CardPhotoModel.card_id == card.id)
                .values(card_id=keep.id)
            )
        orphan_logos.append(card.logo_file)
    await session.flush()
    for card in cards.values():
        await session.delete(card)
    await session.commit()
    for file_name in orphan_logos:
        delete_logo(file_name)
    await photo_store.delete_where(session, CardPhotoModel.card_id.in_(ids))
    return {"removed": len(ids)}
