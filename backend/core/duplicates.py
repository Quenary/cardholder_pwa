"""Cards saved twice: how they are recognised and how one absorbs another."""

import re

from backend.db.models.card_model import CardModel


def code_key(code: str) -> str:
    """The same printed number, however it was typed or read."""
    code = code.strip()
    if not re.fullmatch(r"[\d\s-]+", code):
        # Letters in a QR payload can be case sensitive: compare as they are.
        return code
    digits = re.sub(r"[\s-]", "", code)
    # A UPC-A is read as an EAN-13 with a leading zero.
    return digits[1:] if len(digits) == 13 and digits.startswith("0") else digits


def _name_key(card: CardModel) -> str:
    return "".join(c for c in card.name.casefold() if c.isalnum())


def _completeness(card: CardModel) -> tuple:
    filled = sum(
        bool(value)
        for value in (
            card.logo_file,
            card.notes,
            card.description,
            card.color,
            card.holder_id,
        )
    )
    return bool(card.is_favorite), filled, card.used_at or card.created_at, card.id


def find(cards: list[CardModel]) -> list[tuple[str, list[CardModel]]]:
    """Groups of ("code" or "name", cards), the most complete card first.

    Only the same code means the same card. Cards with one name and different
    codes are different cards, listed so they can be told apart with numbers.
    """
    by_code: dict[str, list[CardModel]] = {}
    for card in sorted(cards, key=_completeness, reverse=True):
        by_code.setdefault(code_key(card.code), []).append(card)
    by_name: dict[str, list[CardModel]] = {}
    for same in by_code.values():
        by_name.setdefault(_name_key(same[0]), []).append(same[0])
    return [("code", same) for same in by_code.values() if len(same) > 1] + [
        ("name", sorted(same, key=lambda card: card.id))
        for key, same in by_name.items()
        if key and len(same) > 1
    ]


def absorb(keep: CardModel, other: CardModel) -> None:
    """Give the kept card what only the other one has. Nothing is overwritten."""
    for field in ("description", "color", "holder_id"):
        if not getattr(keep, field):
            setattr(keep, field, getattr(other, field))
    if other.notes and other.notes not in (keep.notes or ""):
        keep.notes = "\n".join(filter(None, [keep.notes, other.notes]))
    if not keep.logo_file and other.logo_file:
        # The file changes owner, so it must survive the other card.
        keep.logo_file, other.logo_file = other.logo_file, None
        keep.brand_domain = other.brand_domain
        keep.logo_pending = False
    keep.is_favorite = keep.is_favorite or other.is_favorite
    if other.used_at and (not keep.used_at or other.used_at > keep.used_at):
        keep.used_at = other.used_at
