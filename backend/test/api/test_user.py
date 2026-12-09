import asyncio
from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock

import pytest
from fastapi import HTTPException
from pytest_mock import MockerFixture
from sqlalchemy import func, select

import backend.core.owner_setup as owner_setup
from backend.api.user_api import create_user, update_user
from backend.core.auth_core import get_password_hash, verify_password
from backend.core.owner_setup import issue_owner_setup_token
from backend.db.models.settings_model import SettingModel
from backend.db.models.user_model import UserModel
from backend.enums.settings_enum import ESettingKey
from backend.enums.user_role_enum import EUserRole
from backend.schemas.user_schema import UserCreateSchema, UserUpdateSchema
from backend.testing import mock_session, sqlite_db

CURRENT_PASSWORD = "current1Q"
_CREATE = {
    "username": "user_name",
    "email": "user_email@example.com",
    "password": "123456qQ",
    "confirm_password": "123456qQ",
}
_PROFILE = {"username": "user_name", "email": "user_email@example.com"}
_NEW_PASSWORD = {
    **_PROFILE,
    "current_password": CURRENT_PASSWORD,
    "password": "123456qQ",
    "confirm_password": "123456qQ",
}


def _get_user_create(payload: dict | None = None) -> UserCreateSchema:
    return UserCreateSchema(**(payload or _CREATE))


def _get_user_update(payload: dict | None = None) -> UserUpdateSchema:
    return UserUpdateSchema(**(payload or _PROFILE))


def _get_current_user(email: str = "user_email@example.com") -> UserModel:
    return UserModel(
        id=1,
        username="user_name",
        email=email,
        hashed_password=get_password_hash(CURRENT_PASSWORD),
    )


def _creds_free(mocker: MockerFixture) -> None:
    mocker.patch(
        "backend.api.user_api.is_creds_taken",
        new_callable=AsyncMock,
        return_value=False,
    )


def _registration(name: str, setup_token: str | None = None) -> UserCreateSchema:
    payload: dict = {
        "username": name,
        "email": f"{name}@example.com",
        "password": "123456qQ",
        "confirm_password": "123456qQ",
    }
    if setup_token is not None:
        payload["setup_token"] = setup_token
    return _get_user_create(payload)


async def _allow_registration(session) -> None:
    session.add(
        SettingModel(
            key=ESettingKey.ALLOW_REGISTRATION,
            value="true",
            value_type="bool",
        )
    )
    await session.commit()


@pytest.mark.asyncio
async def test_the_first_account_is_the_owner(tmp_path) -> None:
    async with sqlite_db(tmp_path / "users.db") as maker:
        async with maker() as session:
            await _allow_registration(session)
            await issue_owner_setup_token(session)
            token = owner_setup._token
            first = await create_user(_registration("first_user", token), session, True)
        async with maker() as session:
            second = await create_user(_registration("second_user"), session, True)

    assert owner_setup._token is None

    assert first.role_code == EUserRole.OWNER
    assert second.role_code == EUserRole.MEMBER


@pytest.mark.asyncio
async def test_a_failed_commit_keeps_the_setup_token(
    tmp_path, mocker: MockerFixture
) -> None:
    async with sqlite_db(tmp_path / "users.db") as maker:
        async with maker() as session:
            await _allow_registration(session)
            await issue_owner_setup_token(session)
            token = owner_setup._token
            mocker.patch.object(
                session, "commit", side_effect=RuntimeError("commit failed")
            )
            with pytest.raises(RuntimeError, match="commit failed"):
                await create_user(_registration("first_user", token), session, True)
            assert owner_setup._token == token

        async with maker() as session:
            created = await create_user(
                _registration("first_user", token), session, True
            )

    assert created.role_code == EUserRole.OWNER
    assert owner_setup._token is None


@pytest.mark.asyncio
async def test_overlapping_registrations_produce_one_owner(tmp_path) -> None:
    async with sqlite_db(tmp_path / "race.db") as maker:
        async with maker() as session:
            await _allow_registration(session)
            await issue_owner_setup_token(session)
            token = owner_setup._token

        async def register(name: str) -> EUserRole:
            async with maker() as session:
                created = await create_user(_registration(name, token), session, True)
                return created.role_code

        roles = await asyncio.gather(register("alpha_user"), register("beta_user"))

    assert sorted(roles) == [EUserRole.MEMBER, EUserRole.OWNER]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("setup_token", "detail"),
    [
        (None, "Invalid or missing owner setup token"),
        ("not-the-token", "Invalid or missing owner setup token"),
    ],
)
async def test_first_registration_rejects_a_bad_setup_token(
    tmp_path, setup_token: str | None, detail: str
) -> None:
    async with sqlite_db(tmp_path / "users.db") as maker:
        async with maker() as session:
            await _allow_registration(session)
            await issue_owner_setup_token(session)
            with pytest.raises(HTTPException) as exc_info:
                await create_user(
                    _registration("first_user", setup_token), session, True
                )
            count = await session.scalar(select(func.count()).select_from(UserModel))

    assert exc_info.value.status_code == 403
    assert exc_info.value.detail == detail
    assert owner_setup._token is not None
    assert count == 0


@pytest.mark.asyncio
async def test_first_registration_rejects_an_expired_setup_token(tmp_path) -> None:
    async with sqlite_db(tmp_path / "users.db") as maker:
        async with maker() as session:
            await _allow_registration(session)
            await issue_owner_setup_token(session)
            token = owner_setup._token
            owner_setup._expires_at = datetime.now(UTC) - timedelta(seconds=1)
            with pytest.raises(HTTPException) as exc_info:
                await create_user(_registration("first_user", token), session, True)
            await issue_owner_setup_token(session)
            count = await session.scalar(select(func.count()).select_from(UserModel))

    assert exc_info.value.status_code == 403
    assert (
        exc_info.value.detail
        == "Owner setup token has expired. Please restart the instance."
    )
    assert owner_setup._token == token
    assert count == 0


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "call",
    [
        pytest.param(
            lambda session: create_user(_get_user_create(), session, True),
            id="create",
        ),
        pytest.param(
            lambda session: update_user(
                _get_user_update(), session, _get_current_user()
            ),
            id="update",
        ),
    ],
)
async def test_taken_credentials_are_refused(mocker: MockerFixture, call) -> None:
    session = mock_session()
    mocker.patch(
        "backend.api.user_api.is_creds_taken",
        new_callable=AsyncMock,
        return_value=True,
    )

    with pytest.raises(HTTPException) as exc_info:
        await call(session)

    assert exc_info.value.status_code == 400
    assert exc_info.value.detail == "Username or email is already taken"


@pytest.mark.asyncio
async def test_profile_updates_without_a_password(mocker: MockerFixture) -> None:
    user = _get_user_update()
    _creds_free(mocker)

    result = await update_user(user, mock_session(), _get_current_user())

    assert result.username == user.username
    assert result.email == user.email


@pytest.mark.asyncio
async def test_password_changes_when_the_current_one_matches(
    mocker: MockerFixture,
) -> None:
    _creds_free(mocker)

    result = await update_user(
        _get_user_update(_NEW_PASSWORD), mock_session(), _get_current_user()
    )

    assert verify_password("123456qQ", result.hashed_password)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "payload",
    [
        {**_PROFILE, "password": "123456qQ", "confirm_password": "123456qQ"},
        {**_NEW_PASSWORD, "current_password": "wrong1Qq"},
    ],
    ids=["missing", "wrong"],
)
async def test_password_change_needs_the_current_password(
    mocker: MockerFixture, payload: dict
) -> None:
    current_user = _get_current_user()
    _creds_free(mocker)

    with pytest.raises(HTTPException) as exc_info:
        await update_user(_get_user_update(payload), mock_session(), current_user)

    assert exc_info.value.status_code == 400
    assert verify_password(CURRENT_PASSWORD, current_user.hashed_password)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("field", "value", "previous"),
    [
        ("email", "new_email@example.com", "user_email@example.com"),
        ("username", "new_user_name", "user_name"),
    ],
)
async def test_identity_change_needs_the_current_password(
    mocker: MockerFixture, field: str, value: str, previous: str
) -> None:
    current_user = _get_current_user()
    _creds_free(mocker)

    with pytest.raises(HTTPException) as exc_info:
        await update_user(
            _get_user_update({**_PROFILE, field: value}),
            mock_session(),
            current_user,
        )

    assert exc_info.value.status_code == 400
    assert getattr(current_user, field) == previous


@pytest.mark.asyncio
async def test_username_changes_with_the_current_password(
    mocker: MockerFixture,
) -> None:
    _creds_free(mocker)

    result = await update_user(
        _get_user_update(
            {
                **_PROFILE,
                "username": "new_user_name",
                "current_password": CURRENT_PASSWORD,
            }
        ),
        mock_session(),
        _get_current_user(),
    )

    assert result.username == "new_user_name"


async def _statements(mocker: MockerFixture, payload: dict) -> list[str]:
    session = mock_session()
    _creds_free(mocker)
    await update_user(_get_user_update(payload), session, _get_current_user())
    return [str(call.args[0]) for call in session.execute.mock_calls if call.args]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("payload", "revokes_codes", "revokes_sessions"),
    [
        (_NEW_PASSWORD, True, True),
        (
            {
                **_PROFILE,
                "email": "new_email@example.com",
                "current_password": CURRENT_PASSWORD,
            },
            True,
            False,
        ),
        (
            {
                **_PROFILE,
                "username": "new_user_name",
                "current_password": CURRENT_PASSWORD,
            },
            False,
            False,
        ),
    ],
    ids=["password", "email", "username"],
)
async def test_recovery_codes_and_sessions_follow_the_change(
    mocker: MockerFixture,
    payload: dict,
    revokes_codes: bool,
    revokes_sessions: bool,
) -> None:
    statements = await _statements(mocker, payload)

    assert (
        any("UPDATE password_recovery_codes" in stmt for stmt in statements)
        is revokes_codes
    )
    assert (
        any("UPDATE refresh_token" in stmt for stmt in statements) is revokes_sessions
    )


@pytest.mark.parametrize("username", ["", "   ", "\t\n"])
def test_username_must_not_be_blank(username: str) -> None:
    with pytest.raises(ValueError, match="must not be empty"):
        _get_user_create({**_CREATE, "username": username})
    with pytest.raises(ValueError, match="must not be empty"):
        _get_user_update({"username": username, "email": "user_email@example.com"})
