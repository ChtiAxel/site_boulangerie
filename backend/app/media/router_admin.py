from datetime import date

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.auth.deps import require_admin
from app.catalog import service
from app.catalog.schemas import ProductAdmin
from app.catalog.service import AdminError, get_today
from app.db import get_db
from app.media import storage

MAX_BYTES = 5 * 1024 * 1024
TOO_LARGE = "Image trop lourde (5 Mo maximum)"
BAD_FORMAT = "Format accepté : JPEG, PNG ou WebP"
CREDIT_TOO_LONG = "Crédit trop long (255 caractères maximum)"

router = APIRouter(
    prefix="/api/admin", tags=["admin-photos"], dependencies=[Depends(require_admin)]
)


@router.post("/products/{product_id}/photo", response_model=ProductAdmin)
def upload_photo(
    product_id: int,
    file: UploadFile = File(...),
    credit: str | None = Form(None),
    db: Session = Depends(get_db),
    today: date = Depends(get_today),
):
    try:
        product = service.get_product_by_id(db, product_id)
    except AdminError as e:
        raise HTTPException(status_code=e.status, detail=e.message) from None

    credit = (credit or "").strip() or None
    if credit and len(credit) > 255:
        raise HTTPException(status_code=422, detail=CREDIT_TOO_LONG)

    data = file.file.read(MAX_BYTES + 1)  # bounded read: never the whole body
    if len(data) > MAX_BYTES:
        raise HTTPException(status_code=413, detail=TOO_LARGE)
    try:
        new_key = storage.save_photo(data)
    except storage.InvalidImageError:
        raise HTTPException(status_code=415, detail=BAD_FORMAT) from None

    old_key = product.photo_key
    try:
        product.photo_key = new_key
        product.photo_credit = credit
        db.commit()
    except Exception:
        db.rollback()
        storage.delete_photo(new_key)
        raise
    if old_key:
        storage.delete_photo(old_key)
    db.refresh(product)
    return service.to_admin(product, today)
