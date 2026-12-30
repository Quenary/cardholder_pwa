"""Brand logos and colors from logo.dev.

Needs LOGO_DEV_SECRET_KEY (server side) and LOGO_DEV_PUBLIC_KEY (previews).
Personal projects need no attribution, the app shows one anyway.
"""

import colorsys
import json
import logging
import os
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Iterable
from io import BytesIO
from typing import cast

from PIL import Image

from backend.core.nearby import normalize

logger = logging.getLogger(__name__)

API = "https://api.logo.dev/v2"
AGENT = "family-cardholder/1.0"


class Unavailable(OSError):
    """Out of quota, rate limited or down: worth trying again later."""


# Italian chains, checked by eye: searching by name picks look-alike companies,
# old or anniversary logos, or nothing at all (accents).
KNOWN = {
    "acqua e sapone": ("acquaesapone.it", "#0a84c9"),
    "aldi": ("aldi.it", "#00005f"),
    "arcaplanet": ("arcaplanet.it", "#1d1d1b"),
    "bennet": ("bennet.com", "#e30613"),
    "brico": ("brico.it", "#e8452c"),
    "calzedonia": ("calzedonia.com", "#111111"),
    "carrefour": ("carrefour.it", "#0b4da2"),
    "conad": ("conad.it", "#f28c00"),
    "coop": ("coopalleanza3-0.it", "#e3000f"),
    "decathlon": ("decathlon.it", "#3643ba"),
    "despar": ("despar.it", "#00843d"),
    "douglas": ("douglas.it", "#7fd1c4"),
    "esselunga": ("esselunga.it", "#e10613"),
    "fidaty": ("esselunga.it", "#e10613"),
    "euronics": ("euronics.it", "#1d4289"),
    "eurospin": ("eurospin.it", "#0a66b0"),
    "feltrinelli": ("lafeltrinelli.it", "#dc281a"),
    "gigante": ("ilgigante.net", "#10468f"),
    "ikea": ("ikea.com", "#0058a3"),
    "iperal": ("iperal.it", "#00995d"),
    "leroy merlin": ("leroymerlin.it", "#78be20"),
    "lidl": ("lidl.it", "#0050aa"),
    "md": ("mdspa.it", "#e2001a"),
    "mediaworld": ("mediaworld.it", "#df0000"),
    "mondadori": ("mondadoristore.it", "#b3121f"),
    "obi": ("obi-italia.it", "#ff7a00"),
    "ovs": ("ovs.it", "#0a1a2f"),
    "penny": ("penny.it", "#cd1414"),
    "sephora": ("sephora.it", "#111111"),
    "tigota": ("tigota.it", "#009ca6"),
    "tigros": ("tigros.it", "#fccc09"),
    "unes": ("unes.it", "#ea5b0c"),
    "unieuro": ("unieuro.it", "#f39200"),
    "zara": ("zara.com", "#111111"),
}


def known(name: str) -> tuple[str, str] | None:
    """``(domain, color)`` when the card name mentions a listed chain."""
    text = f" {' '.join(normalize(name).split())} "
    return next((v for k, v in KNOWN.items() if f" {k} " in text), None)


# Words people add around the shop name when naming a card.
FILLER = frozenset(
    "carta tessera card fidelity fedelta club punti raccolta del della di la il "
    "mia mio mamma papa nonna nonno".split()
)


def shop_name(card_name: str) -> str:
    """ "Tessera punti Panorama" -> "panorama"."""
    words = [w for w in normalize(card_name).split() if w not in FILLER]
    # "Coop 2" is a second card of the same shop.
    if len(words) > 1 and words[-1].isdigit() and len(words[-1]) <= 2:
        words.pop()
    return " ".join(words) or card_name


def shop_key(card_name: str) -> str:
    """Cards with the same key are cards of the same shop."""
    chain = known(card_name)
    return chain[0] if chain else shop_name(card_name)


def bundled(domain: str) -> bytes | None:
    """Logo of a listed chain, shipped with the app: no quota, always the same."""
    if all(domain != d for d, _ in KNOWN.values()):
        return None
    path = os.path.join(os.path.dirname(__file__), "brand_logos", f"{domain}.png")
    if not os.path.isfile(path):
        return None
    with open(path, "rb") as handle:
        return handle.read()


SPELLING = {"ikea": "IKEA", "ovs": "OVS", "md": "MD", "obi": "OBI",
            "mediaworld": "MediaWorld", "tigota": "Tigotà",
            "gigante": "Il Gigante"}  # fmt: skip


def display_name(shop: str) -> str:
    """Readable name of a shop key (a chain's domain or a card name)."""
    name = next((n for n, (d, _) in KNOWN.items() if d == shop), shop)
    return SPELLING.get(name, name.title())


def is_enabled() -> bool:
    return bool(os.getenv("LOGO_DEV_SECRET_KEY"))


def _get(url: str, key: str | None = None) -> bytes:
    headers = {"User-Agent": AGENT}
    if key:
        headers["Authorization"] = f"Bearer {key}"
    request = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=8) as response:
            # 202: the brand is still being indexed.
            if response.status == 202:
                raise Unavailable("202")
            return response.read(3 * 1024 * 1024)
    except urllib.error.HTTPError as exc:
        if exc.code in (402, 429) or exc.code >= 500:
            raise Unavailable(str(exc.code)) from None
        raise ValueError(f"brand service answered {exc.code}") from None
    except (urllib.error.URLError, TimeoutError) as exc:
        raise Unavailable(type(exc).__name__) from None


def _api(path: str, **params: str):
    url = f"{API}/{path}?{urllib.parse.urlencode(params)}"
    return json.loads(_get(url, os.environ["LOGO_DEV_SECRET_KEY"]))["data"]


def search(query: str) -> list[dict]:
    """``[{name, domain, preview}]``. Raises OSError/ValueError/KeyError."""
    public = os.getenv("LOGO_DEV_PUBLIC_KEY", "")
    return [
        {
            "name": item["name"],
            "domain": item["domain"],
            "preview": (
                f"https://img.logo.dev/{urllib.parse.quote(item['domain'])}"
                f"?token={urllib.parse.quote(public)}&size=128&format=png"
            ),
        }
        for item in _api("search", q=query)
    ]


def best_domain(name: str, results: list[dict]) -> str | None:
    """The domain to use without asking: only an unambiguous name match."""
    wanted = normalize(name).replace(" ", "")
    if len(wanted) < 3:
        return None
    exact = [
        r["domain"]
        for r in results
        if r["domain"].split(".")[0].replace("-", "") == wanted
    ]
    italian = [d for d in exact if d.endswith(".it")]
    return (italian or exact or [None])[0]


def pick_color(colors: list[str]) -> str | None:
    """The most saturated color: that is what people recognise a brand by."""
    best, best_score = None, -1.0
    for value in colors:
        try:
            rgb = tuple(int(value[i : i + 2], 16) / 255 for i in (1, 3, 5))
        except ValueError:
            continue
        _, saturation, brightness = colorsys.rgb_to_hsv(*rgb)
        score = saturation * brightness
        if score > best_score:
            best, best_score = value.lower(), score
    return best


def dominant_color(raw: bytes) -> str | None:
    """Most common saturated color of an image, None for black and white."""
    try:
        image = Image.open(BytesIO(raw)).convert("RGBA")
    except (OSError, ValueError):
        return None
    image.thumbnail((64, 64))
    counts: dict[tuple[int, int, int], int] = {}
    pixels = cast("Iterable[tuple[int, int, int, int]]", image.get_flattened_data())
    for r, g, b, a in pixels:
        _, saturation, brightness = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
        if a > 200 and saturation > 0.35 and brightness > 0.25:
            key = (r >> 4, g >> 4, b >> 4)
            counts[key] = counts.get(key, 0) + 1
    if not counts:
        return None
    r, g, b = max(counts, key=counts.__getitem__)
    return f"#{r * 17:02x}{g * 17:02x}{b * 17:02x}"


def fetch(domain: str) -> tuple[bytes | None, str | None]:
    """``(logo bytes, color)`` of a brand. Raises OSError/ValueError/KeyError."""
    raw = bundled(domain)
    if raw:
        return raw, next(c for d, c in KNOWN.values() if d == domain)
    brand = _api("brands", domain=domain)
    color = pick_color([c["hex"] for c in brand.get("colors") or []])
    logo = None
    url = (brand.get("logo") or {}).get("url")
    if url:
        separator = "&" if "?" in url else "?"
        logo = _get(f"{url}{separator}format=png&size=256")
    return logo, color
