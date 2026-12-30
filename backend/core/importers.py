"""Read card backups: Catima, Stocard, Klarna, Fidme, Voucher Vault and this app's own.

Written from the file formats; no code taken from other projects.

Every reader yields the same dicts: the card fields, plus ``holder`` (a name)
and ``logo`` (image bytes) when the file has them.
"""

import base64
import binascii
import csv
import io
import json
import re
import zipfile

import pyzipper
from pypdf import PdfReader
from pypdf.errors import FileNotDecryptedError, PyPdfError

MAX_ENTRY_BYTES = 10 * 1024 * 1024
MAX_CARDS = 2000
MAX_PDF_PAGES = 200
MAX_TOTAL_BYTES = 200 * 1024 * 1024

# Catima (ZXing) names to the names the app draws with.
CODE_TYPES = {
    "AZTEC": "azteccode",
    "CODABAR": "rationalizedCodabar",
    "CODE_39": "code39",
    "CODE_93": "code93",
    "CODE_128": "code128",
    "DATA_MATRIX": "datamatrix",
    "EAN_8": "ean8",
    "EAN_13": "ean13",
    "ITF": "interleaved2of5",
    "MAXICODE": "maxicode",
    "PDF_417": "pdf417",
    "QR_CODE": "qrcode",
    "UPC_A": "upca",
    "UPC_E": "upce",
}


class ImportFileError(ValueError):
    """The file cannot be read as a card backup."""


class PasswordNeeded(ImportFileError):
    """The zip is encrypted and the password is missing or wrong."""


def _code_type(name: str | None, code: str) -> str:
    """The drawing name of a ZXing format, guessed when the file has none."""
    known = CODE_TYPES.get((name or "").upper().replace("-", "_"))
    if known:
        return known
    if len(code) == 13 and code.isdigit():
        check = sum(int(d) * (3 if i % 2 else 1) for i, d in enumerate(code[:12]))
        if (10 - check % 10) % 10 == int(code[-1]):
            return "ean13"
    return "code128"


def _catima_rows(text: str, image) -> list[dict]:
    reader = csv.reader(io.StringIO(text, newline=""))
    header = None
    cards = []
    for row in reader:
        if header is None:
            if "store" in row and "cardid" in row:
                header = row
            continue
        if not row:  # end of the cards section
            break
        item = dict(zip(header, row, strict=False))
        card_id = item.get("cardid", "")
        code = item.get("barcodeid") or card_id
        note = item.get("note", "")
        if code != card_id and card_id:
            note = f"{note}\nNumero carta: {card_id}".strip()
        cards.append(
            {
                "name": item.get("store", ""),
                "code": code,
                # No barcode in Catima means "only the number": still usable.
                "code_type": _code_type(item.get("barcodetype"), code),
                "notes": note or None,
                "is_favorite": item.get("starstatus") == "1",
                "logo": image(f"card_{item.get('_id')}_icon.png"),
            }
        )
    if header is None:
        raise ImportFileError("No card table found")
    return cards


def _own_csv(text: str) -> list[dict]:
    cards = []
    for row in csv.DictReader(io.StringIO(text, newline="")):
        # The export protects spreadsheet formulas with a leading quote.
        card = {
            key: value[1:] if value.startswith("'") else value
            for key, value in row.items()
            if key and value
        }
        card["is_favorite"] = card.get("is_favorite") == "True"
        cards.append(card)
    return cards


def _own_json(text: str) -> list[dict]:
    try:
        cards = json.loads(text)["cards"]
        for card in cards:
            logo = card.pop("logo_webp_base64", None)
            card["logo"] = base64.b64decode(logo) if logo else None
    except (KeyError, TypeError, AttributeError, binascii.Error, ValueError):
        raise ImportFileError("Not an export of this app") from None
    return cards


def _text(raw: bytes) -> str:
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise ImportFileError("The file is not UTF-8 text") from None


def _stocard(names: list[str], read) -> list[dict]:
    """extracts/<user>/users/<user>/loyalty-cards/<card>/... (Stocard, Klarna)."""
    cards: dict[str, dict] = {}
    providers: dict[str, dict] = {}
    for name in names:
        parts = name.split("/")
        for folder, found in (
            ("loyalty-cards", cards),
            ("loyalty-card-custom-providers", providers),
        ):
            if folder not in parts[:-2]:
                continue
            at = parts.index(folder)
            item = found.setdefault(parts[at + 1], {})
            rest = "/".join(parts[at + 2 :])
            if rest == "content.json":
                item.update(json.loads(_text(read(name) or b"{}")))
            elif rest == "notes/default/content.json":
                item["note"] = json.loads(_text(read(name) or b"{}")).get("content")
            elif rest == "logo.png":
                item["logo"] = read(name)
    result = []
    for card in cards.values():
        reference = card.get("input_provider_reference") or {}
        provider = providers.get(
            str(reference.get("identifier", "")).rsplit("/", 1)[-1], {}
        )
        code = str(card.get("input_id") or "")
        store = card.get("input_provider_name") or provider.get("name")
        label = card.get("label")
        notes = [card.get("note"), label if label != store else None]
        result.append(
            {
                # Old exports name only custom shops: keep the card anyway.
                "name": str(store or label or "Carta senza nome"),
                "code": code,
                "code_type": _code_type(card.get("input_barcode_format"), code),
                "notes": "\n".join(str(n) for n in notes if n) or None,
                "logo": provider.get("logo"),
            }
        )
    return result


def _fidme(text: str) -> list[dict]:
    cards = []
    for row in csv.DictReader(io.StringIO(text, newline=""), delimiter=";"):
        code = (row.get("Reference") or "").strip()
        if not code:  # expired cards are exported without a number
            continue
        notes = [row.get("Program")]
        notes.append(f"{row.get('Firstname') or ''} {row.get('Lastname') or ''}")
        cards.append(
            {
                "name": (row.get("Retailer") or "").strip(),
                "code": code,
                "code_type": _code_type(None, code),
                "notes": "\n".join(n.strip() for n in notes if n and n.strip()) or None,
            }
        )
    return cards


def _voucher_vault(text: str) -> list[dict]:
    types = {"CODE128": "CODE_128", "CODE39": "CODE_39", "EAN13": "EAN_13"}
    types |= {"PDF417": "PDF_417", "QR": "QR_CODE"}
    try:
        return [
            {
                "name": str(item["description"]),
                "code": str(item["code"]),
                "code_type": _code_type(
                    types.get(item.get("codeType")), str(item["code"])
                ),
            }
            for item in json.loads(text)
        ]
    except (KeyError, TypeError, AttributeError, ValueError):
        raise ImportFileError("Not a Voucher Vault export") from None


UUID = re.compile(r"[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}", re.I)


def klarna_text(text: str) -> list[dict]:
    """Klarna's data export lists, per card, an internal id and the number.

    No shop names: the cards come in numbered, to be renamed by hand.
    """
    if not re.search(r"loyalty card|fedelt", text, re.I):
        raise ImportFileError("No loyalty cards in this PDF")
    cards: list[dict] = []
    for block in UUID.split(text)[1:]:
        number = next(
            (w for w in block.split() if len(w) >= 4 and re.search(r"\d", w)), None
        )
        if number:
            cards.append(
                {
                    "name": f"Klarna {len(cards) + 1}",
                    "code": number,
                    "code_type": _code_type(None, number),
                    "notes": "Importata da Klarna: rinomina con il nome del negozio",
                }
            )
    if not cards:
        raise ImportFileError("No loyalty cards in this PDF")
    return cards


def _pdf(raw: bytes, password: str | None) -> list[dict]:
    try:
        reader = PdfReader(io.BytesIO(raw))
        if reader.is_encrypted and not reader.decrypt(password or ""):
            raise PasswordNeeded("The file is protected by a password")
        if len(reader.pages) > MAX_PDF_PAGES:
            raise ImportFileError("The PDF has too many pages")
        return klarna_text("\n".join(page.extract_text() for page in reader.pages))
    except FileNotDecryptedError:
        raise PasswordNeeded("The file is protected by a password") from None
    except PyPdfError:
        raise ImportFileError("The PDF cannot be read") from None


def _zip(raw: bytes, password: str | None) -> list[dict]:
    try:
        archive = pyzipper.AESZipFile(io.BytesIO(raw))
        if password:
            archive.setpassword(password.encode())
        entries = {info.filename: info for info in archive.infolist()}
        total = 0

        def read(name: str) -> bytes | None:
            nonlocal total
            info = entries.get(name)
            if not info or info.file_size > MAX_ENTRY_BYTES:
                return None
            total += info.file_size
            if total > MAX_TOTAL_BYTES:
                raise ImportFileError("The zip holds too much data")
            return archive.read(info)

        if "catima.csv" in entries:
            return _catima_rows(_text(read("catima.csv") or b""), read)
        if "loyalty_programs.csv" in entries:
            return _fidme(_text(read("loyalty_programs.csv") or b""))
        if any("/loyalty-cards/" in name for name in entries):
            return _stocard(list(entries), read)
        pdf = next((n for n in entries if n.lower().endswith(".pdf")), None)
        if pdf:
            return _pdf(read(pdf) or b"", password)
        raise ImportFileError("This zip is not a supported card export")
    except RuntimeError:  # missing or wrong password
        raise PasswordNeeded("The zip is protected by a password") from None
    except (zipfile.BadZipFile, pyzipper.BadZipFile, NotImplementedError):
        raise ImportFileError("The zip file is damaged") from None


def parse(raw: bytes, password: str | None = None) -> list[dict]:
    """The cards in a backup file, whatever its format."""
    try:
        if raw.startswith(b"%PDF"):
            cards = _pdf(raw, password)
        elif raw.startswith(b"PK"):
            cards = _zip(raw, password)
        else:
            text = _text(raw).strip()
            if text.startswith("{"):
                cards = _own_json(text)
            elif text.startswith("["):
                cards = _voucher_vault(text)
            elif text.startswith("name,"):
                cards = _own_csv(text)
            elif text.startswith("Retailer;"):
                cards = _fidme(text)
            else:
                cards = _catima_rows(text, lambda _name: None)
    except (csv.Error, json.JSONDecodeError, AttributeError, IndexError):
        raise ImportFileError("The file is damaged") from None
    if len(cards) > MAX_CARDS:
        raise ImportFileError(f"More than {MAX_CARDS} cards in one file")
    return cards
