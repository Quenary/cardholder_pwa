"""Take the data out: JSON (complete, logos included) or CSV (spreadsheet)."""

import base64
import csv
import io
import json

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.auth_core import is_user
from backend.db.models.card_model import CardModel
from backend.db.models.holder_model import HolderModel
from backend.db.models.user_model import UserModel
from backend.db.session import get_async_session
from backend.helpers.logo_storage import logo_path
from backend.helpers.now import now

router = APIRouter(tags=["export"])

FIELDS = [
    "name",
    "code",
    "code_type",
    "holder",
    "description",
    "notes",
    "color",
    "is_favorite",
    "created_at",
    "updated_at",
    "used_at",
]
# Spreadsheets run cells starting with these as formulas.
FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")
FREE_TEXT = ("name", "holder", "description", "notes")


def _row(card: CardModel, holders: dict[int, str]) -> dict:
    row = {f: getattr(card, f, None) for f in FIELDS if f != "holder"}
    row["holder"] = holders.get(card.holder_id)
    for key in ("created_at", "updated_at", "used_at"):
        row[key] = row[key].isoformat() if row[key] else None
    return row


def _logo(card: CardModel) -> str | None:
    path = logo_path(card.logo_file) if card.logo_file else None
    if not path:
        return None
    with open(path, "rb") as handle:
        return base64.b64encode(handle.read()).decode()


@router.get("/export")
async def export_data(
    format: str = Query("json", pattern="^(json|csv)$"),
    session: AsyncSession = Depends(get_async_session),
    user: UserModel = Depends(is_user),
):
    holders = {
        h.id: h.name
        for h in (
            await session.execute(
                select(HolderModel).where(HolderModel.user_id == user.id)
            )
        ).scalars()
    }
    cards = (
        (
            await session.execute(
                select(CardModel)
                .where(CardModel.user_id == user.id)
                .order_by(CardModel.name)
            )
        )
        .scalars()
        .all()
    )
    filename = f"carte-{now():%Y-%m-%d}.{format}"
    if format == "json":
        body = json.dumps(
            {
                "exported_at": now().isoformat(),
                "holders": sorted(holders.values()),
                "cards": [
                    _row(c, holders) | {"logo_webp_base64": _logo(c)} for c in cards
                ],
            },
            ensure_ascii=False,
            indent=2,
        )
        media = "application/json"
    else:
        out = io.StringIO()
        writer = csv.DictWriter(out, fieldnames=FIELDS)
        writer.writeheader()
        for card in cards:
            row = _row(card, holders)
            for key in FREE_TEXT:
                if row[key] and row[key].startswith(FORMULA_PREFIXES):
                    row[key] = "'" + row[key]
            writer.writerow(row)
        # The BOM makes Excel read accents correctly.
        body = "\ufeff" + out.getvalue()
        media = "text/csv"
    return Response(
        body,
        media_type=f"{media}; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Cache-Control": "no-store",
        },
    )
