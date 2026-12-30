"""Photos of a card (front, back, screenshot): the barcode and the shop name.

Barcodes are read with ZXing, text with a local Tesseract.
"""

import csv
import difflib
import io
import logging
import os
import shutil
import subprocess
import time

import zxingcpp
from PIL import Image, ImageOps

from backend.core import brands
from backend.core.importers import CODE_TYPES

logger = logging.getLogger(__name__)

MAX_SIDE = 2200
# A textured picture (a blanket, a carpet) can keep Tesseract busy for minutes:
# text recognition gets this long for all the photos of a card together.
OCR_SECONDS = 15
OCR_PASS_SECONDS = 8
OCR_SIDE = 1600
# Words printed on many cards that are not the shop.
GENERIC = frozenset(
    "card carta tessera fedelta loyalty club member membership fidelity punti "
    "points vip gold the www com codice numero cliente "
    "klarna stocard wallet scan barcode".split()
)


def _open(raw: bytes) -> Image.Image:
    with Image.open(io.BytesIO(raw)) as source:
        image = ImageOps.exif_transpose(source).convert("RGB")
    image.thumbnail((MAX_SIDE, MAX_SIDE))
    return image


def read_code(image: Image.Image) -> tuple[str, str] | None:
    """``(code, code type)`` of the first readable barcode."""
    for found in zxingcpp.read_barcodes(image):
        name = found.format.name.upper()
        for zxing, drawing in CODE_TYPES.items():
            if name.startswith(zxing.replace("_", "")) and found.text:
                return found.text, drawing
    return None


def read_lines(image: Image.Image, deadline: float) -> list[tuple[str, int]]:
    """``(text, height)`` of the text lines, tallest first."""
    if not shutil.which("tesseract"):
        logger.warning("tesseract is not installed: shop names are not read")
        return []
    gray = ImageOps.grayscale(image)
    if max(gray.size) < OCR_SIDE:
        gray = gray.resize((gray.width * 2, gray.height * 2))
    gray.thumbnail((OCR_SIDE, OCR_SIDE))
    lines: dict[tuple, list] = {}
    # Logos are often light on a colored ground: read the negative too.
    for variant, picture in enumerate((gray, ImageOps.invert(gray))):
        left = deadline - time.monotonic()
        if left < 1:
            break
        buffer = io.BytesIO()
        picture.save(buffer, format="PNG")
        try:
            output = subprocess.run(
                ["tesseract", "-", "-", "--psm", "11", "-l", "ita+eng", "tsv"],
                input=buffer.getvalue(),
                capture_output=True,
                timeout=min(left, OCR_PASS_SECONDS),
                check=True,
                # Its threads fight each other inside a small container.
                env={**os.environ, "OMP_THREAD_LIMIT": "1"},
            ).stdout.decode("utf-8", "replace")
        except (subprocess.SubprocessError, OSError):
            logger.warning("Text recognition failed", exc_info=True)
            continue
        for row in csv.DictReader(
            io.StringIO(output), delimiter="\t", quoting=csv.QUOTE_NONE
        ):
            word = (row.get("text") or "").strip()
            if not word or float(row.get("conf") or -1) < 55:
                continue
            key = (variant, row["block_num"], row["par_num"], row["line_num"])
            line = lines.setdefault(key, [[], 0])
            line[0].append(word)
            line[1] = max(line[1], int(row["height"]))
    return sorted(((" ".join(w), h) for w, h in lines.values()), key=lambda x: -x[1])


def _candidates(lines: list[tuple[str, int]]) -> list[str]:
    result = []
    for text, _height in lines:
        words = [
            w
            for w in brands.normalize(text).split()
            if len(w) >= 3 and w not in GENERIC and not w.isdigit()
        ]
        candidate = " ".join(words[:3])
        if candidate and candidate not in result:
            result.append(candidate)
    return result


def find_shop(
    lines: list[tuple[str, int]], saved: list[str]
) -> tuple[str | None, bool]:
    """``(name, sure)``: a shop we know, else one that has a logo, else a guess."""
    candidates = _candidates(lines)
    words = [w for c in candidates for w in [c, *c.split()]]
    for shop in [*brands.KNOWN, *saved]:
        # Cleaned like the read text, or short words would never match.
        wanted = " ".join(_candidates([(shop, 0)]))
        if not wanted:
            continue
        cutoff = 0.8 if len(wanted) >= 5 else 1.0
        if difflib.get_close_matches(wanted, words, n=1, cutoff=cutoff):
            chain = brands.known(shop)
            return brands.display_name(chain[0]) if chain else shop, True
    # A logo search that answers with that very name means it is a shop.
    if brands.is_enabled():
        # Three letters out of a textured picture always find some logo.
        for candidate in [c for c in candidates if len(c) >= 4][:3]:
            try:
                if brands.best_domain(candidate, brands.search(candidate)):
                    return candidate.title(), True
            except (OSError, ValueError, KeyError):
                break
    guess = next((c for c in candidates if len(c) >= 4), None)
    return (guess.title(), False) if guess else (None, False)


def analyze(raws: list[bytes], saved: list[str]) -> dict:
    """Read all the photos of one card."""
    code = code_type = None
    lines: list[tuple[str, int]] = []
    deadline = time.monotonic() + OCR_SECONDS
    for raw in raws:
        image = _open(raw)
        if not code and (found := read_code(image)):
            code, code_type = found
        lines += read_lines(image, deadline)
    lines.sort(key=lambda x: -x[1])
    name, sure = find_shop(lines, saved)
    return {"code": code, "code_type": code_type, "name": name, "name_sure": sure}
