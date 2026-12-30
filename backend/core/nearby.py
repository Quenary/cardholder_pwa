"""Find which cards belong to shops around a position (OpenStreetMap data)."""

import json
import logging
import math
import os
import re
import time
import unicodedata
import urllib.parse
import urllib.request
from difflib import SequenceMatcher

logger = logging.getLogger(__name__)

DEFAULT_URLS = (
    "https://overpass-api.de/api/interpreter,"
    "https://maps.mail.ru/osm/tools/overpass/api/interpreter,"
    "https://overpass.private.coffee/api/interpreter"
)
RADIUS_M = 1000
# One map request covers more than asked, so that moving a little reuses it.
MARGIN_M = 500
# The last areas looked up: in memory only, forgotten after CACHE_TTL. Just
# enough not to ask the map again every time, not a record of where one went.
CACHE_TTL = 2 * 3600
CACHE_AREAS = 8
# (time, latitude, longitude, radius covered, shops)
_cache: list[tuple[float, float, float, int, list[dict]]] = []

# Words that say what a place is, not which chain it belongs to.
GENERIC = frozenset(
    """bar caffe cafe market supermercato supermarket farmacia shop store negozio
    carta card club fidelity fedelta punti tessera the della delle dei del di il la
    lo le gli un una and per con centro center italia city express punto casa
    ristorante pizzeria gelateria""".split()
)


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKD", text or "")
    text = "".join(c for c in text if not unicodedata.combining(c)).lower()
    return " ".join(re.findall(r"[a-z0-9]+", text))


def _significant(words: list[str]) -> list[str]:
    return [w for w in words if len(w) >= 3 and w not in GENERIC]


def _alike(a: str, b: str) -> bool:
    if a == b:
        return True
    short = min(len(a), len(b))
    # "Tigo" / "Tigotà", "Essel" / "Esselunga", "world" / "mediaworld"
    if short >= 4 and (a in b or b in a):
        return True
    # Typos: "Carreforur" / "Carrefour"
    return short >= 5 and SequenceMatcher(None, a, b).ratio() >= 0.8


def matches(card_text: str, shop_names: list[str]) -> bool:
    """Loose match between everything written on a card and a shop's names.

    On purpose generous: showing a shop that is not the right one costs a
    glance, missing the right one defeats the feature.
    """
    card = normalize(card_text)
    card_words = _significant(card.split())
    for raw in shop_names:
        shop = normalize(raw)
        if not shop:
            continue
        # Whole shop name written on the card ("Coop", "OVS", "MD").
        if len(shop) >= 2 and shop not in GENERIC and f" {shop} " in f" {card} ":
            return True
        words = _significant(shop.split())
        # "Media World" / "MediaWorld"
        joined = "".join(words)
        if len(joined) >= 5 and joined in card.replace(" ", ""):
            return True
        if any(_alike(word, other) for word in words for other in card_words):
            return True
    return False


def distance_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = (
        math.sin((p2 - p1) / 2) ** 2
        + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2
    )
    return 12_742_000 * math.asin(math.sqrt(a))


def _query(lat: float, lon: float, radius: int) -> str:
    around = f"(around:{radius},{lat},{lon})"
    return (
        "[out:json][timeout:20];("
        f'nwr["shop"]{around};'
        f'nwr["amenity"~"^(fuel|pharmacy|cafe|bar|restaurant|fast_food|cinema|ice_cream)$"]{around};'
        f'nwr["leisure"="fitness_centre"]{around};'
        ");out center tags 15000;"
    )


def parse_elements(elements: list[dict]) -> list[dict]:
    shops = []
    for el in elements:
        tags = el.get("tags") or {}
        names = [tags[k] for k in ("brand", "name", "operator") if tags.get(k)]
        point = el.get("center") or el
        if names and "lat" in point and "lon" in point:
            shops.append({"names": names, "lat": point["lat"], "lon": point["lon"]})
    return shops


def fetch_shops(lat: float, lon: float, radius: int = RADIUS_M) -> list[dict]:
    """Shops covering ``radius`` around a position.

    Raises OSError when no server answers.
    """
    now = time.time()
    _cache[:] = [area for area in _cache if now - area[0] < CACHE_TTL]
    for _, c_lat, c_lon, covered, shops in _cache:
        if distance_m(lat, lon, c_lat, c_lon) + radius <= covered:
            return shops
    # Rounded to about 100 m: the margin more than makes up for it.
    key = (round(lat, 3), round(lon, 3), radius + MARGIN_M)
    data = urllib.parse.urlencode({"data": _query(*key)}).encode()
    error: Exception = OSError("no Overpass server configured")
    for url in (os.getenv("OVERPASS_URLS") or DEFAULT_URLS).split(","):
        try:
            request = urllib.request.Request(
                url.strip(), data, {"User-Agent": "family-cardholder/1.0"}
            )
            with urllib.request.urlopen(request, timeout=12) as response:
                payload = json.load(response)
            # A server that timed out answers 200 with a remark and no data.
            if payload.get("remark") and not payload.get("elements"):
                raise OSError(payload["remark"])
            shops = parse_elements(payload["elements"])
            _cache.append((now, *key, shops))
            del _cache[:-CACHE_AREAS]
            return shops
        except (OSError, ValueError, KeyError) as exc:
            logger.warning("Overpass %s failed: %s", url, exc)
            error = exc
    raise OSError(str(error))


def nearby_cards(
    cards: list[tuple[int, str]],
    shops: list[dict],
    lat: float,
    lon: float,
    radius: int = RADIUS_M,
) -> list[dict]:
    """``[{card_id, shop, distance}]`` for cards with a shop in range, closest first."""
    ranked = sorted(
        ((distance_m(lat, lon, s["lat"], s["lon"]), s) for s in shops),
        key=lambda pair: pair[0],
    )
    found = []
    for card_id, text in cards:
        for dist, shop in ranked:
            if dist > radius:
                break
            if matches(text, shop["names"]):
                found.append(
                    {
                        "card_id": card_id,
                        "shop": shop["names"][0],
                        "distance": round(dist),
                    }
                )
                break
    return sorted(found, key=lambda item: item["distance"])
