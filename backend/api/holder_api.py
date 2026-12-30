"""Card holders: who a card belongs to inside the family."""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.auth_core import is_user
from backend.db.models.card_model import CardModel
from backend.db.models.holder_model import HolderModel
from backend.db.models.user_model import UserModel
from backend.db.session import get_async_session

router = APIRouter(tags=["holder"])


class HolderBody(BaseModel):
    name: str = Field(max_length=40)

    @field_validator("name")
    @classmethod
    def strip(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Name cannot be empty")
        return v


class HolderSchema(HolderBody):
    id: int
    model_config = ConfigDict(from_attributes=True)


async def get_own_holder(
    holder_id: int, session: AsyncSession, user: UserModel
) -> HolderModel:
    result = await session.execute(
        select(HolderModel).where(
            HolderModel.id == holder_id, HolderModel.user_id == user.id
        )
    )
    holder = result.scalar_one_or_none()
    if not holder:
        raise HTTPException(404, "Holder not found")
    return holder


@router.get("/holders", response_model=list[HolderSchema])
async def list_holders(
    session: AsyncSession = Depends(get_async_session),
    user: UserModel = Depends(is_user),
):
    result = await session.execute(
        select(HolderModel)
        .where(HolderModel.user_id == user.id)
        .order_by(HolderModel.name)
    )
    return result.scalars().all()


@router.post("/holders", response_model=HolderSchema, status_code=201)
async def create_holder(
    body: HolderBody,
    session: AsyncSession = Depends(get_async_session),
    user: UserModel = Depends(is_user),
):
    holder = HolderModel(name=body.name, user_id=user.id)
    session.add(holder)
    await session.commit()
    return holder


@router.put("/holders/{holder_id}", response_model=HolderSchema)
async def rename_holder(
    holder_id: int,
    body: HolderBody,
    session: AsyncSession = Depends(get_async_session),
    user: UserModel = Depends(is_user),
):
    holder = await get_own_holder(holder_id, session, user)
    holder.name = body.name
    await session.commit()
    return holder


@router.delete("/holders/{holder_id}")
async def delete_holder(
    holder_id: int,
    session: AsyncSession = Depends(get_async_session),
    user: UserModel = Depends(is_user),
):
    """Remove a person. Their cards stay, assigned to nobody."""
    holder = await get_own_holder(holder_id, session, user)
    await session.execute(
        update(CardModel).where(CardModel.holder_id == holder.id).values(holder_id=None)
    )
    await session.delete(holder)
    await session.commit()
    return {"detail": "Holder deleted"}
