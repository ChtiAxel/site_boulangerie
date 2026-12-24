from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from app.auth.deps import require_admin
from app.db import get_db
from app.hours import service
from app.hours.schemas import ExceptionIn, ExceptionOut, WeekdayIO, check_weekly

router = APIRouter(
    prefix="/api/admin", tags=["admin-hours"], dependencies=[Depends(require_admin)]
)

NOT_FOUND = "Exception introuvable"
OVERLAP = "Cette période chevauche une exception existante"


@router.put("/hours/weekly", response_model=list[WeekdayIO])
def put_weekly(body: list[WeekdayIO], db: Session = Depends(get_db)):
    try:
        days = check_weekly(body)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e
    return service.replace_weekly(db, days)


@router.get("/exceptions", response_model=list[ExceptionOut])
def list_exceptions(db: Session = Depends(get_db)):
    return service.list_exceptions(db)


@router.post("/exceptions", response_model=ExceptionOut, status_code=201)
def create_exception(body: ExceptionIn, db: Session = Depends(get_db)):
    try:
        return service.create_exception(db, body)
    except service.OverlapError:
        db.rollback()
        raise HTTPException(status_code=409, detail=OVERLAP) from None


@router.put("/exceptions/{exc_id}", response_model=ExceptionOut)
def update_exception(exc_id: int, body: ExceptionIn, db: Session = Depends(get_db)):
    exc = service.get_exception(db, exc_id)
    if exc is None:
        raise HTTPException(status_code=404, detail=NOT_FOUND)
    try:
        return service.update_exception(db, exc, body)
    except service.OverlapError:
        db.rollback()
        raise HTTPException(status_code=409, detail=OVERLAP) from None


@router.delete("/exceptions/{exc_id}", status_code=204)
def delete_exception(exc_id: int, db: Session = Depends(get_db)):
    exc = service.get_exception(db, exc_id)
    if exc is None:
        raise HTTPException(status_code=404, detail=NOT_FOUND)
    service.delete_exception(db, exc)
    return Response(status_code=204)
