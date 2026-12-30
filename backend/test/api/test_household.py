"""Holders, Cloudflare Access sign in and nearby shops (household fork)."""

import io
import json
import shutil
import threading
import zipfile
from datetime import timedelta
from http.server import BaseHTTPRequestHandler, HTTPServer
from types import SimpleNamespace
from typing import cast

import jwt
import pytest
import pyzipper
import zxingcpp
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi import HTTPException, UploadFile
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw, ImageFont
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from backend.api import card_photo_api, duplicate_api, import_api, shop_api
from backend.app import app
from backend.config import Config
from backend.core import (
    brands,
    cf_access,
    importers,
    nearby,
    photo_store,
    photos,
    remote_image,
)
from backend.db.models import (
    BaseModel,
    CardModel,
    CardPhotoModel,
    CardShareModel,
    UserModel,
)
from backend.db.session import get_async_session
from backend.helpers.now import now
from backend.testing import sqlite_db

KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)


def _assertion(aud: str = "aud-tag", key=KEY) -> str:
    return jwt.encode(
        {
            "aud": [aud],
            "iss": "https://team.example",
            "email": "a@example.com",
            "exp": now() + timedelta(minutes=5),
        },
        key,
        algorithm="RS256",
    )


class _Jwks:
    def get_signing_key_from_jwt(self, _token):
        return type("K", (), {"key": KEY.public_key()})


@pytest.fixture(autouse=True)
def fake_bundled_logos(monkeypatch):
    """The tests must not depend on brand images being in the repository."""
    png = io.BytesIO()
    Image.new("RGB", (20, 20), "blue").save(png, format="PNG")
    listed = {domain for domain, _ in brands.KNOWN.values()}
    monkeypatch.setattr(
        brands, "bundled", lambda d: png.getvalue() if d in listed else None
    )


@pytest.mark.asyncio
async def test_household_flow(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("CF_ACCESS_TEAM_DOMAIN", "team.example")
    monkeypatch.setenv("CF_ACCESS_AUD", "aud-tag")
    monkeypatch.setattr(cf_access, "_jwk_client", lambda _team: _Jwks())
    monkeypatch.setattr(
        nearby,
        "fetch_shops",
        lambda lat, lon, radius: [
            {"names": ["Esselunga"], "lat": 45.001, "lon": 9.0},
            {"names": ["Coop"], "lat": 45.05, "lon": 9.0},
        ],
    )
    async with sqlite_db(tmp_path / "h.db") as maker:

        async def override():
            async with maker() as session:
                yield session

        app.dependency_overrides[get_async_session] = override
        client = TestClient(app)
        assert client.post("/api/token/cf").status_code == 401
        other = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        for bad in (_assertion(aud="x"), _assertion(key=other)):
            response = client.post(
                "/api/token/cf", headers={"Cf-Access-Jwt-Assertion": bad}
            )
            assert response.status_code == 401
        response = client.post(
            "/api/token/cf", headers={"Cf-Access-Jwt-Assertion": _assertion()}
        )
        assert response.status_code == 200, response.text
        auth = {"Authorization": f"Bearer {response.json()['access_token']}"}

        me = client.get("/api/user", headers=auth)
        assert me.status_code == 200, me.text

        holder = client.post("/api/holders", json={"name": " Anna "}, headers=auth)
        assert holder.json()["name"] == "Anna"
        holder_id = holder.json()["id"]
        card = {"code": "1", "code_type": "code128", "name": "Fidaty"}
        card |= {"description": "Carta Esselunga", "holder_id": holder_id}
        created = client.post("/api/cards", json=card, headers=auth).json()
        assert created["holder_id"] == holder_id
        assert (
            client.post(
                "/api/cards", json=card | {"holder_id": 999}, headers=auth
            ).status_code
            == 404
        )
        client.post(
            "/api/cards",
            json={"code": "2", "code_type": "code128", "name": "Coop"},
            headers=auth,
        )
        found = client.get("/api/nearby?lat=45&lon=9", headers=auth).json()
        assert [f["card_id"] for f in found] == [created["id"]]

        client.patch(
            f"/api/cards/{created['id']}",
            json={"notes": "=1+1"},
            headers=auth,
        )
        table = client.get("/api/export?format=csv", headers=auth)
        assert "attachment" in table.headers["content-disposition"]
        assert "Anna" in table.text and "'=1+1" in table.text
        data = client.get("/api/export", headers=auth).json()
        assert data["holders"] == ["Anna"]
        assert {c["name"] for c in data["cards"]} == {"Fidaty", "Coop"}

        assert client.delete(f"/api/holders/{holder_id}", headers=auth).is_success
        after = client.get(f"/api/cards/{created['id']}", headers=auth).json()
        assert after["holder_id"] is None


def test_access_sign_in_is_off_by_default(monkeypatch) -> None:
    monkeypatch.delenv("CF_ACCESS_AUD", raising=False)
    assert TestClient(app).post("/api/token/cf").status_code == 404


@pytest.mark.parametrize(
    ("card", "shop", "expected"),
    [
        ("Fìdaty Esselunga", "Esselunga", True),
        ("Coop soci", "Coop Lombardia", True),
        ("Tigota", "Tigotà", True),
        ("Carta OVS", "OVS", True),
        ("Farmacia Rossi", "Farmacia Bianchi", False),
        ("Carta club", "Club Market", False),
        ("Conad", "Condor", False),
    ],
)
def test_partial_match(card: str, shop: str, expected: bool) -> None:
    assert nearby.matches(card, [shop]) is expected


def test_brand_choice() -> None:
    results = [
        {"name": "Esselunga Jobs", "domain": "esselungajob.it"},
        {"name": "Esselunga", "domain": "esselunga.com"},
        {"name": "Esselunga", "domain": "esselunga.it"},
    ]
    assert brands.best_domain("Esselunga", results) == "esselunga.it"
    assert brands.best_domain("Carta mamma", results) is None
    lookalike = [{"name": "Carrefour", "domain": "carrefourexpresstown.it"}]
    assert brands.best_domain("Carrefour", lookalike) is None
    assert brands.known("Carta Fìdaty Esselunga")[0] == "esselunga.it"
    assert brands.known("Tigotà")[0] == "tigota.it"
    assert brands.known("Palestra Rossi") is None
    assert brands.shop_name("Tessera punti Panorama") == "panorama"
    assert brands.pick_color(["#ffffff", "#00205b", "#e10613"]) == "#e10613"


@pytest.mark.asyncio
async def test_quota_queue(tmp_path, monkeypatch) -> None:
    def out_of_quota(_):
        raise brands.Unavailable("402")

    monkeypatch.setenv("LOGO_DEV_SECRET_KEY", "test")
    monkeypatch.setattr(brands, "search", out_of_quota)
    monkeypatch.setattr(cf_access, "is_enabled", lambda: True)
    monkeypatch.setattr(cf_access, "verify", lambda t: "a@example.com")
    async with sqlite_db(tmp_path / "q.db") as maker:

        async def override():
            async with maker() as session:
                yield session

        app.dependency_overrides[get_async_session] = override
        client = TestClient(app)
        token = client.post(
            "/api/token/cf", headers={"Cf-Access-Jwt-Assertion": "x"}
        ).json()["access_token"]
        auth = {"Authorization": f"Bearer {token}"}
        card = client.post(
            "/api/cards",
            json={"name": "Queued", "code": "1", "code_type": "qrcode"},
            headers=auth,
        ).json()
        assert card["logo_pending"] is True
        status = client.get("/api/brands/status", headers=auth)
        assert status.json() == {"pending": 1}
        app.dependency_overrides.clear()


@pytest.mark.parametrize(
    ("card", "shop"),
    [
        ("Carreforur", "Carrefour Express"),
        ("Tigo", "Tigotà"),
        ("Media World", "MediaWorld"),
        ("Tessera MD", "MD"),
        ("Essel", "Esselunga"),
    ],
)
def test_loose_match(card: str, shop: str) -> None:
    assert nearby.matches(card, [shop])


@pytest.mark.asyncio
async def test_chosen_logo_applies_to_the_shop(tmp_path, monkeypatch) -> None:
    monkeypatch.delenv("LOGO_DEV_SECRET_KEY", raising=False)
    monkeypatch.setattr(Config, "LOGO_DIR", str(tmp_path / "logos"))
    monkeypatch.setattr(cf_access, "is_enabled", lambda: True)
    monkeypatch.setattr(cf_access, "verify", lambda t: "a@example.com")
    png = io.BytesIO()
    Image.new("RGB", (20, 20), "#ff0000").save(png, "PNG")
    async with sqlite_db(tmp_path / "s.db") as maker:

        async def override():
            async with maker() as session:
                yield session

        app.dependency_overrides[get_async_session] = override
        client = TestClient(app)
        token = client.post(
            "/api/token/cf", headers={"Cf-Access-Jwt-Assertion": "x"}
        ).json()["access_token"]
        auth = {"Authorization": f"Bearer {token}"}

        def add(name: str) -> dict:
            body = {"name": name, "code": "1", "code_type": "qrcode"}
            return client.post("/api/cards", json=body, headers=auth).json()

        first, _second = add("Carrefour"), add("Carrefour mamma")
        client.post(
            f"/api/cards/{first['id']}/logo",
            files={"file": ("a.png", png.getvalue(), "image/png")},
            headers=auth,
        )
        cards = client.get("/api/cards", headers=auth).json()
        assert [c["has_logo"] for c in cards] == [True, True]
        assert add("Carta Carrefour")["has_logo"] is True

        # The listed chains are there even without a card, and replaceable.
        shops = client.get("/api/shops", headers=auth).json()
        names = [s["name"] for s in shops]
        assert {"Carrefour", "Esselunga", "Tigotà"} <= set(names)
        assert len(names) == len(set(names))
        lidl = next(s for s in shops if s["name"] == "Lidl")
        card = add("Lidl")
        replaced = client.post(
            f"/api/shops/{lidl['id']}/logo",
            files={"file": ("b.png", png.getvalue(), "image/png")},
            headers=auth,
        ).json()
        assert replaced["version"] != lidl["version"]
        image = client.get(f"/api/shops/{lidl['id']}/logo", headers=auth)
        assert image.status_code == 200
        assert client.get(f"/api/cards/{card['id']}/logo", headers=auth).is_success
        app.dependency_overrides.clear()


@pytest.mark.parametrize(
    "branch", ["Carrefour Express", "Carrefour Market", "Ipercoop", "InCoop"]
)
def test_any_branch_of_a_chain(branch: str) -> None:
    card = "Carrefour" if branch.startswith("Carrefour") else "Coop"
    assert nearby.matches(card, [branch])


CATIMA = (
    "2\r\n\r\n_id\r\nSpesa\r\n\r\n"
    "_id,store,note,validfrom,expiry,balance,balancetype,cardid,barcodeid,"
    "barcodetype,barcodeencoding,headercolor,starstatus,lastused,archive\r\n"
    '1,Coop,"due righe\r\n\r\ncon vuoto",,,0,,123,456,QR_CODE,,0,1,0,0\r\n'
    "2,Palestra,,,,0,,abc,,,,-5317,0,0,0\r\n"
    "\r\ncardId,groupId\r\n1,Spesa\r\n"
)


def test_catima_formats() -> None:
    archive = io.BytesIO()
    with zipfile.ZipFile(archive, "w") as out:
        out.writestr("catima.csv", CATIMA)
        out.writestr("card_2_icon.png", b"png")
    coop, gym = importers.parse(archive.getvalue())
    assert (coop["code"], coop["code_type"], coop["is_favorite"]) == (
        "456",
        "qrcode",
        True,
    )
    assert "con vuoto" in coop["notes"] and "123" in coop["notes"]
    assert gym["code_type"] == "code128" and gym["logo"] == b"png"
    assert len(importers.parse(CATIMA.encode())) == 2
    with pytest.raises(importers.ImportFileError):
        importers.parse(b"hello")


@pytest.mark.asyncio
async def test_import_and_round_trip(tmp_path, monkeypatch) -> None:
    monkeypatch.delenv("LOGO_DEV_SECRET_KEY", raising=False)
    monkeypatch.setattr(Config, "LOGO_DIR", str(tmp_path / "logos"))
    monkeypatch.setattr(cf_access, "is_enabled", lambda: True)
    monkeypatch.setattr(cf_access, "verify", lambda t: "a@example.com")

    async def no_queue() -> None:
        return None

    monkeypatch.setattr(import_api, "retry_pending", no_queue)
    async with sqlite_db(tmp_path / "i.db") as maker:

        async def override():
            async with maker() as session:
                yield session

        app.dependency_overrides[get_async_session] = override
        client = TestClient(app)
        token = client.post(
            "/api/token/cf", headers={"Cf-Access-Jwt-Assertion": "x"}
        ).json()["access_token"]
        auth = {"Authorization": f"Bearer {token}"}

        def send(body: bytes):
            return client.post(
                "/api/import", files={"file": ("f", body)}, headers=auth
            ).json()

        assert send(CATIMA.encode()) == {"added": 2, "skipped": 0, "invalid": 0}
        assert send(CATIMA.encode()) == {"added": 0, "skipped": 2, "invalid": 0}
        table = (
            "name,code,code_type,holder,notes\nBrico,9,ean13,Anna,'=1+1\n,1,qrcode,,\n"
        )
        assert send(table.encode()) == {"added": 1, "skipped": 0, "invalid": 1}
        for kind in ("json", "csv"):
            exported = client.get(f"/api/export?format={kind}", headers=auth).content
            assert send(exported) == {"added": 0, "skipped": 3, "invalid": 0}
        brico = client.get("/api/cards", headers=auth).json()
        brico = next(c for c in brico if c["name"] == "Brico")
        assert brico["notes"] == "=1+1" and brico["holder_id"]
        app.dependency_overrides.clear()


def test_other_formats() -> None:
    base = "extracts/u/users/u/"
    archive = io.BytesIO()
    with pyzipper.AESZipFile(archive, "w", encryption=pyzipper.WZ_AES) as out:
        out.setpassword(b"pw")
        card = {
            "input_id": "4006381333931",
            "input_provider_reference": {
                "identifier": "/users/u/loyalty-card-custom-providers/p"
            },
        }
        out.writestr(base + "loyalty-cards/c/content.json", json.dumps(card))
        out.writestr(
            base + "loyalty-cards/c/notes/default/content.json", '{"content":"n"}'
        )
        out.writestr(
            base + "loyalty-card-custom-providers/p/content.json", '{"name":"Bar"}'
        )
    for wrong in (None, "no"):
        with pytest.raises(importers.PasswordNeeded):
            importers.parse(archive.getvalue(), wrong)
    (bar,) = importers.parse(archive.getvalue(), "pw")
    assert (bar["name"], bar["code_type"], bar["notes"]) == ("Bar", "ean13", "n")

    fidme = b"Retailer;Program;Added At;Reference;Firstname;Lastname\nObi;P;x;77;A;B\n"
    assert importers.parse(fidme)[0]["notes"] == "P\nA B"
    vault = b'[{"description":"Gym","code":"a1","codeType":"QR"}]'
    assert importers.parse(vault)[0]["code_type"] == "qrcode"


def test_klarna_export() -> None:
    text = (
        "Data connected to Klarna loyalty cards\n"
        "Loyalty card 2d697e9d-ea67-44d7-b639-000000000001\n"
        "Membership number 4006381333931\n"
        "Loyalty card\n1a1974da-8ddb-4341-87b0-000000000002\n"
        "Membership number\nA0454-77\n"
    )
    first, second = importers.klarna_text(text)
    assert (first["name"], first["code_type"]) == ("Klarna 1", "ean13")
    assert second["code"] == "A0454-77"
    with pytest.raises(importers.ImportFileError):
        importers.klarna_text("Invoice 2d697e9d-ea67-44d7-b639-000000000001 1234")
    with pytest.raises(importers.ImportFileError):
        importers.parse(b"%PDF-1.4 broken")


def test_photos(monkeypatch) -> None:
    monkeypatch.delenv("LOGO_DEV_SECRET_KEY", raising=False)
    for kind, code, drawing in (
        ("QRCode", "ABC-123", "qrcode"),
        ("PDF417", "PDF123456", "pdf417"),
        ("Aztec", "AZ99", "azteccode"),
        ("EAN13", "4006381333931", "ean13"),
        ("Code128", "C128-77", "code128"),
    ):
        barcode = zxingcpp.create_barcode(code, getattr(zxingcpp.BarcodeFormat, kind))
        picture = Image.fromarray(zxingcpp.write_barcode_to_image(barcode, scale=4))
        card = Image.new("RGB", (picture.width + 80, picture.height + 80), "white")
        card.paste(picture, (40, 40))
        assert photos.read_code(card) == (code, drawing), kind

    assert photos.find_shop([("CARREF0UR club", 80)], []) == ("Carrefour", True)
    assert photos.find_shop([("Carta Fedelta", 90), ("Da Mario", 40)], ["Da Mario"])[1]
    assert photos.find_shop([("Pizzeria Zeta", 40)], []) == ("Pizzeria Zeta", False)
    assert photos.find_shop([], []) == (None, False)

    if shutil.which("tesseract"):
        card = Image.new("RGB", (900, 500), "#c00000")
        ImageDraw.Draw(card).text(
            (80, 80), "ESSELUNGA", fill="white", font=ImageFont.load_default(120)
        )
        barcode = zxingcpp.create_barcode("2001234", zxingcpp.BarcodeFormat.Code128)
        picture = Image.fromarray(zxingcpp.write_barcode_to_image(barcode, scale=3))
        card.paste(picture.convert("RGB"), (80, 300))
        raw = io.BytesIO()
        card.save(raw, format="PNG")
        result = photos.analyze([raw.getvalue()], [])
        assert (result["code"], result["name"]) == ("2001234", "Esselunga")


def test_logo_link_stays_outside_the_local_network() -> None:
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"secret")

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        for url in (
            f"http://127.0.0.1:{server.server_port}/",
            f"http://localhost:{server.server_port}/",
        ):
            with pytest.raises(OSError):
                remote_image.fetch(url, 100)
    finally:
        server.shutdown()
    for url in ("file:///etc/hosts", "ftp://example.com/a.png"):
        with pytest.raises(ValueError):
            remote_image.fetch(url, 100)
    for address in ("10.0.0.1", "192.0.2.1", "100.64.0.1", "::1", "::ffff:127.0.0.1"):
        assert not remote_image.is_public(address)
    assert remote_image.is_public("93.184.216.34")


@pytest.mark.asyncio
async def test_logo_from_link(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(Config, "LOGO_DIR", str(tmp_path))
    png = io.BytesIO()
    Image.new("RGB", (20, 20), "red").save(png, format="PNG")
    monkeypatch.setattr(
        remote_image, "fetch", lambda url, limit: (png.getvalue(), "image/png")
    )
    response = await shop_api.get_logo_from_link(
        shop_api.LinkBody(url="example.com/a.png"), user=None
    )
    assert response.media_type == "image/webp" and response.body[:4] == b"RIFF"
    assert not list(tmp_path.iterdir())


def test_map_is_asked_only_when_leaving_the_area(monkeypatch) -> None:
    asked = []

    def answer(request, timeout):
        asked.append(request.data)
        return io.BytesIO(b'{"elements": []}')

    clock = [1000.0]
    monkeypatch.setattr(nearby.urllib.request, "urlopen", answer)
    monkeypatch.setattr(nearby.time, "time", lambda: clock[0])
    nearby._cache.clear()

    nearby.fetch_shops(45.8, 8.6, 1000)
    assert b"around%3A1500" in asked[0]
    nearby.fetch_shops(45.803, 8.6, 1000)  # about 330 m away
    nearby.fetch_shops(45.8, 8.6, 500)
    assert len(asked) == 1
    nearby.fetch_shops(45.808, 8.6, 1000)  # about 900 m away
    assert len(asked) == 2
    clock[0] += nearby.CACHE_TTL + 1
    nearby.fetch_shops(45.808, 8.6, 1000)
    assert len(asked) == 3 and len(nearby._cache) == 1
    nearby._cache.clear()


def test_card_saying_mall_matches_the_mall() -> None:
    mall = ["Centro Commerciale Le Torri"]
    assert nearby.matches("Rossi . Farmacia centro commerciale", mall)


def test_text_recognition_stops_at_the_deadline(monkeypatch) -> None:
    calls = []

    def run(*args, **kwargs):
        calls.append(kwargs["timeout"])
        raise photos.subprocess.TimeoutExpired("tesseract", kwargs["timeout"])

    monkeypatch.setattr(photos.shutil, "which", lambda name: name)
    monkeypatch.setattr(photos.subprocess, "run", run)
    image = Image.new("RGB", (100, 100))

    assert photos.read_lines(image, photos.time.monotonic() - 1) == []
    assert not calls
    assert photos.read_lines(image, photos.time.monotonic() + 60) == []
    assert calls == [photos.OCR_PASS_SECONDS] * 2


def test_short_noise_is_not_a_shop(monkeypatch) -> None:
    monkeypatch.setattr(brands, "is_enabled", lambda: True)
    monkeypatch.setattr(brands, "search", lambda name: pytest.fail("searched"))
    assert photos.find_shop([("mes", 40)], []) == (None, False)


@pytest.mark.asyncio
async def test_card_photos_are_kept_as_long_as_chosen(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(Config, "LOGO_DIR", str(tmp_path / "logos"))
    monkeypatch.delenv("PHOTO_DIR", raising=False)
    engine = create_async_engine("sqlite+aiosqlite://")
    async with engine.begin() as connection:
        await connection.run_sync(BaseModel.metadata.create_all)
    png = io.BytesIO()
    Image.new("RGB", (40, 30), "green").save(png, format="PNG")
    user = cast("UserModel", SimpleNamespace(id=1))

    def upload():
        return [UploadFile(io.BytesIO(png.getvalue()), filename="a.png")]

    async with AsyncSession(engine, expire_on_commit=False) as session:
        card = CardModel(user_id=1, name="Shop", code="1", code_type="code128")
        session.add(card)
        await session.commit()

        async def listed():
            return await card_photo_api.list_photos(card.id, session, user)

        await card_photo_api.add_photos(card.id, upload(), session, user)
        [photo] = await listed()
        assert photo["expires_at"] - photo["created_at"] == timedelta(days=30)
        stored = list((tmp_path / "photos").iterdir())
        assert len(stored) == 1

        later = photo_store.now() + timedelta(days=31)
        monkeypatch.setattr(photo_store, "now", lambda: later)
        keep = card_photo_api.KeepBody(days=-1)
        assert (await card_photo_api.put_settings(keep, session, user))["count"] == 1
        [photo] = await listed()
        assert photo["expires_at"] is None

        keep = card_photo_api.KeepBody(days=30)
        assert (await card_photo_api.put_settings(keep, session, user))["count"] == 0
        assert not list((tmp_path / "photos").iterdir())

        keep = card_photo_api.KeepBody(days=0)
        await card_photo_api.put_settings(keep, session, user)
        result = await card_photo_api.add_photos(card.id, upload(), session, user)
        assert result == {"stored": 0}

        with pytest.raises(HTTPException):
            stranger = cast("UserModel", SimpleNamespace(id=2))
            await card_photo_api.list_photos(card.id, session, stranger)
    await engine.dispose()


@pytest.mark.asyncio
async def test_duplicate_cards_are_found_and_merged(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(Config, "LOGO_DIR", str(tmp_path / "logos"))
    monkeypatch.delenv("PHOTO_DIR", raising=False)
    engine = create_async_engine("sqlite+aiosqlite://")
    async with engine.begin() as connection:
        await connection.run_sync(BaseModel.metadata.create_all)
    user = cast("UserModel", SimpleNamespace(id=1))

    def card(name: str, code: str, user_id: int = 1, **fields) -> CardModel:
        return CardModel(
            user_id=user_id, name=name, code=code, code_type="ean13", **fields
        )

    async with AsyncSession(engine, expire_on_commit=False) as session:
        kept = card("Coop", "0 123456 789012", is_favorite=True)
        twin = card("COOP", "123456789012", notes="punti", color="#ff0000")
        other = card("Esselunga", "555", holder_id=3)
        second = card("esse-lunga", "777")
        stranger = card("Coop", "123456789012", user_id=2)
        session.add_all([kept, twin, other, second, stranger])
        await session.commit()
        session.add_all(
            [
                CardShareModel(card_id=twin.id, owner_id=1, shared_with_user_id=2),
                CardPhotoModel(
                    card_id=twin.id,
                    user_id=1,
                    file_name="a.jpg",
                    created_at=photo_store.now(),
                ),
            ]
        )
        await session.commit()

        groups = await duplicate_api.find_duplicates(session, user)
        assert [(g["kind"], [c.id for c in g["cards"]]) for g in groups] == [
            ("code", [kept.id, twin.id]),
            ("name", [other.id, second.id]),
        ]

        names = [
            duplicate_api.NameBody(id=other.id, name="Esselunga 1"),
            duplicate_api.NameBody(id=second.id, name="Esselunga 2"),
        ]
        await duplicate_api.rename(duplicate_api.RenameBody(names=names), session, user)
        assert brands.shop_key(second.name) == brands.shop_key("Esselunga")
        groups = await duplicate_api.find_duplicates(session, user)
        assert [g["kind"] for g in groups] == ["code"]

        with pytest.raises(HTTPException):
            body = duplicate_api.MergeBody(keep_id=kept.id, remove_ids=[stranger.id])
            await duplicate_api.merge(body, session, user)

        body = duplicate_api.MergeBody(keep_id=kept.id, remove_ids=[twin.id])
        assert await duplicate_api.merge(body, session, user) == {"removed": 1}
        assert (kept.notes, kept.color, kept.name) == ("punti", "#ff0000", "Coop")
        assert await session.get(CardModel, twin.id) is None
        [share] = (await session.execute(select(CardShareModel))).scalars().all()
        [photo] = (await session.execute(select(CardPhotoModel))).scalars().all()
        assert (share.card_id, photo.card_id) == (kept.id, kept.id)
    await engine.dispose()
