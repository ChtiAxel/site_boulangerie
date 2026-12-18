from datetime import date, time

from sqlalchemy import Boolean, Date, ForeignKey, SmallInteger, String, Time
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class WeeklySlot(Base):
    """Regular opening slot. weekday: 0 = Monday ... 6 = Sunday."""

    __tablename__ = "weekly_slots"

    id: Mapped[int] = mapped_column(primary_key=True)
    weekday: Mapped[int] = mapped_column(SmallInteger)
    opens: Mapped[time] = mapped_column(Time)
    closes: Mapped[time] = mapped_column(Time)


class ScheduleException(Base):
    __tablename__ = "schedule_exceptions"

    id: Mapped[int] = mapped_column(primary_key=True)
    start_date: Mapped[date] = mapped_column(Date)
    end_date: Mapped[date] = mapped_column(Date)
    label: Mapped[str] = mapped_column(String(80))
    closed: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")


class ExceptionSlot(Base):
    __tablename__ = "exception_slots"

    id: Mapped[int] = mapped_column(primary_key=True)
    exception_id: Mapped[int] = mapped_column(
        ForeignKey("schedule_exceptions.id", ondelete="CASCADE")
    )
    opens: Mapped[time] = mapped_column(Time)
    closes: Mapped[time] = mapped_column(Time)
