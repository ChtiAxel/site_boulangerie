import re
import unicodedata
from datetime import date

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session, selectinload

from app.catalog.models import Allergen, Category, Product, ProductAllergen, ProductTag, Tag
from app.catalog.schemas import (
    CategoryIn,
    ProductAdmin,
    ProductDetail,
    ProductIn,
    ProductSummary,
    TagIn,
)
from app.media.storage import delete_photo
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
        "allergens": sorted(p.allergens, key=lambda a: a.position),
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


# ---------------------------------------------------------------- admin


class AdminError(Exception):
    """Business error: carries the HTTP status and a French message."""

    def __init__(self, status: int, message: str):
        self.status = status
        self.message = message
        super().__init__(message)


PRODUCT_NOT_FOUND = "Produit introuvable"
CATEGORY_NOT_FOUND = "Catégorie introuvable"
TAG_NOT_FOUND = "Étiquette introuvable"
CATEGORY_NOT_EMPTY = "Cette catégorie contient encore des produits"


def slugify(text: str) -> str:
    """ASCII, lowercase, hyphen separated. May return an empty string."""
    text = text.replace("œ", "oe").replace("Œ", "oe").replace("æ", "ae").replace("Æ", "ae")
    ascii_ = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", ascii_.lower()).strip("-")


def unique_slug(db: Session, model, name: str, fallback: str, max_len: int) -> str:
    base = (slugify(name) or fallback)[: max_len - 6].strip("-") or fallback
    slug, n = base, 1
    while db.scalar(select(model.id).where(model.slug == slug)) is not None:
        n += 1
        slug = f"{base}-{n}"
    return slug


def _next_position(db: Session, category_id: int) -> int:
    top = db.scalar(select(func.max(Product.position)).where(Product.category_id == category_id))
    return 0 if top is None else top + 1


def to_admin(p: Product, today: date) -> ProductAdmin:
    return ProductAdmin.model_validate(
        {
            **_summary_fields(p, today),
            "description": p.description,
            "ingredients": p.ingredients,
            "published": p.published,
            "position": p.position,
            "category_id": p.category_id,
            "tag_ids": sorted(t.id for t in p.tags),
        }
    )


def list_products_admin(db: Session, today: date) -> list[ProductAdmin]:
    q = (
        select(Product)
        .join(Category, Product.category_id == Category.id)
        .options(
            selectinload(Product.tags),
            selectinload(Product.allergens),
            selectinload(Product.category),
        )
        .order_by(Category.position, Product.position, Product.id)
    )
    return [to_admin(p, today) for p in db.scalars(q)]


def get_product_by_id(db: Session, product_id: int) -> Product:
    p = db.get(Product, product_id)
    if p is None:
        raise AdminError(404, PRODUCT_NOT_FOUND)
    return p


def _resolve_links(db: Session, data: ProductIn) -> tuple[list[Tag], list[Allergen]]:
    if db.get(Category, data.category_id) is None:
        raise AdminError(422, "Catégorie inconnue")
    tag_ids = list(dict.fromkeys(data.tag_ids))
    tags = list(db.scalars(select(Tag).where(Tag.id.in_(tag_ids)))) if tag_ids else []
    if len(tags) != len(tag_ids):
        raise AdminError(422, "Étiquette inconnue")
    codes = list(dict.fromkeys(data.allergen_codes))
    allergens = (
        list(db.scalars(select(Allergen).where(Allergen.code.in_(codes)))) if codes else []
    )
    if len(allergens) != len(codes):
        known = {a.code for a in allergens}
        missing = ", ".join(c for c in codes if c not in known)
        raise AdminError(422, f"Allergène inconnu : {missing}")
    return tags, sorted(allergens, key=lambda a: a.position)


def _apply(p: Product, data: ProductIn, tags: list[Tag], allergens: list[Allergen]) -> None:
    p.name = data.name
    p.description = data.description
    p.price_cents = data.price_cents
    p.portion = data.portion
    p.ingredients = data.ingredients
    p.featured = data.featured
    p.published = data.published
    p.tags = tags
    p.allergens = allergens


def create_product(db: Session, data: ProductIn) -> Product:
    tags, allergens = _resolve_links(db, data)
    p = Product(
        slug=unique_slug(db, Product, data.name, "produit", 160),
        category_id=data.category_id,
        position=_next_position(db, data.category_id),
    )
    _apply(p, data, tags, allergens)
    db.add(p)
    db.commit()
    db.refresh(p)
    return p


def update_product(db: Session, p: Product, data: ProductIn) -> Product:
    tags, allergens = _resolve_links(db, data)
    if p.category_id != data.category_id:
        p.position = _next_position(db, data.category_id)
        p.category_id = data.category_id
    _apply(p, data, tags, allergens)
    db.commit()
    db.expire(p)
    return p


def delete_product(db: Session, p: Product) -> None:
    key = p.photo_key
    db.delete(p)
    db.commit()
    if key:
        delete_photo(key)


def set_sold_out(db: Session, p: Product, sold_out: bool, today: date) -> Product:
    p.sold_out_on = today if sold_out else None
    db.commit()
    db.expire(p)
    return p


def reorder_products(db: Session, category_id: int, product_ids: list[int]) -> None:
    if db.get(Category, category_id) is None:
        raise AdminError(422, "Catégorie inconnue")
    if len(set(product_ids)) != len(product_ids):
        raise AdminError(422, "La liste des produits contient des doublons")
    in_cat = list(
        db.scalars(
            select(Product)
            .where(Product.category_id == category_id)
            .order_by(Product.position, Product.id)
        )
    )
    by_id = {p.id: p for p in in_cat}
    if any(i not in by_id for i in product_ids):
        raise AdminError(422, "Certains produits n'appartiennent pas à cette catégorie")
    chosen = set(product_ids)
    ordered = [by_id[i] for i in product_ids] + [p for p in in_cat if p.id not in chosen]
    for pos, p in enumerate(ordered):
        p.position = pos
    db.commit()


def get_category(db: Session, category_id: int) -> Category:
    c = db.get(Category, category_id)
    if c is None:
        raise AdminError(404, CATEGORY_NOT_FOUND)
    return c


def create_category(db: Session, data: CategoryIn) -> Category:
    c = Category(
        name=data.name,
        position=data.position,
        slug=unique_slug(db, Category, data.name, "categorie", 120),
    )
    db.add(c)
    db.commit()
    return c


def update_category(db: Session, c: Category, data: CategoryIn) -> Category:
    c.name = data.name
    c.position = data.position
    db.commit()
    return c


def delete_category(db: Session, c: Category) -> None:
    if db.scalar(select(func.count(Product.id)).where(Product.category_id == c.id)):
        raise AdminError(409, CATEGORY_NOT_EMPTY)
    db.delete(c)
    db.commit()


def get_tag(db: Session, tag_id: int) -> Tag:
    t = db.get(Tag, tag_id)
    if t is None:
        raise AdminError(404, TAG_NOT_FOUND)
    return t


def create_tag(db: Session, data: TagIn) -> Tag:
    t = Tag(name=data.name, slug=unique_slug(db, Tag, data.name, "etiquette", 120))
    db.add(t)
    db.commit()
    return t


def update_tag(db: Session, t: Tag, data: TagIn) -> Tag:
    t.name = data.name
    db.commit()
    return t


def delete_tag(db: Session, t: Tag) -> None:
    db.execute(delete(ProductTag).where(ProductTag.tag_id == t.id))
    db.delete(t)
    db.commit()


def list_credits(db: Session) -> list[str]:
    """Distinct photo credits of published products that have a photo, sorted."""
    rows = db.scalars(
        select(Product.photo_credit).where(
            Product.published.is_(True),
            Product.photo_key.is_not(None),
            Product.photo_credit.is_not(None),
            Product.photo_credit != "",
        )
    )
    return sorted(set(rows))
