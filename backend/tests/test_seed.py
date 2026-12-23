import re
from datetime import date, time
from pathlib import Path

import pytest
from sqlalchemy import func, select

from app import cli
from app.auth.models import AdminSession, AdminUser
from app.auth.security import ensure_admin
from app.catalog.models import Allergen, Category, Product, Tag
from app.hours.models import ExceptionSlot, ScheduleException, WeeklySlot
from app.media import storage
from app.seed import data, run
from app.seed.run import next_christmas_eve, reset_demo, seed_if_empty

CREDIT_FORMAT = re.compile(
    r"^.+, (CC0|CC BY(-SA)? \d\.\d|Domaine public), via Wikimedia Commons"
    r" \((recadrée, )?adaptée\)$"
)


def count(db, model):
    return db.scalar(select(func.count()).select_from(model))


def test_seed_if_empty_fills_an_empty_database(db):
    assert seed_if_empty(db) is True
    assert count(db, Product) == 20
    assert count(db, Category) == 4
    assert count(db, Tag) == 4
    featured = db.scalars(select(Product).where(Product.featured.is_(True))).all()
    assert len(featured) == 6
    products = db.scalars(select(Product)).all()
    assert all(p.photo_key and p.photo_credit for p in products)
    assert all(p.published for p in products)


def test_seed_is_idempotent(db):
    assert seed_if_empty(db) is True
    assert seed_if_empty(db) is False
    assert count(db, Product) == 20


def test_seed_does_nothing_when_a_product_exists(db):
    cat = Category(name="Pains", slug="pains")
    db.add(cat)
    db.flush()
    db.add(Product(name="Seul", slug="seul", price_cents=100, category_id=cat.id))
    db.commit()
    assert seed_if_empty(db) is False
    assert count(db, Product) == 1


def test_seed_never_overwrites_baker_data(db):
    from datetime import time

    db.add(WeeklySlot(weekday=2, opens=time(8, 0), closes=time(12, 0)))
    db.add(Category(name="Ma catégorie", slug="ma-categorie"))
    db.commit()
    assert seed_if_empty(db) is False
    assert count(db, Product) == 0
    assert count(db, Category) == 1
    assert count(db, WeeklySlot) == 1


def test_seeded_allergens_are_valid_codes(db):
    seed_if_empty(db)
    valid = set(db.scalars(select(Allergen.code)))
    assert len(valid) == 14
    for item in data.PRODUCTS:
        assert set(item["allergens"]) <= valid, item["name"]
    linked = {a.code for p in db.scalars(select(Product)) for a in p.allergens}
    assert linked <= valid


def test_catalogue_names_and_prices_from_the_brief(db):
    seed_if_empty(db)
    by_name = {p.name: p for p in db.scalars(select(Product))}
    assert by_name["Baguette tradition"].price_cents == 130
    assert by_name["Baguette tradition"].portion == "250 g"
    assert by_name["Croissant au beurre"].price_cents == 140
    assert by_name["Pain au chocolat"].price_cents == 150
    assert by_name["Paris-Brest"].price_cents == 480
    assert by_name["Paris-Brest"].portion == "pour 1 personne"
    assert by_name["Pain de seigle"].price_cents == 390
    assert by_name["Pain de seigle"].portion == "400 g"
    assert {"Flan pâtissier", "Tarte au sucre", "Craquelin"} <= set(by_name)
    cats = [c.name for c in db.scalars(select(Category).order_by(Category.position))]
    assert cats == ["Pains", "Viennoiseries", "Pâtisseries", "Salé"]
    tags = {t.name for t in db.scalars(select(Tag))}
    assert tags == {"Nouveau", "De saison", "Bio", "Fait maison"}


def test_ingredients_match_declared_allergens():
    rules = {
        "beurre": "lait",
        "crème": "lait",
        "lait": "lait",
        "farine de blé": "gluten",
        "farine de seigle": "gluten",
        "œuf": "oeufs",
        "praliné": "fruits_a_coque",
        "amande": "fruits_a_coque",
        "noisette": "fruits_a_coque",
        "sésame": "sesame",
        "moutarde": "moutarde",
        "soja": "soja",
        "anchois": "poissons",
    }
    for item in data.PRODUCTS:
        text = item["ingredients"].lower()
        for word, code in rules.items():
            if word in text:
                assert code in item["allergens"], f"{item['name']} : {word} sans {code}"


def test_photo_files_credits_and_sources():
    credits = set()
    for item in data.PRODUCTS:
        path = Path(run.PHOTOS_DIR) / item["photo"]
        assert path.is_file(), path
        assert path.stat().st_size < 500 * 1024, path
        assert CREDIT_FORMAT.match(item["credit"]), item["credit"]
        assert item["source_url"].startswith("https://commons.wikimedia.org/wiki/File:")
        credits.add(item["photo"])
    assert len(credits) == 20


def test_weekly_hours_and_christmas_eve_exception(db):
    seed_if_empty(db, today=date(2026, 12, 21))
    slots = {}
    for s in db.scalars(select(WeeklySlot).order_by(WeeklySlot.weekday, WeeklySlot.opens)):
        slots.setdefault(s.weekday, []).append((s.opens, s.closes))
    assert 0 not in slots
    for day in range(1, 6):
        assert slots[day] == [(time(7, 0), time(13, 0)), (time(15, 30), time(19, 30))]
    assert slots[6] == [(time(7, 0), time(12, 30))]
    exc = db.scalars(select(ScheduleException)).all()
    assert len(exc) == 1
    assert exc[0].start_date == exc[0].end_date == date(2026, 12, 24)
    assert exc[0].label == "Réveillon"
    assert exc[0].closed is False
    es = db.scalars(select(ExceptionSlot)).all()
    assert [(e.opens, e.closes) for e in es] == [(time(7, 0), time(16, 0))]


@pytest.mark.parametrize(
    ("today", "expected"),
    [
        (date(2026, 12, 21), date(2026, 12, 24)),
        (date(2026, 12, 24), date(2026, 12, 24)),
        (date(2026, 12, 25), date(2027, 12, 24)),
        (date(2027, 3, 1), date(2027, 12, 24)),
    ],
)
def test_next_christmas_eve(today, expected):
    assert next_christmas_eve(today) == expected


def test_reset_demo_restores_edited_product(db):
    seed_if_empty(db)
    p = db.scalar(select(Product).where(Product.name == "Baguette tradition"))
    p.name = "Modifiée"
    p.price_cents = 999
    db.commit()
    reset_demo(db)
    db.expire_all()
    assert count(db, Product) == 20
    restored = db.scalar(select(Product).where(Product.name == "Baguette tradition"))
    assert restored is not None and restored.price_cents == 130
    assert db.scalar(select(Product).where(Product.name == "Modifiée")) is None


def test_reset_demo_replaces_media_files(db, media_dir):
    seed_if_empty(db)
    before = {p.name for p in (media_dir / "products").iterdir()}
    assert len(before) == 60  # 20 photos x 3 widths
    reset_demo(db)
    after = {p.name for p in (media_dir / "products").iterdir()}
    assert len(after) == 60
    assert before.isdisjoint(after)


def test_reset_demo_keeps_admin_and_allergens(db):
    user = ensure_admin(db, "boulanger@aupaindedunkerque.example", "mot-de-passe-solide")
    db.add(AdminSession(user_id=user.id, token_hash="x" * 64, expires_at=_future()))
    db.commit()
    seed_if_empty(db)
    reset_demo(db)
    assert count(db, AdminUser) == 1
    assert count(db, AdminSession) == 1
    assert count(db, Allergen) == 14


def _future():
    from datetime import datetime, timedelta

    from app.timeutil import PARIS

    return datetime.now(PARIS) + timedelta(days=1)


def test_failure_midway_leaves_no_half_filled_database(db, media_dir, monkeypatch):
    real = storage.save_photo
    calls = {"n": 0}

    def flaky(raw):
        calls["n"] += 1
        if calls["n"] == 8:
            raise storage.InvalidImageError
        return real(raw)

    monkeypatch.setattr(run, "save_photo", flaky)
    with pytest.raises(storage.InvalidImageError):
        seed_if_empty(db)
    db.rollback()
    assert count(db, Product) == 0
    assert count(db, Category) == 0
    assert count(db, WeeklySlot) == 0
    products = media_dir / "products"
    assert not products.exists() or not list(products.iterdir())


def test_failed_reset_keeps_previous_demo(db, media_dir, monkeypatch):
    seed_if_empty(db)
    files = {p.name for p in (media_dir / "products").iterdir()}
    real = storage.save_photo
    calls = {"n": 0}

    def flaky(raw):
        calls["n"] += 1
        if calls["n"] == 5:
            raise storage.InvalidImageError
        return real(raw)

    monkeypatch.setattr(run, "save_photo", flaky)
    with pytest.raises(storage.InvalidImageError):
        reset_demo(db)
    db.rollback()
    assert count(db, Product) == 20
    assert {p.name for p in (media_dir / "products").iterdir()} == files


def test_credits_endpoint(client, db):
    assert client.get("/api/credits").json() == []
    seed_if_empty(db)
    r = client.get("/api/credits")
    assert r.status_code == 200
    credits = r.json()
    assert len(credits) >= 10
    assert credits == sorted(set(credits))
    assert all(CREDIT_FORMAT.match(c) for c in credits)


def test_credits_ignore_unpublished_and_photoless_products(client, db):
    cat = Category(name="Pains", slug="pains")
    db.add(cat)
    db.flush()
    db.add_all(
        [
            Product(name="A", slug="a", price_cents=100, category_id=cat.id,
                    photo_key="k1", photo_credit="Zoé, CC0, via X"),
            Product(name="B", slug="b", price_cents=100, category_id=cat.id,
                    photo_key="k2", photo_credit="Zoé, CC0, via X"),
            Product(name="C", slug="c", price_cents=100, category_id=cat.id,
                    photo_key="k3", photo_credit="Caché", published=False),
            Product(name="D", slug="d", price_cents=100, category_id=cat.id),
        ]
    )
    db.commit()
    assert client.get("/api/products").status_code == 200
    assert client.get("/api/credits").json() == ["Zoé, CC0, via X"]


def test_cli_seed_and_reset(db, monkeypatch, capsys):
    class _Ctx:
        def __enter__(self):
            return db

        def __exit__(self, *exc):
            return False

    monkeypatch.setattr(cli, "SessionLocal", lambda: _Ctx())
    assert cli.main(["seed"]) == 0
    assert count(db, Product) == 20
    assert cli.main(["seed"]) == 0
    assert "déjà" in capsys.readouterr().out
    p = db.scalar(select(Product).where(Product.name == "Croissant au beurre"))
    p.price_cents = 1
    db.commit()
    assert cli.main(["reset-demo"]) == 0
    db.expire_all()
    croissant = db.scalar(select(Product).where(Product.name == "Croissant au beurre"))
    assert croissant.price_cents == 140
