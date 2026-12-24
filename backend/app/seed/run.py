"""Demo content: seed an empty database, or reset the demo catalogue and opening hours.

Everything goes through one transaction: a failure leaves the previous state in place and
removes the photo files written during the attempt. `admin_users`, `admin_sessions` and
`allergens` are never touched.
"""

from datetime import date
from pathlib import Path

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.catalog.models import (
    Allergen,
    Category,
    Product,
    ProductAllergen,
    ProductTag,
    Tag,
)
from app.catalog.service import slugify
from app.hours.models import ExceptionSlot, ScheduleException, WeeklySlot
from app.media.storage import delete_photo, save_photo
from app.seed import data
from app.timeutil import today_paris

PHOTOS_DIR = Path(__file__).parent / "photos"


def next_christmas_eve(today: date) -> date:
    """24 December of this year, or of the next one once it has passed."""
    eve = date(today.year, 12, 24)
    return eve if today <= eve else date(today.year + 1, 12, 24)


def _wipe(db: Session) -> None:
    for model in (
        ProductTag,
        ProductAllergen,
        Product,
        Tag,
        Category,
        ExceptionSlot,
        ScheduleException,
        WeeklySlot,
    ):
        db.execute(delete(model))


def _populate_hours(db: Session, today: date) -> None:
    for weekday, slots in data.WEEKLY_HOURS.items():
        for opens, closes in slots:
            db.add(WeeklySlot(weekday=weekday, opens=opens, closes=closes))
    eve = next_christmas_eve(today)
    exception = ScheduleException(
        start_date=eve, end_date=eve, label=data.EXCEPTION_LABEL, closed=False
    )
    db.add(exception)
    db.flush()
    opens, closes = data.EXCEPTION_SLOT
    db.add(ExceptionSlot(exception_id=exception.id, opens=opens, closes=closes))


def _populate_catalogue(db: Session, new_keys: list[str]) -> None:
    categories = {}
    for position, name in enumerate(data.CATEGORIES):
        categories[name] = Category(name=name, slug=slugify(name), position=position)
    tags = {name: Tag(name=name, slug=slugify(name)) for name in data.TAGS}
    db.add_all([*categories.values(), *tags.values()])
    db.flush()
    allergens = {a.code: a for a in db.scalars(select(Allergen))}
    next_position: dict[str, int] = {}
    for item in data.PRODUCTS:
        raw = (PHOTOS_DIR / item["photo"]).read_bytes()
        key = save_photo(raw)
        new_keys.append(key)
        position = next_position.get(item["category"], 0)
        next_position[item["category"]] = position + 1
        db.add(
            Product(
                name=item["name"],
                slug=slugify(item["name"]),
                description=item["description"],
                price_cents=item["price_cents"],
                portion=item["portion"],
                ingredients=item["ingredients"],
                category=categories[item["category"]],
                tags=[tags[t] for t in item["tags"]],
                allergens=sorted(
                    (allergens[c] for c in item["allergens"]), key=lambda a: a.position
                ),
                photo_key=key,
                photo_credit=item["credit"],
                featured=item["featured"],
                published=True,
                position=position,
            )
        )
    db.flush()


def _run(db: Session, today: date, wipe: bool) -> None:
    old_keys: list[str] = []
    new_keys: list[str] = []
    try:
        old_keys = list(
            db.scalars(select(Product.photo_key).where(Product.photo_key.is_not(None)))
        )
        if wipe:
            _wipe(db)
        _populate_catalogue(db, new_keys)
        _populate_hours(db, today)
        db.commit()
    except BaseException:
        db.rollback()
        for key in new_keys:
            delete_photo(key)
        raise
    for key in old_keys:
        delete_photo(key)


def seed_if_empty(db: Session, today: date | None = None) -> bool:
    """Seed demo content only if products, categories, tags and hours are all empty."""
    for model in (Product, Category, Tag, WeeklySlot, ScheduleException):
        if db.scalar(select(func.count()).select_from(model)):
            return False
    _run(db, today or today_paris(), wipe=False)
    return True


def reset_demo(db: Session, today: date | None = None) -> None:
    """Replace catalogue, tags, hours and exceptions (and their photos) with the demo content."""
    _run(db, today or today_paris(), wipe=True)
