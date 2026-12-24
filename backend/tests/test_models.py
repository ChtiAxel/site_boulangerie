import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.catalog.models import Allergen, Category, Product


def make_category(db) -> Category:
    cat = Category(name="Pains", slug="pains", position=1)
    db.add(cat)
    db.commit()
    return cat


def test_migration_creates_14_allergens(db):
    allergens = db.scalars(select(Allergen).order_by(Allergen.position)).all()
    assert len(allergens) == 14
    assert allergens[0].code == "gluten"
    assert allergens[-1].code == "mollusques"


def test_price_must_be_positive(db):
    cat = make_category(db)
    db.add(Product(name="Baguette", slug="baguette", price_cents=0, category_id=cat.id))
    with pytest.raises(IntegrityError):
        db.commit()
    db.rollback()


def test_category_with_products_cannot_be_deleted(db):
    cat = make_category(db)
    db.add(Product(name="Baguette", slug="baguette", price_cents=130, category_id=cat.id))
    db.commit()
    db.delete(cat)
    with pytest.raises(IntegrityError):
        db.commit()
    db.rollback()
