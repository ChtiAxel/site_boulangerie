from datetime import date

import pytest
from sqlalchemy import select

from app.auth.security import ensure_admin
from app.catalog.models import Category, Product, ProductTag, Tag
from app.catalog.service import get_today

EMAIL = "boulanger@aupaindedunkerque.example"
PASSWORD = "mot-de-passe-solide"


@pytest.fixture
def admin_client(client, db):
    ensure_admin(db, EMAIL, PASSWORD)
    r = client.post("/api/auth/login", json={"email": EMAIL, "password": PASSWORD})
    assert r.status_code == 204
    return client


@pytest.fixture
def cat(db):
    c = Category(name="Pains", slug="pains", position=1)
    db.add(c)
    db.flush()
    return c


@pytest.fixture
def cat2(db):
    c = Category(name="Viennoiseries", slug="viennoiseries", position=2)
    db.add(c)
    db.flush()
    return c


def body(cat, **over):
    b = {
        "name": "Baguette",
        "description": "Croustillante",
        "price_cents": 130,
        "portion": "1 pièce",
        "ingredients": "Farine, eau, sel",
        "category_id": cat.id,
        "tag_ids": [],
        "allergen_codes": [],
        "featured": False,
        "published": True,
    }
    b.update(over)
    return b


def create(c, cat, **over):
    r = c.post("/api/admin/products", json=body(cat, **over))
    assert r.status_code == 201, r.text
    return r.json()


def test_create_and_list_admin(admin_client, cat, db):
    t = Tag(name="Bio", slug="bio")
    db.add(t)
    db.flush()
    p = create(admin_client, cat, tag_ids=[t.id], allergen_codes=["gluten"], published=False)
    assert p["slug"] == "baguette"
    assert p["published"] is False
    assert p["position"] == 0
    assert p["category"] == {"slug": "pains", "name": "Pains"}
    assert [x["slug"] for x in p["tags"]] == ["bio"]
    assert [a["code"] for a in p["allergens"]] == ["gluten"]
    assert p["sold_out"] is False
    listing = admin_client.get("/api/admin/products").json()
    assert [x["id"] for x in listing] == [p["id"]]
    assert listing[0]["published"] is False
    # unpublished stays hidden from the public API
    assert admin_client.get("/api/products").json() == []


def test_slug_collision(admin_client, cat):
    a = create(admin_client, cat)
    b = create(admin_client, cat)
    c = create(admin_client, cat)
    assert [a["slug"], b["slug"], c["slug"]] == ["baguette", "baguette-2", "baguette-3"]
    assert [a["position"], b["position"], c["position"]] == [0, 1, 2]


def test_slug_ascii_and_non_ascii_name(admin_client, cat):
    assert create(admin_client, cat, name="Pain Complet à l'Épeautre")["slug"] == (
        "pain-complet-a-l-epeautre"
    )
    s1 = create(admin_client, cat, name="🥖🥖")["slug"]
    s2 = create(admin_client, cat, name="🥖")["slug"]
    assert s1 and s2 and s1 != s2


def test_empty_name_is_422(admin_client, cat):
    r = admin_client.post("/api/admin/products", json=body(cat, name="   "))
    assert r.status_code == 422
    assert isinstance(r.json()["detail"], str)


@pytest.mark.parametrize(
    "over", [{"price_cents": 0}, {"price_cents": -5}, {"portion": "x" * 61}]
)
def test_invalid_product_fields(admin_client, cat, over):
    r = admin_client.post("/api/admin/products", json=body(cat, **over))
    assert r.status_code == 422
    assert isinstance(r.json()["detail"], str)


def test_unknown_references_are_422(admin_client, cat):
    for over in (
        {"category_id": 9999},
        {"tag_ids": [9999]},
        {"allergen_codes": ["inconnu"]},
    ):
        r = admin_client.post("/api/admin/products", json=body(cat, **over))
        assert r.status_code == 422, over
        assert isinstance(r.json()["detail"], str)
    assert admin_client.get("/api/admin/products").json() == []


def test_allergens_sorted_by_position(admin_client, cat):
    p = create(admin_client, cat, allergen_codes=["lait", "sesame", "gluten", "oeufs"])
    codes = [a["code"] for a in p["allergens"]]
    assert codes == ["gluten", "oeufs", "lait", "sesame"]
    pub = admin_client.get(f"/api/products/{p['slug']}").json()
    assert [a["code"] for a in pub["allergens"]] == codes


def test_update_keeps_slug_and_replaces_links(admin_client, cat, db):
    t1 = Tag(name="Bio", slug="bio")
    t2 = Tag(name="Vegan", slug="vegan")
    db.add_all([t1, t2])
    db.flush()
    p = create(admin_client, cat, tag_ids=[t1.id], allergen_codes=["gluten"])
    r = admin_client.put(
        f"/api/admin/products/{p['id']}",
        json=body(cat, name="Grande baguette", tag_ids=[t2.id], allergen_codes=["lait"],
                  price_cents=150),
    )
    assert r.status_code == 200, r.text
    out = r.json()
    assert out["slug"] == "baguette"
    assert out["name"] == "Grande baguette"
    assert out["price_cents"] == 150
    assert [t["slug"] for t in out["tags"]] == ["vegan"]
    assert [a["code"] for a in out["allergens"]] == ["lait"]


def test_update_category_moves_to_end(admin_client, cat, cat2):
    create(admin_client, cat2, name="Croissant")
    create(admin_client, cat2, name="Chausson")
    p = create(admin_client, cat)
    assert p["position"] == 0
    out = admin_client.put(
        f"/api/admin/products/{p['id']}", json=body(cat2)
    ).json()
    assert out["category"]["slug"] == "viennoiseries"
    assert out["position"] == 2


def test_update_same_category_keeps_position(admin_client, cat):
    create(admin_client, cat, name="A")
    p = create(admin_client, cat, name="B")
    out = admin_client.put(f"/api/admin/products/{p['id']}", json=body(cat, name="B2")).json()
    assert out["position"] == 1


def test_update_delete_missing_is_404(admin_client, cat):
    r = admin_client.put("/api/admin/products/999", json=body(cat))
    assert r.status_code == 404
    assert r.json() == {"detail": "Produit introuvable"}
    r = admin_client.delete("/api/admin/products/999")
    assert r.status_code == 404
    r = admin_client.put("/api/admin/products/999/sold-out", json={"sold_out": True})
    assert r.status_code == 404


def test_delete_product(admin_client, cat, db):
    t = Tag(name="Bio", slug="bio")
    db.add(t)
    db.flush()
    p = create(admin_client, cat, tag_ids=[t.id], allergen_codes=["gluten"])
    assert admin_client.delete(f"/api/admin/products/{p['id']}").status_code == 204
    assert admin_client.get("/api/admin/products").json() == []
    assert db.scalar(select(Product).where(Product.id == p["id"])) is None
    assert db.scalar(select(ProductTag).where(ProductTag.product_id == p["id"])) is None


def test_sold_out_toggle(admin_client, cat):
    admin_client.app.dependency_overrides[get_today] = lambda: date(2026, 7, 14)
    p = create(admin_client, cat)
    r = admin_client.put(f"/api/admin/products/{p['id']}/sold-out", json={"sold_out": True})
    assert r.status_code == 200
    assert r.json()["sold_out"] is True
    assert admin_client.get(f"/api/products/{p['slug']}").json()["sold_out"] is True
    # next day: no longer sold out
    admin_client.app.dependency_overrides[get_today] = lambda: date(2026, 7, 15)
    assert admin_client.get(f"/api/products/{p['slug']}").json()["sold_out"] is False
    admin_client.app.dependency_overrides[get_today] = lambda: date(2026, 7, 14)
    r = admin_client.put(f"/api/admin/products/{p['id']}/sold-out", json={"sold_out": False})
    assert r.json()["sold_out"] is False


def test_order_products(admin_client, cat, cat2):
    a = create(admin_client, cat, name="A")
    b = create(admin_client, cat, name="B")
    c = create(admin_client, cat, name="C")
    r = admin_client.put(
        "/api/admin/products/order",
        json={"category_id": cat.id, "product_ids": [c["id"], a["id"], b["id"]]},
    )
    assert r.status_code == 204, r.text
    listing = admin_client.get("/api/admin/products").json()
    by_id = {p["id"]: p["position"] for p in listing}
    assert by_id[c["id"]] < by_id[a["id"]] < by_id[b["id"]]
    assert [p["slug"] for p in admin_client.get("/api/products").json()] == ["c", "a", "b"]


def test_order_rejects_foreign_ids(admin_client, cat, cat2):
    a = create(admin_client, cat, name="A")
    other = create(admin_client, cat2, name="Z")
    for ids in ([a["id"], other["id"]], [a["id"], 9999], [a["id"], a["id"]]):
        r = admin_client.put(
            "/api/admin/products/order", json={"category_id": cat.id, "product_ids": ids}
        )
        assert r.status_code == 422, ids
        assert isinstance(r.json()["detail"], str)
    r = admin_client.put(
        "/api/admin/products/order", json={"category_id": 9999, "product_ids": []}
    )
    assert r.status_code == 422


def test_categories_crud(admin_client):
    r = admin_client.post("/api/admin/categories", json={"name": "Pâtisseries", "position": 3})
    assert r.status_code == 201
    c = r.json()
    assert c["slug"] == "patisseries" and c["position"] == 3
    r2 = admin_client.post("/api/admin/categories", json={"name": "Pâtisseries", "position": 4})
    assert r2.status_code == 201 and r2.json()["slug"] == "patisseries-2"
    emoji = admin_client.post("/api/admin/categories", json={"name": "🥐", "position": 0})
    assert emoji.status_code == 201 and emoji.json()["slug"]
    r = admin_client.put(
        f"/api/admin/categories/{c['id']}", json={"name": "Gâteaux", "position": 1}
    )
    assert r.status_code == 200
    assert r.json()["name"] == "Gâteaux" and r.json()["slug"] == "patisseries"
    assert r.json()["position"] == 1
    names = [x["name"] for x in admin_client.get("/api/admin/categories").json()]
    assert "Gâteaux" in names
    assert admin_client.delete(f"/api/admin/categories/{c['id']}").status_code == 204
    assert admin_client.put("/api/admin/categories/999", json={"name": "x", "position": 0}
                            ).status_code == 404
    assert admin_client.delete("/api/admin/categories/999").status_code == 404


def test_category_empty_name_422(admin_client):
    r = admin_client.post("/api/admin/categories", json={"name": " ", "position": 0})
    assert r.status_code == 422


def test_delete_category_with_products_409(admin_client, cat):
    create(admin_client, cat)
    r = admin_client.delete(f"/api/admin/categories/{cat.id}")
    assert r.status_code == 409
    assert r.json() == {"detail": "Cette catégorie contient encore des produits"}


def test_tags_crud_and_delete_removes_links(admin_client, cat, db):
    r = admin_client.post("/api/admin/tags", json={"name": "Sans sucre"})
    assert r.status_code == 201
    t = r.json()
    assert t["slug"] == "sans-sucre"
    assert admin_client.post("/api/admin/tags", json={"name": "Sans sucre"}).json()["slug"] == (
        "sans-sucre-2"
    )
    assert admin_client.post("/api/admin/tags", json={"name": "!!!"}).json()["slug"]
    r = admin_client.put(f"/api/admin/tags/{t['id']}", json={"name": "Léger"})
    assert r.status_code == 200 and r.json()["name"] == "Léger" and r.json()["slug"] == "sans-sucre"
    assert admin_client.post("/api/admin/tags", json={"name": ""}).status_code == 422
    p = create(admin_client, cat, tag_ids=[t["id"]])
    assert admin_client.delete(f"/api/admin/tags/{t['id']}").status_code == 204
    assert db.scalar(select(Tag).where(Tag.id == t["id"])) is None
    db.expire_all()
    assert db.scalar(select(ProductTag).where(ProductTag.product_id == p["id"])) is None
    assert admin_client.get("/api/admin/products").json()[0]["tags"] == []
    assert admin_client.delete(f"/api/admin/tags/{t['id']}").status_code == 404
    assert admin_client.put("/api/admin/tags/999", json={"name": "x"}).status_code == 404


def test_admin_routes_require_auth(client, cat):
    assert client.get("/api/admin/products").status_code == 401
    assert client.put("/api/admin/products/order", json={}).status_code == 401
