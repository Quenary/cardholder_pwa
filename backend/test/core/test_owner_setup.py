import logging
from datetime import UTC, datetime, timedelta

import pytest
from fastapi import HTTPException

import backend.core.owner_setup as owner_setup
from backend.core.owner_setup import (
    assert_owner_setup_token,
    consume_owner_setup_token,
    issue_owner_setup_token,
)
from backend.db.models.user_model import UserModel
from backend.testing import sqlite_db


async def _issued(tmp_path, name: str) -> str:
    async with sqlite_db(tmp_path / name) as maker:
        async with maker() as session:
            await issue_owner_setup_token(session)
    token = owner_setup._token
    assert token is not None
    return token


@pytest.mark.asyncio
async def test_issue_logs_one_token_for_an_empty_database(tmp_path, caplog) -> None:
    with caplog.at_level(logging.ERROR):
        token = await _issued(tmp_path, "empty.db")
        await _issued(tmp_path, "empty-again.db")

    assert owner_setup._token == token
    assert owner_setup._issued is True
    logged = [
        record for record in caplog.records if "Owner setup token:" in record.message
    ]
    assert len(logged) == 1
    assert token in logged[0].message
    assert logged[0].levelno == logging.CRITICAL


@pytest.mark.asyncio
async def test_issue_skips_when_a_user_exists(tmp_path, caplog) -> None:
    async with sqlite_db(tmp_path / "users.db") as maker:
        async with maker() as session:
            session.add(
                UserModel(
                    username="owner",
                    email="owner@example.com",
                    hashed_password="hash",
                )
            )
            await session.commit()
            with caplog.at_level(logging.WARNING):
                await issue_owner_setup_token(session)

    assert owner_setup._token is None
    assert owner_setup._issued is False
    assert "Owner setup token:" not in caplog.text


def test_a_wrong_token_is_rejected_and_kept() -> None:
    owner_setup._token = "a" * 32
    owner_setup._expires_at = datetime.now(UTC) + timedelta(minutes=5)
    owner_setup._issued = True

    with pytest.raises(HTTPException) as exc_info:
        assert_owner_setup_token("b" * 32)

    assert exc_info.value.status_code == 403
    assert exc_info.value.detail == "Invalid or missing owner setup token"
    assert owner_setup._token == "a" * 32


def test_an_expired_token_is_rejected_and_not_replaced() -> None:
    owner_setup._token = "a" * 32
    owner_setup._expires_at = datetime.now(UTC) - timedelta(seconds=1)
    owner_setup._issued = True

    with pytest.raises(HTTPException) as exc_info:
        assert_owner_setup_token("a" * 32)

    assert exc_info.value.status_code == 403
    assert (
        exc_info.value.detail
        == "Owner setup token has expired. Please restart the instance."
    )
    assert owner_setup._token == "a" * 32


def test_a_non_ascii_token_is_rejected_and_kept() -> None:
    owner_setup._token = "a" * 32
    owner_setup._expires_at = datetime.now(UTC) + timedelta(minutes=5)
    owner_setup._issued = True

    with pytest.raises(HTTPException) as exc_info:
        assert_owner_setup_token("токен")

    assert exc_info.value.status_code == 403
    assert exc_info.value.detail == "Invalid or missing owner setup token"
    assert owner_setup._token == "a" * 32


def test_a_valid_token_is_consumed_only_after_consume() -> None:
    owner_setup._token = "a" * 32
    owner_setup._expires_at = datetime.now(UTC) + timedelta(minutes=5)
    owner_setup._issued = True

    assert_owner_setup_token("a" * 32)
    assert owner_setup._token == "a" * 32

    consume_owner_setup_token()

    assert owner_setup._token is None
    with pytest.raises(HTTPException) as exc_info:
        assert_owner_setup_token("a" * 32)
    assert exc_info.value.status_code == 403
