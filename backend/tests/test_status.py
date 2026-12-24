from datetime import date, datetime, time

from app.hours.status import Exception_, Slot, compute_status
from app.timeutil import PARIS

DAY = (Slot(time(7, 0), time(13, 0)), Slot(time(15, 30), time(19, 30)))
WEEKLY = {
    0: (),
    1: DAY,
    2: DAY,
    3: DAY,
    4: DAY,
    5: DAY,
    6: (Slot(time(7, 0), time(12, 30)),),
}


def at(y, m, d, h, mi=0):
    return datetime(y, m, d, h, mi, tzinfo=PARIS)


def test_open_in_morning_slot():
    s = compute_status(at(2026, 12, 15, 10), WEEKLY, [])
    assert s.is_open
    assert s.closes_at == at(2026, 12, 15, 13)


def test_closed_at_lunch_next_opening_same_day():
    s = compute_status(at(2026, 12, 15, 14), WEEKLY, [])
    assert not s.is_open
    assert s.next_opening == at(2026, 12, 15, 15, 30)


def test_closing_minute_is_closed():
    s = compute_status(at(2026, 12, 15, 19, 30), WEEKLY, [])
    assert not s.is_open
    assert s.next_opening == at(2026, 12, 16, 7)


def test_opening_minute_is_open():
    assert compute_status(at(2026, 12, 15, 7), WEEKLY, []).is_open


def test_monday_closed_next_is_tuesday():
    s = compute_status(at(2026, 12, 13, 13), WEEKLY, [])
    assert not s.is_open
    assert s.next_opening == at(2026, 12, 15, 7)


def test_exception_closed_skips_days():
    exc = [Exception_(date(2027, 8, 1), date(2027, 8, 15), "Congés d'été", True, ())]
    s = compute_status(at(2027, 8, 3, 10), WEEKLY, exc)
    assert not s.is_open
    assert s.today_label == "Congés d'été"
    assert s.next_opening == at(2027, 8, 17, 7)


def test_exception_special_hours_replace_weekly():
    exc = [
        Exception_(
            date(2026, 12, 24),
            date(2026, 12, 24),
            "Réveillon",
            False,
            (Slot(time(7, 0), time(16, 0)),),
        )
    ]
    assert not compute_status(at(2026, 12, 24, 17), WEEKLY, exc).is_open
    s = compute_status(at(2026, 12, 24, 15), WEEKLY, exc)
    assert s.is_open
    assert s.closes_at == at(2026, 12, 24, 16)
    assert s.today_slots == (Slot(time(7, 0), time(16, 0)),)


def test_exception_opens_a_normally_closed_day():
    exc = [
        Exception_(
            date(2027, 5, 3),
            date(2027, 5, 3),
            "Pont de mai",
            False,
            (Slot(time(7, 0), time(12, 30)),),
        )
    ]
    assert compute_status(at(2027, 5, 3, 8), WEEKLY, exc).is_open


def test_dst_day():
    s = compute_status(at(2027, 3, 28, 10), WEEKLY, [])
    assert s.is_open
    assert s.closes_at.utcoffset().total_seconds() == 2 * 3600


def test_no_slots_at_all_gives_no_next_opening():
    s = compute_status(at(2026, 12, 15, 10), {}, [])
    assert not s.is_open
    assert s.next_opening is None


def test_today_paris_uses_the_paris_calendar_day():
    from datetime import UTC

    from app.timeutil import today_paris

    assert today_paris(datetime(2026, 12, 23, 23, 30, tzinfo=UTC)) == date(2026, 12, 24)
