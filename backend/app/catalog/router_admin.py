from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from app.auth.deps import require_admin
from app.catalog import service
from app.catalog.schemas import (
    CategoryAdmin,
    CategoryIn,
    ProductAdmin,
    ProductIn,
    ProductOrderIn,
    SoldOutIn,
    TagAdmin,
    TagIn,
)
from app.catalog.service import AdminError, get_today
from app.db import get_db

router = APIRouter(
    prefix="/api/admin", tags=["admin-catalogue"], dependencies=[Depends(require_admin)]
)


def _fail(db: Session, e: AdminError) -> HTTPException:
    db.rollback()
    return HTTPException(status_code=e.status, detail=e.message)


@router.get("/products", response_model=list[ProductAdmin])
def list_products(db: Session = Depends(get_db), today: date = Depends(get_today)):
    return service.list_products_admin(db, today)


@router.post("/products", response_model=ProductAdmin, status_code=201)
def create_product(
    body: ProductIn, db: Session = Depends(get_db), today: date = Depends(get_today)
):
    try:
        return service.to_admin(service.create_product(db, body), today)
    except AdminError as e:
        raise _fail(db, e) from None


# Declared before /products/{product_id}: "order" must never be read as an id.
@router.put("/products/order", status_code=204)
def order_products(body: ProductOrderIn, db: Session = Depends(get_db)):
    try:
        service.reorder_products(db, body.category_id, body.product_ids)
    except AdminError as e:
        raise _fail(db, e) from None
    return Response(status_code=204)


@router.put("/products/{product_id}", response_model=ProductAdmin)
def update_product(
    product_id: int,
    body: ProductIn,
    db: Session = Depends(get_db),
    today: date = Depends(get_today),
):
    try:
        p = service.get_product_by_id(db, product_id)
        return service.to_admin(service.update_product(db, p, body), today)
    except AdminError as e:
        raise _fail(db, e) from None


@router.delete("/products/{product_id}", status_code=204)
def delete_product(product_id: int, db: Session = Depends(get_db)):
    try:
        service.delete_product(db, service.get_product_by_id(db, product_id))
    except AdminError as e:
        raise _fail(db, e) from None
    return Response(status_code=204)


@router.put("/products/{product_id}/sold-out", response_model=ProductAdmin)
def sold_out(
    product_id: int,
    body: SoldOutIn,
    db: Session = Depends(get_db),
    today: date = Depends(get_today),
):
    try:
        p = service.get_product_by_id(db, product_id)
        return service.to_admin(service.set_sold_out(db, p, body.sold_out, today), today)
    except AdminError as e:
        raise _fail(db, e) from None


@router.get("/categories", response_model=list[CategoryAdmin])
def list_categories(db: Session = Depends(get_db)):
    return service.list_categories(db)


@router.post("/categories", response_model=CategoryAdmin, status_code=201)
def create_category(body: CategoryIn, db: Session = Depends(get_db)):
    return service.create_category(db, body)


@router.put("/categories/{category_id}", response_model=CategoryAdmin)
def update_category(category_id: int, body: CategoryIn, db: Session = Depends(get_db)):
    try:
        return service.update_category(db, service.get_category(db, category_id), body)
    except AdminError as e:
        raise _fail(db, e) from None


@router.delete("/categories/{category_id}", status_code=204)
def delete_category(category_id: int, db: Session = Depends(get_db)):
    try:
        service.delete_category(db, service.get_category(db, category_id))
    except AdminError as e:
        raise _fail(db, e) from None
    return Response(status_code=204)


@router.get("/tags", response_model=list[TagAdmin])
def list_tags(db: Session = Depends(get_db)):
    return service.list_tags(db)


@router.post("/tags", response_model=TagAdmin, status_code=201)
def create_tag(body: TagIn, db: Session = Depends(get_db)):
    return service.create_tag(db, body)


@router.put("/tags/{tag_id}", response_model=TagAdmin)
def update_tag(tag_id: int, body: TagIn, db: Session = Depends(get_db)):
    try:
        return service.update_tag(db, service.get_tag(db, tag_id), body)
    except AdminError as e:
        raise _fail(db, e) from None


@router.delete("/tags/{tag_id}", status_code=204)
def delete_tag(tag_id: int, db: Session = Depends(get_db)):
    try:
        service.delete_tag(db, service.get_tag(db, tag_id))
    except AdminError as e:
        raise _fail(db, e) from None
    return Response(status_code=204)
