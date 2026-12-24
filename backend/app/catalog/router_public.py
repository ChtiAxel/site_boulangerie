from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.catalog import service
from app.catalog.schemas import (
    AllergenOut,
    CategoryOut,
    ProductDetail,
    ProductSummary,
    TagOut,
)
from app.catalog.service import get_today
from app.db import get_db

router = APIRouter(prefix="/api", tags=["catalogue"])


@router.get("/categories", response_model=list[CategoryOut])
def categories(db: Session = Depends(get_db)):
    return service.list_categories(db)


@router.get("/tags", response_model=list[TagOut])
def tags(db: Session = Depends(get_db)):
    return service.list_tags(db)


@router.get("/allergens", response_model=list[AllergenOut])
def allergens(db: Session = Depends(get_db)):
    return service.list_allergens(db)


@router.get("/products", response_model=list[ProductSummary])
def products(
    category: str | None = None,
    tag: Annotated[list[str] | None, Query()] = None,
    without: Annotated[list[str] | None, Query()] = None,
    db: Session = Depends(get_db),
    today: date = Depends(get_today),
):
    try:
        return service.list_products(db, today, category, tag, without)
    except service.UnknownFilterError as e:
        raise HTTPException(422, f"Filtre inconnu : {e.value}") from e


@router.get("/products/{slug}", response_model=ProductDetail)
def product(slug: str, db: Session = Depends(get_db), today: date = Depends(get_today)):
    p = service.get_product(db, slug, today)
    if p is None:
        raise HTTPException(404, "Produit introuvable")
    return p


@router.get("/showcase", response_model=list[ProductSummary])
def showcase(db: Session = Depends(get_db), today: date = Depends(get_today)):
    return service.showcase(db, today)


@router.get("/credits", response_model=list[str])
def credits(db: Session = Depends(get_db)):
    return service.list_credits(db)
