from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.catalog.models import Allergen, Category, Product, ProductAllergen, ProductTag, Tag
from app.catalog.schemas import ProductDetail, ProductSummary
from app.timeutil import today_paris

MEDIA_PREFIX = "/media/products"


def get_today() -> date:
    """Dependency so tests can freeze 'today' (Paris date)."""
    return today_paris()


class UnknownFilterError(Exception):
    def __init__(self, value: str):
        self.value = value
        super().__init__(value)


def list_categories(db: Session) -> list[Category]:
    return list(db.scalars(select(Category).order_by(Category.position, Category.id)))


def list_tags(db: Session) -> list[Tag]:
    return list(db.scalars(select(Tag).order_by(Tag.name, Tag.id)))


def list_allergens(db: Session) -> list[Allergen]:
    return list(db.scalars(select(Allergen).order_by(Allergen.position)))


def _photo(p: Product) -> dict | None:
    if not p.photo_key:
        return None
    base = f"{MEDIA_PREFIX}/{p.photo_key}"
    return {
        "s480": f"{base}-480.webp",
        "s960": f"{base}-960.webp",
        "s1600": f"{base}-1600.webp",
        "credit": p.photo_credit,
    }


def _summary_fields(p: Product, today: date) -> dict:
    return {
        "id": p.id,
        "slug": p.slug,
        "name": p.name,
        "price_cents": p.price_cents,
        "portion": p.portion,
        "category": p.category,
        "tags": sorted(p.tags, key=lambda t: t.name),
        "allergens": p.allergens,
        "photo": _photo(p),
        "featured": p.featured,
        "sold_out": p.sold_out_on == today,
    }


def to_summary(p: Product, today: date) -> ProductSummary:
    return ProductSummary.model_validate(_summary_fields(p, today))


def to_detail(p: Product, today: date) -> ProductDetail:
    return ProductDetail.model_validate(
        {**_summary_fields(p, today), "description": p.description, "ingredients": p.ingredients}
    )


def _base_query():
    return (
        select(Product)
        .join(Category, Product.category_id == Category.id)
        .where(Product.published.is_(True))
        .options(
            selectinload(Product.tags),
            selectinload(Product.allergens),
            selectinload(Product.category),
        )
        .order_by(Category.position, Product.position, Product.id)
    )


def list_products(
    db: Session,
    today: date,
    category: str | None = None,
    tags: list[str] | None = None,
    without: list[str] | None = None,
) -> list[ProductSummary]:
    q = _base_query()
    if category:
        if db.scalar(select(Category.id).where(Category.slug == category)) is None:
            raise UnknownFilterError(category)
        q = q.where(Category.slug == category)
    for slug in dict.fromkeys(tags or []):
        tag_id = db.scalar(select(Tag.id).where(Tag.slug == slug))
        if tag_id is None:
            raise UnknownFilterError(slug)
        q = q.where(
            Product.id.in_(select(ProductTag.product_id).where(ProductTag.tag_id == tag_id))
        )
    for code in dict.fromkeys(without or []):
        if db.scalar(select(Allergen.code).where(Allergen.code == code)) is None:
            raise UnknownFilterError(code)
    if without:
        q = q.where(
            ~Product.id.in_(
                select(ProductAllergen.product_id).where(
                    ProductAllergen.allergen_code.in_(without)
                )
            )
        )
    return [to_summary(p, today) for p in db.scalars(q)]


def get_product(db: Session, slug: str, today: date) -> ProductDetail | None:
    p = db.scalar(_base_query().where(Product.slug == slug))
    return to_detail(p, today) if p else None


def showcase(db: Session, today: date) -> list[ProductSummary]:
    q = _base_query().where(Product.featured.is_(True))
    items = [to_summary(p, today) for p in db.scalars(q)]
    # stable sort: available first, each group keeps position ordering
    return sorted(items, key=lambda p: p.sold_out)
