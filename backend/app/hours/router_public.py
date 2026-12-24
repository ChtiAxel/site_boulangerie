from datetime import datetime

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db import get_db
from app.hours import service
from app.hours.schemas import HoursOut, SlotIO, StatusOut, TodayOut
from app.hours.service import get_now
from app.hours.status import compute_status

router = APIRouter(prefix="/api", tags=["hours"])


@router.get("/status", response_model=StatusOut)
def status(db: Session = Depends(get_db), now: datetime = Depends(get_now)):
    weekly, excs = service.domain_schedule(db, now.date())
    st = compute_status(now, weekly, excs)
    return StatusOut(
        is_open=st.is_open,
        closes_at=st.closes_at.isoformat() if st.closes_at else None,
        next_opening=st.next_opening.isoformat() if st.next_opening else None,
        today=TodayOut(
            date=now.date(),
            slots=[SlotIO(opens=s.opens, closes=s.closes) for s in st.today_slots],
            label=st.today_label,
        ),
    )


@router.get("/hours", response_model=HoursOut)
def hours(db: Session = Depends(get_db), now: datetime = Depends(get_now)):
    return HoursOut(
        weekly=service.get_weekly(db),
        exceptions=service.list_exceptions(db, now.date()),
    )
