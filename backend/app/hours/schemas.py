from datetime import date, time
from typing import Annotated

from pydantic import (
    BaseModel,
    PlainSerializer,
    field_validator,
    model_validator,
)

HHMM = Annotated[time, PlainSerializer(lambda t: t.strftime("%H:%M"), return_type=str)]


class SlotIO(BaseModel):
    opens: HHMM
    closes: HHMM

    @model_validator(mode="after")
    def _order(self):
        if self.opens >= self.closes:
            raise ValueError("L'heure d'ouverture doit précéder l'heure de fermeture")
        return self


def check_slots(slots: list[SlotIO]) -> list[SlotIO]:
    if len(slots) > 2:
        raise ValueError("Pas plus de 2 plages horaires par jour")
    ordered = sorted(slots, key=lambda s: s.opens)
    for a, b in zip(ordered, ordered[1:], strict=False):
        # Touching slots (b.opens == a.closes) are refused too: they are one slot.
        # Keep in sync with slotsProblem() in frontend/src/lib/hours.ts.
        if b.opens < a.closes:
            raise ValueError(
                "Les plages horaires d'un même jour ne doivent pas se chevaucher"
            )
        if b.opens == a.closes:
            raise ValueError(
                "Les plages horaires d'un même jour ne doivent pas se chevaucher "
                "ni se toucher"
            )
    return ordered


class WeekdayIO(BaseModel):
    weekday: int
    slots: list[SlotIO]

    @field_validator("weekday")
    @classmethod
    def _weekday(cls, v: int) -> int:
        if not 0 <= v <= 6:
            raise ValueError("Le jour de la semaine doit être compris entre 0 et 6")
        return v

    @field_validator("slots")
    @classmethod
    def _slots(cls, v: list[SlotIO]) -> list[SlotIO]:
        return check_slots(v)


def check_weekly(days: list[WeekdayIO]) -> list[WeekdayIO]:
    if sorted(d.weekday for d in days) != list(range(7)):
        raise ValueError("Les 7 jours de la semaine doivent être renseignés une fois")
    return sorted(days, key=lambda d: d.weekday)


class ExceptionIn(BaseModel):
    start_date: date
    end_date: date
    label: str
    closed: bool
    slots: list[SlotIO]

    @field_validator("label")
    @classmethod
    def _label(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Le libellé est obligatoire")
        if len(v) > 80:
            raise ValueError("Le libellé ne doit pas dépasser 80 caractères")
        return v

    @field_validator("slots")
    @classmethod
    def _slots(cls, v: list[SlotIO]) -> list[SlotIO]:
        return check_slots(v)

    @model_validator(mode="after")
    def _consistency(self):
        if self.end_date < self.start_date:
            raise ValueError("La date de fin doit être postérieure ou égale au début")
        if self.closed and self.slots:
            raise ValueError("Une journée fermée ne peut pas avoir de plages horaires")
        if not self.closed and not self.slots:
            raise ValueError("Indiquez au moins une plage horaire ou cochez « fermé »")
        return self


class ExceptionOut(ExceptionIn):
    id: int


class TodayOut(BaseModel):
    date: date
    slots: list[SlotIO]
    label: str | None


class StatusOut(BaseModel):
    is_open: bool
    closes_at: str | None
    next_opening: str | None
    today: TodayOut


class HoursOut(BaseModel):
    weekly: list[WeekdayIO]
    exceptions: list[ExceptionOut]
