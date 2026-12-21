from datetime import date

import pytest
from sqlalchemy import event, select

from app.catalog.models import Allergen, Category, Product, Tag
from app.catalog.service import get_today


@pytest.fixture
def cats(db):
    pains = Category(name="Pains", slug="pains", position=2)
    viennoiseries = Category(name="Viennoiseries", slug="viennoiseries", position=1)
    db.add_all([pains, viennoiseries])
    db.flush()
    return {"pains": pains, "viennoiseries": viennoiseries}


@pytest.fixture
def tags(db):
    t = {n: Tag(name=n.capitalize(), slug=n) for n in ("bio", "vegan", "levain")}
    db.add_all(t.values())
    db.flush()
    return t


def allergen(db, code):
    return db.scalar(select(Allergen).where(Allergen.code == code))


def make(db, cat, slug, **kw):
    p = Product(
        name=kw.pop("name", slug.capitalize()),
        slug=slug,
        price_cents=kw.pop("price_cents", 130),
        category_id=cat.id,
        **kw,
    )
    db.add(p)
    db.flush()
    return p


def slugs(r):
    assert r.status_code == 200, r.text
    return [p["slug"] for p in r.json()]


def set_today(client, d):
    client.app.dependency_overrides[get_today] = lambda: d


def test_reference_lists(client, db, cats, tags):
    r = client.get("/api/categories")
    assert [c["slug"] for c in r.json()] == ["viennoiseries", "pains"]
    assert set(r.json()[0]) >= {"id", "slug", "name"}
    assert [t["slug"] for t in client.get("/api/tags").json()] == ["bio", "levain", "vegan"]
    codes = [a["code"] for a in client.get("/api/allergens").json()]
    assert codes[0] == "gluten" and "lait" in codes


def test_list_shape_and_order(client, db, cats, tags):
    a = make(db, cats["pains"], "baguette", position=1, photo_key="baguette",
             photo_credit="Photo Test", portion="250 g", featured=True)
    a.tags = [tags["bio"]]
    a.allergens = [allergen(db, "gluten")]
    make(db, cats["pains"], "campagne", position=0)
    make(db, cats["viennoiseries"], "croissant", position=5)
    db.commit()
    r = client.get("/api/products")
    assert slugs(r) == ["croissant", "campagne", "baguette"]
    b = r.json()[2]
    assert b["category"] == {"slug": "pains", "name": "Pains"}
    assert b["tags"] == [{"slug": "bio", "name": "Bio"}]
    assert b["allergens"] == [{"code": "gluten", "name": "Gluten"}]
    assert b["photo"] == {
        "s480": "/media/products/baguette-480.webp",
        "s960": "/media/products/baguette-960.webp",
        "s1600": "/media/products/baguette-1600.webp",
        "credit": "Photo Test",
    }
    assert b["price_cents"] == 130 and b["portion"] == "250 g"
    assert b["featured"] is True and b["sold_out"] is False
    assert r.json()[0]["photo"] is None
    assert "description" not in b


def test_filter_category(client, db, cats):
    make(db, cats["pains"], "baguette")
    make(db, cats["viennoiseries"], "croissant")
    db.commit()
    assert slugs(client.get("/api/products?category=pains")) == ["baguette"]


def test_filter_tags_all_required(client, db, cats, tags):
    a = make(db, cats["pains"], "a")
    a.tags = [tags["bio"], tags["vegan"]]
    b = make(db, cats["pains"], "b")
    b.tags = [tags["bio"]]
    db.commit()
    assert sorted(slugs(client.get("/api/products?tag=bio"))) == ["a", "b"]
    assert slugs(client.get("/api/products?tag=bio&tag=vegan")) == ["a"]


def test_filter_without_allergens(client, db, cats):
    a = make(db, cats["pains"], "a", position=0)
    a.allergens = [allergen(db, "gluten")]
    b = make(db, cats["pains"], "b", position=1)
    b.allergens = [allergen(db, "lait")]
    make(db, cats["pains"], "c", position=2)
    d = make(db, cats["pains"], "d", position=3)
    d.allergens = [allergen(db, "gluten"), allergen(db, "lait")]
    db.commit()
    assert slugs(client.get("/api/products?without=gluten")) == ["b", "c"]
    assert slugs(client.get("/api/products?without=gluten&without=lait")) == ["c"]


@pytest.mark.parametrize(
    "qs,val",
    [("category=nope", "nope"), ("tag=nope", "nope"), ("without=nope", "nope")],
)
def test_unknown_filter_is_422(client, db, cats, qs, val):
    r = client.get(f"/api/products?{qs}")
    assert r.status_code == 422
    assert r.json() == {"detail": f"Filtre inconnu : {val}"}


def test_unpublished_hidden(client, db, cats):
    make(db, cats["pains"], "visible")
    make(db, cats["pains"], "cache", published=False)
    db.commit()
    assert slugs(client.get("/api/products")) == ["visible"]
    assert client.get("/api/products/visible").status_code == 200
    r = client.get("/api/products/cache")
    assert r.status_code == 404
    assert r.json() == {"detail": "Produit introuvable"}
    assert client.get("/api/products/absent").status_code == 404


def test_detail_has_description_and_ingredients(client, db, cats):
    make(db, cats["pains"], "baguette", description="Croustillante", ingredients="Farine, eau")
    db.commit()
    j = client.get("/api/products/baguette").json()
    assert j["description"] == "Croustillante"
    assert j["ingredients"] == "Farine, eau"
    assert j["slug"] == "baguette" and j["category"]["slug"] == "pains"


def test_showcase_ordering(client, db, cats):
    set_today(client, date(2026, 12, 18))
    make(db, cats["pains"], "s2", featured=True, position=2)
    make(db, cats["pains"], "s1", featured=True, position=1)
    make(db, cats["pains"], "out", featured=True, position=0, sold_out_on=date(2026, 12, 18))
    make(db, cats["pains"], "plain", featured=False)
    make(db, cats["pains"], "hidden", featured=True, published=False)
    db.commit()
    r = client.get("/api/showcase")
    assert slugs(r) == ["s1", "s2", "out"]
    assert [p["sold_out"] for p in r.json()] == [False, False, True]


def test_sold_out_yesterday_is_available_today(client, db, cats):
    make(db, cats["pains"], "baguette", sold_out_on=date(2026, 12, 17))
    db.commit()
    set_today(client, date(2026, 12, 18))
    assert client.get("/api/products").json()[0]["sold_out"] is False
    assert client.get("/api/products/baguette").json()["sold_out"] is False
    set_today(client, date(2026, 12, 17))
    assert client.get("/api/products/baguette").json()["sold_out"] is True


def test_list_query_count_is_constant(client, db, engine, cats, tags):
    def populate(n, start):
        for i in range(start, start + n):
            p = make(db, cats["pains"], f"p{i}")
            p.tags = [tags["bio"], tags["vegan"]]
            p.allergens = [allergen(db, "gluten"), allergen(db, "lait")]
        db.commit()
        db.expire_all()

    def count():
        n = []
        def hook(*a, **k):
            n.append(1)
        event.listen(engine, "before_cursor_execute", hook)
        try:
            assert client.get("/api/products").status_code == 200
        finally:
            event.remove(engine, "before_cursor_execute", hook)
        return len(n)

    populate(2, 0)
    few = count()
    populate(10, 2)
    many = count()
    assert few == many
