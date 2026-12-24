"""Pure opening-status computation. No DB access, no clock reads."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta

from app.timeutil import PARIS


@dataclass(frozen=True)
class Slot:
    opens: time
    closes: time


@dataclass(frozen=True)
class Exception_:
    start: date
    end: date
    label: str
    closed: bool
    slots: tuple[Slot, ...]


@dataclass(frozen=True)
class Status:
    is_open: bool
    closes_at: datetime | None
    next_opening: datetime | None
    today_slots: tuple[Slot, ...]
    today_label: str | None


def slots_for_day(
    day: date,
    weekly: Mapping[int, Sequence[Slot]],
    exceptions: Sequence[Exception_],
) -> tuple[tuple[Slot, ...], str | None]:
    for exc in exceptions:
        if exc.start <= day <= exc.end:
            return (() if exc.closed else tuple(exc.slots)), exc.label
    return tuple(weekly.get(day.weekday(), ())), None


def compute_status(
    now: datetime,
    weekly: Mapping[int, Sequence[Slot]],
    exceptions: Sequence[Exception_],
    horizon_days: int = 60,
) -> Status:
    today = now.date()
    today_slots, today_label = slots_for_day(today, weekly, exceptions)
    current = now.time()

    is_open = False
    closes_at = None
    for slot in today_slots:
        if slot.opens <= current < slot.closes:
            is_open = True
            closes_at = datetime.combine(today, slot.closes, tzinfo=PARIS)
            break

    next_opening = None
    for offset in range(horizon_days + 1):
        day = today + timedelta(days=offset)
        slots = (
            today_slots if offset == 0 else slots_for_day(day, weekly, exceptions)[0]
        )
        starts = sorted(
            datetime.combine(day, s.opens, tzinfo=PARIS) for s in slots
        )
        upcoming = [s for s in starts if s > now]
        if upcoming:
            next_opening = upcoming[0]
            break

    return Status(is_open, closes_at, next_opening, today_slots, today_label)
