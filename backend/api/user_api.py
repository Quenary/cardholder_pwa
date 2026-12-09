from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.auth_core import (
    allow_registration,
    get_password_hash,
    is_creds_taken,
    is_user,
    lock_registration,
    verify_password,
)
from backend.core.owner_setup import (
    assert_owner_setup_token,
    consume_owner_setup_token,
)
from backend.core.user_core import delete_user as _delete_user
from backend.db.models.password_recovery_code_model import (
    PasswordRecoveryCodeModel,
)
from backend.db.models.refresh_token_model import RefreshTokenModel
from backend.db.models.user_model import UserModel
from backend.db.session import get_async_session
from backend.enums.user_role_enum import EUserRole
from backend.helpers.delay_to_minimum import delay_to_minimum
from backend.schemas.user_schema import (
    UserCreateSchema,
    UserSchema,
    UserUpdateSchema,
)

router = APIRouter(tags=["user"])


@router.post("/user", response_model=UserSchema, status_code=201)
@delay_to_minimum(1)
async def create_user(
    user: UserCreateSchema,
    session: AsyncSession = Depends(get_async_session),
    _=Depends(allow_registration),
):
    creds_taken = await is_creds_taken(session, user.username, user.email, None)
    if creds_taken:
        raise HTTPException(400, "Username or email is already taken")

    # The route dependency locks first. This call covers a direct use of the
    # handler, and a second update in the same transaction does not wait.
    await lock_registration(session)
    existing = await session.scalar(select(func.count()).select_from(UserModel))
    new_user = UserModel(
        username=user.username,
        email=user.email,
        hashed_password=get_password_hash(user.password),
    )
    first_account = not existing
    if first_account:
        assert_owner_setup_token(user.setup_token)
        new_user.role_code = EUserRole.OWNER
    session.add(new_user)
    await session.commit()
    if first_account:
        consume_owner_setup_token()
    await session.refresh(new_user)
    return new_user


@router.get("/user", response_model=UserSchema)
async def get_user(current_user=Depends(is_user)):
    return current_user


@router.put("/user", response_model=UserSchema)
async def update_user(
    data: UserUpdateSchema,
    session: AsyncSession = Depends(get_async_session),
    current_user: UserModel = Depends(is_user),
):
    creds_taken = await is_creds_taken(
        session, data.username, data.email, current_user.id
    )
    if creds_taken:
        raise HTTPException(400, detail="Username or email is already taken")
    email_changed = data.email != current_user.email
    username_changed = data.username != current_user.username
    if data.password or email_changed or username_changed:
        if not data.current_password or not verify_password(
            data.current_password, current_user.hashed_password
        ):
            raise HTTPException(400, detail="Current password is incorrect")

    if username_changed:
        current_user.username = data.username
    if email_changed:
        current_user.email = data.email
    if data.password:
        current_user.hashed_password = get_password_hash(data.password)
    await session.commit()
    await session.refresh(current_user)

    if data.password:
        # Same as after a recovery: a new password ends the old sessions,
        # so a stolen refresh token does not outlive the change.
        await session.execute(
            update(RefreshTokenModel)
            .where(RefreshTokenModel.user_id == current_user.id)
            .values(revoked=True)
        )
        await session.commit()

    if data.password or email_changed:
        # A recovery code still pending would otherwise reset the password
        # the user has just chosen, and after an email change it sits in a
        # mailbox that is no longer theirs, possibly the very reason for the
        # change. Same rule as a completed recovery, which revokes them all.
        await session.execute(
            update(PasswordRecoveryCodeModel)
            .where(PasswordRecoveryCodeModel.user_id == current_user.id)
            .values(revoked=True)
        )
        await session.commit()

    return current_user


@router.delete("/user")
async def delete_user(
    session: AsyncSession = Depends(get_async_session),
    current_user: UserModel = Depends(is_user),
):
    return await _delete_user(session, current_user)
