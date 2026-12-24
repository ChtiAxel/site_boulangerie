from datetime import date, datetime
from zoneinfo import ZoneInfo

PARIS = ZoneInfo("Europe/Paris")


def now_paris() -> datetime:
    return datetime.now(PARIS)


def today_paris(now: datetime | None = None) -> date:
    """The calendar day in Paris; `now` (any time zone, aware) is for tests."""
    return (now.astimezone(PARIS) if now else now_paris()).date()
