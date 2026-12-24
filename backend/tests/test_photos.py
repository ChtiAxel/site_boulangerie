import io

import pytest
from PIL import Image
from sqlalchemy import select

from app.auth.security import ensure_admin
from app.catalog.models import Category, Product
from app.media import storage

MSG_415 = "Format accepté : JPEG, PNG ou WebP"
MSG_413 = "Image trop lourde (5 Mo maximum)"
EMAIL = "boulanger@aupaindedunkerque.example"
PASSWORD = "mot-de-passe-solide"


@pytest.fixture
def admin_client(client, db):
    ensure_admin(db, EMAIL, PASSWORD)
    r = client.post("/api/auth/login", json={"email": EMAIL, "password": PASSWORD})
    assert r.status_code == 204
    return client


def body(cat):
    return {
        "name": "Baguette",
        "description": "",
        "price_cents": 130,
        "portion": "",
        "ingredients": "",
        "category_id": cat.id,
        "tag_ids": [],
        "allergen_codes": [],
        "featured": False,
        "published": True,
    }


def img_bytes(w, h, fmt="PNG", color="red"):
    buf = io.BytesIO()
    Image.new("RGB", (w, h), color).save(buf, format=fmt)
    return buf.getvalue()


@pytest.fixture
def cat(db):
    c = Category(name="Pains", slug="pains", position=1)
    db.add(c)
    db.flush()
    return c


@pytest.fixture
def product(admin_client, cat):
    r = admin_client.post("/api/admin/products", json=body(cat))
    assert r.status_code == 201, r.text
    return r.json()


def upload(c, pid, data, name="photo.png", ctype="image/png", **form):
    return c.post(
        f"/api/admin/products/{pid}/photo",
        files={"file": (name, data, ctype)},
        data=form,
    )


def files(media_dir):
    d = media_dir / "products"
    return sorted(p.name for p in d.iterdir()) if d.exists() else []


def key_of(r):
    return r.json()["photo"]["s480"].split("/")[-1].removesuffix("-480.webp")


def test_valid_png_writes_three_widths(admin_client, product, media_dir):
    r = upload(admin_client, product["id"], img_bytes(2000, 1500), credit="Unsplash")
    assert r.status_code == 200, r.text
    key = key_of(r)
    assert r.json()["photo"]["credit"] == "Unsplash"
    assert r.json()["photo"]["s1600"] == f"/media/products/{key}-1600.webp"
    for w in (480, 960, 1600):
        with Image.open(media_dir / "products" / f"{key}-{w}.webp") as im:
            assert im.format == "WEBP"
            assert im.width == w
    assert len(files(media_dir)) == 3


def test_media_served_statically(admin_client, product):
    r = upload(admin_client, product["id"], img_bytes(2000, 1500))
    url = r.json()["photo"]["s480"]
    got = admin_client.get(url)
    assert got.status_code == 200
    assert got.headers["content-type"] == "image/webp"


def test_small_image_never_upscaled(admin_client, product, media_dir):
    r = upload(admin_client, product["id"], img_bytes(300, 200))
    assert r.status_code == 200
    names = files(media_dir)
    assert len(names) == 3
    for n in names:
        with Image.open(media_dir / "products" / n) as im:
            assert im.width <= 300


def test_text_renamed_jpg_is_415_and_keeps_old(admin_client, product, media_dir):
    ok = upload(admin_client, product["id"], img_bytes(800, 600), credit="Ancien")
    before = files(media_dir)
    r = upload(admin_client, product["id"], b"just text", name="photo.jpg", ctype="image/jpeg")
    assert r.status_code == 415
    assert r.json() == {"detail": MSG_415}
    assert files(media_dir) == before
    again = admin_client.get("/api/admin/products").json()[0]["photo"]
    assert again == ok.json()["photo"]


def test_gif_is_415(admin_client, product, media_dir):
    r = upload(admin_client, product["id"], img_bytes(100, 100, "GIF"), "a.gif", "image/gif")
    assert r.status_code == 415
    assert r.json() == {"detail": MSG_415}
    assert files(media_dir) == []


def test_truncated_image_is_415(admin_client, product, media_dir):
    data = img_bytes(1200, 900, "PNG")
    r = upload(admin_client, product["id"], data[: len(data) // 2])
    assert r.status_code == 415
    assert files(media_dir) == []


def test_pixel_bomb_is_415(admin_client, product, media_dir, monkeypatch):
    monkeypatch.setattr(storage, "MAX_PIXELS", 1000)
    r = upload(admin_client, product["id"], img_bytes(100, 100))
    assert r.status_code == 415
    assert files(media_dir) == []


def test_too_large_is_413(admin_client, product, media_dir):
    r = upload(admin_client, product["id"], b"\0" * (6 * 1024 * 1024))
    assert r.status_code == 413
    assert r.json() == {"detail": MSG_413}
    assert files(media_dir) == []


def test_exactly_5mb_is_not_413(admin_client, product):
    r = upload(admin_client, product["id"], b"\0" * (5 * 1024 * 1024))
    assert r.status_code == 415


def test_replace_deletes_old_files_and_credit(admin_client, product, media_dir):
    first = upload(admin_client, product["id"], img_bytes(2000, 1500), credit="Ancien")
    old = key_of(first)
    second = upload(admin_client, product["id"], img_bytes(1000, 700))
    assert second.status_code == 200
    new = key_of(second)
    assert new != old
    assert second.json()["photo"]["credit"] is None
    assert files(media_dir) == sorted(f"{new}-{w}.webp" for w in (480, 960, 1600))


def test_delete_product_deletes_files(admin_client, product, media_dir):
    upload(admin_client, product["id"], img_bytes(800, 600))
    assert len(files(media_dir)) == 3
    assert admin_client.delete(f"/api/admin/products/{product['id']}").status_code == 204
    assert files(media_dir) == []


def test_unknown_product_404(admin_client):
    r = upload(admin_client, 9999, img_bytes(100, 100))
    assert r.status_code == 404


def test_requires_admin(client):
    r = client.post(
        "/api/admin/products/1/photo", files={"file": ("a.png", img_bytes(10, 10), "image/png")}
    )
    assert r.status_code == 401


def test_delete_photo_ignores_missing(media_dir):
    storage.delete_photo("nope")


def test_exif_rotation_applied(admin_client, product, media_dir):
    im = Image.new("RGB", (400, 200), "blue")
    exif = Image.Exif()
    exif[0x0112] = 6  # rotate 90 CW on display
    buf = io.BytesIO()
    im.save(buf, format="JPEG", exif=exif)
    r = upload(admin_client, product["id"], buf.getvalue(), "a.jpg", "image/jpeg")
    assert r.status_code == 200
    key = key_of(r)
    with Image.open(media_dir / "products" / f"{key}-480.webp") as out:
        assert out.height > out.width


def test_key_stored_on_product(admin_client, product, db):
    r = upload(admin_client, product["id"], img_bytes(500, 500))
    p = db.scalar(select(Product))
    assert p.photo_key == key_of(r)


def test_mpo_phone_jpeg_is_accepted(admin_client, product, media_dir):
    buf = io.BytesIO()
    Image.new("RGB", (1200, 900), "red").save(
        buf, format="MPO", save_all=True, append_images=[Image.new("RGB", (1200, 900), "blue")]
    )
    r = upload(admin_client, product["id"], buf.getvalue(), name="photo.jpg", ctype="image/jpeg")
    assert r.status_code == 200, r.text
    names = files(media_dir)
    assert len(names) == 3
    assert all(n.endswith(".webp") for n in names)
