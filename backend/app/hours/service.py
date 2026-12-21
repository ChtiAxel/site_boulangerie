from datetime import date, datetime

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.hours.models import ExceptionSlot, ScheduleException, WeeklySlot
from app.hours.schemas import ExceptionIn, ExceptionOut, SlotIO, WeekdayIO
from app.hours.status import Exception_, Slot
from app.timeutil import now_paris


def get_now() -> datetime:
    """Dependency so tests can freeze the clock (Paris-aware)."""
    return now_paris()


class OverlapError(Exception):
    pass


def _slot_ios(rows) -> list[SlotIO]:
    return [SlotIO(opens=r.opens, closes=r.closes) for r in rows]


def get_weekly(db: Session) -> list[WeekdayIO]:
    rows = db.scalars(
        select(WeeklySlot).order_by(WeeklySlot.weekday, WeeklySlot.opens)
    ).all()
    days = {d: [] for d in range(7)}
    for r in rows:
        days[r.weekday].append(r)
    return [WeekdayIO(weekday=d, slots=_slot_ios(days[d])) for d in range(7)]


def replace_weekly(db: Session, days: list[WeekdayIO]) -> list[WeekdayIO]:
    db.execute(delete(WeeklySlot))
    for d in days:
        for s in d.slots:
            db.add(WeeklySlot(weekday=d.weekday, opens=s.opens, closes=s.closes))
    db.commit()
    return get_weekly(db)


def _to_out(db: Session, exc: ScheduleException) -> ExceptionOut:
    slots = db.scalars(
        select(ExceptionSlot)
        .where(ExceptionSlot.exception_id == exc.id)
        .order_by(ExceptionSlot.opens)
    ).all()
    return ExceptionOut(
        id=exc.id,
        start_date=exc.start_date,
        end_date=exc.end_date,
        label=exc.label,
        closed=exc.closed,
        slots=_slot_ios(slots),
    )


def list_exceptions(db: Session, from_date: date | None = None) -> list[ExceptionOut]:
    q = select(ScheduleException).order_by(
        ScheduleException.start_date, ScheduleException.id
    )
    if from_date is not None:
        q = q.where(ScheduleException.end_date >= from_date)
    return [_to_out(db, e) for e in db.scalars(q).all()]


def get_exception(db: Session, exc_id: int) -> ScheduleException | None:
    return db.get(ScheduleException, exc_id)


def _check_overlap(db: Session, data: ExceptionIn, exclude_id: int | None) -> None:
    q = select(ScheduleException.id).where(
        ScheduleException.start_date <= data.end_date,
        ScheduleException.end_date >= data.start_date,
    )
    if exclude_id is not None:
        q = q.where(ScheduleException.id != exclude_id)
    if db.scalar(q.limit(1)) is not None:
        raise OverlapError


def _fill(db: Session, exc: ScheduleException, data: ExceptionIn) -> None:
    exc.start_date = data.start_date
    exc.end_date = data.end_date
    exc.label = data.label
    exc.closed = data.closed
    db.flush()
    db.execute(delete(ExceptionSlot).where(ExceptionSlot.exception_id == exc.id))
    for s in data.slots:
        db.add(ExceptionSlot(exception_id=exc.id, opens=s.opens, closes=s.closes))


def create_exception(db: Session, data: ExceptionIn) -> ExceptionOut:
    _check_overlap(db, data, None)
    exc = ScheduleException()
    db.add(exc)
    _fill(db, exc, data)
    db.commit()
    return _to_out(db, exc)


def update_exception(
    db: Session, exc: ScheduleException, data: ExceptionIn
) -> ExceptionOut:
    _check_overlap(db, data, exc.id)
    _fill(db, exc, data)
    db.commit()
    return _to_out(db, exc)


def delete_exception(db: Session, exc: ScheduleException) -> None:
    db.delete(exc)
    db.commit()


def domain_schedule(
    db: Session, from_date: date
) -> tuple[dict[int, list[Slot]], list[Exception_]]:
    weekly = {
        d.weekday: [Slot(s.opens, s.closes) for s in d.slots] for d in get_weekly(db)
    }
    excs = [
        Exception_(
            e.start_date,
            e.end_date,
            e.label,
            e.closed,
            tuple(Slot(s.opens, s.closes) for s in e.slots),
        )
        for e in list_exceptions(db, from_date)
    ]
    return weekly, excs
