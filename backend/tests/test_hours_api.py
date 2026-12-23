from datetime import datetime

import pytest

from app.auth.security import ensure_admin
from app.hours.service import get_now
from app.timeutil import PARIS

EMAIL = "boulanger@aupaindedunkerque.example"
PASSWORD = "mot-de-passe-solide"

DAY = [{"opens": "07:00", "closes": "13:00"}, {"opens": "15:30", "closes": "19:30"}]


def weekly_body():
    body = [{"weekday": d, "slots": DAY} for d in range(7)]
    body[0]["slots"] = []
    return body


@pytest.fixture
def admin_client(client, db):
    ensure_admin(db, EMAIL, PASSWORD)
    r = client.post("/api/auth/login", json={"email": EMAIL, "password": PASSWORD})
    assert r.status_code == 204
    return client


def set_now(client, dt):
    client.app.dependency_overrides[get_now] = lambda: dt


def exc(**over):
    body = {
        "start_date": "2026-08-01",
        "end_date": "2026-08-15",
        "label": "Congés d'été",
        "closed": True,
        "slots": [],
    }
    body.update(over)
    return body


# ---- weekly ----


def test_put_weekly_returns_and_persists(admin_client):
    r = admin_client.put("/api/admin/hours/weekly", json=weekly_body())
    assert r.status_code == 200
    assert r.json() == weekly_body()
    set_now(admin_client, datetime(2026, 1, 13, 10, 0, tzinfo=PARIS))
    h = admin_client.get("/api/hours").json()
    assert h["weekly"] == weekly_body()
    assert h["exceptions"] == []


def test_put_weekly_replaces(admin_client):
    admin_client.put("/api/admin/hours/weekly", json=weekly_body())
    body = weekly_body()
    body[1]["slots"] = [{"opens": "08:00", "closes": "12:00"}]
    assert admin_client.put("/api/admin/hours/weekly", json=body).status_code == 200
    assert admin_client.get("/api/hours").json()["weekly"][1]["slots"] == [
        {"opens": "08:00", "closes": "12:00"}
    ]


def test_hours_empty_still_has_seven_days(client):
    weekly = client.get("/api/hours").json()["weekly"]
    assert [d["weekday"] for d in weekly] == list(range(7))
    assert all(d["slots"] == [] for d in weekly)


@pytest.mark.parametrize(
    "slots,msg",
    [
        (
            [{"opens": "07:00", "closes": "08:00"}] * 3,
            "Pas plus de 2 plages horaires par jour",
        ),
        (
            [{"opens": "10:00", "closes": "10:00"}],
            "L'heure d'ouverture doit précéder l'heure de fermeture",
        ),
        (
            [{"opens": "11:00", "closes": "10:00"}],
            "L'heure d'ouverture doit précéder l'heure de fermeture",
        ),
        (
            [
                {"opens": "07:00", "closes": "12:00"},
                {"opens": "11:00", "closes": "14:00"},
            ],
            "Les plages horaires d'un même jour ne doivent pas se chevaucher",
        ),
    ],
)
def test_weekly_slot_validation(admin_client, slots, msg):
    body = weekly_body()
    body[2]["slots"] = slots
    r = admin_client.put("/api/admin/hours/weekly", json=body)
    assert r.status_code == 422
    assert r.json() == {"detail": msg}


def test_weekly_needs_seven_distinct_days(admin_client):
    r = admin_client.put("/api/admin/hours/weekly", json=weekly_body()[:6])
    assert r.status_code == 422
    assert isinstance(r.json()["detail"], str)


def test_weekly_malformed_gives_generic_french(admin_client):
    r = admin_client.put("/api/admin/hours/weekly", json={"x": 1})
    assert r.status_code == 422
    assert r.json() == {"detail": "Données invalides"}


def test_touching_slots_refused(admin_client):
    body = weekly_body()
    body[2]["slots"] = [
        {"opens": "07:00", "closes": "12:00"},
        {"opens": "12:00", "closes": "14:00"},
    ]
    r = admin_client.put("/api/admin/hours/weekly", json=body)
    assert r.status_code == 422
    assert r.json() == {
        "detail": "Les plages horaires d'un même jour ne doivent pas se chevaucher "
        "ni se toucher"
    }


# ---- exceptions ----


def test_exception_crud(admin_client):
    r = admin_client.post("/api/admin/exceptions", json=exc())
    assert r.status_code == 201
    created = r.json()
    assert created == {"id": 1, **exc()}
    assert admin_client.get("/api/admin/exceptions").json() == [created]
    upd = exc(label="Fermé", closed=False, slots=[{"opens": "08:00", "closes": "12:00"}])
    r = admin_client.put("/api/admin/exceptions/1", json=upd)
    assert r.status_code == 200
    assert r.json() == {"id": 1, **upd}
    assert admin_client.delete("/api/admin/exceptions/1").status_code == 204
    assert admin_client.get("/api/admin/exceptions").json() == []


def test_exception_not_found(admin_client):
    assert admin_client.put("/api/admin/exceptions/9", json=exc()).status_code == 404
    r = admin_client.delete("/api/admin/exceptions/9")
    assert r.status_code == 404
    assert r.json() == {"detail": "Exception introuvable"}


@pytest.mark.parametrize(
    "over",
    [
        {"closed": True, "slots": [{"opens": "08:00", "closes": "12:00"}]},
        {"closed": False, "slots": []},
        {"start_date": "2026-08-10", "end_date": "2026-08-01"},
        {"label": ""},
        {"label": "   "},
        {"label": "x" * 81},
        {"closed": False, "slots": [{"opens": "08:00", "closes": "08:00"}]},
        {"closed": False, "slots": [{"opens": "08:00", "closes": "09:00"}] * 3},
        {
            "closed": False,
            "slots": [
                {"opens": "08:00", "closes": "12:00"},
                {"opens": "11:00", "closes": "13:00"},
            ],
        },
    ],
)
def test_exception_422(admin_client, over):
    r = admin_client.post("/api/admin/exceptions", json=exc(**over))
    assert r.status_code == 422
    assert isinstance(r.json()["detail"], str)


def test_exception_label_max_80_ok(admin_client):
    r = admin_client.post("/api/admin/exceptions", json=exc(label="x" * 80))
    assert r.status_code == 201


MSG_409 = "Cette période chevauche une exception existante"


def test_overlap_409_inclusive_ends(admin_client):
    admin_client.post("/api/admin/exceptions", json=exc())
    r = admin_client.post(
        "/api/admin/exceptions",
        json=exc(start_date="2026-08-15", end_date="2026-08-20"),
    )
    assert r.status_code == 409
    assert r.json() == {"detail": MSG_409}
    ok = admin_client.post(
        "/api/admin/exceptions",
        json=exc(start_date="2026-08-16", end_date="2026-08-20"),
    )
    assert ok.status_code == 201


def test_update_does_not_conflict_with_itself(admin_client):
    admin_client.post("/api/admin/exceptions", json=exc())
    r = admin_client.put("/api/admin/exceptions/1", json=exc(end_date="2026-08-20"))
    assert r.status_code == 200


def test_update_conflicts_with_other(admin_client):
    admin_client.post("/api/admin/exceptions", json=exc())
    admin_client.post(
        "/api/admin/exceptions",
        json=exc(start_date="2026-09-01", end_date="2026-09-05"),
    )
    r = admin_client.put(
        "/api/admin/exceptions/2",
        json=exc(start_date="2026-08-10", end_date="2026-09-05"),
    )
    assert r.status_code == 409
    assert r.json() == {"detail": MSG_409}


def test_public_hours_filters_past_and_sorts(admin_client):
    for s, e, lab in [
        ("2026-03-01", "2026-03-05", "Futur tardif"),
        ("2025-12-01", "2025-12-05", "Passé"),
        ("2026-01-05", "2026-01-13", "Finit aujourd'hui"),
        ("2026-02-01", "2026-02-03", "Futur proche"),
    ]:
        assert (
            admin_client.post(
                "/api/admin/exceptions", json=exc(start_date=s, end_date=e, label=lab)
            ).status_code
            == 201
        )
    set_now(admin_client, datetime(2026, 1, 13, 10, 0, tzinfo=PARIS))
    labels = [e["label"] for e in admin_client.get("/api/hours").json()["exceptions"]]
    assert labels == ["Finit aujourd'hui", "Futur proche", "Futur tardif"]


# ---- status ----


def test_status_open_tuesday_10h(admin_client):
    admin_client.put("/api/admin/hours/weekly", json=weekly_body())
    set_now(admin_client, datetime(2026, 1, 13, 10, 0, tzinfo=PARIS))
    r = admin_client.get("/api/status")
    assert r.status_code == 200
    j = r.json()
    assert j["is_open"] is True
    assert j["closes_at"].endswith("13:00:00+01:00")
    assert j["next_opening"].endswith("15:30:00+01:00")
    assert j["today"] == {"date": "2026-01-13", "slots": DAY, "label": None}


def test_status_closed_monday_next_opening(admin_client):
    admin_client.put("/api/admin/hours/weekly", json=weekly_body())
    set_now(admin_client, datetime(2026, 1, 12, 10, 0, tzinfo=PARIS))
    j = admin_client.get("/api/status").json()
    assert j["is_open"] is False
    assert j["closes_at"] is None
    assert j["next_opening"] == "2026-01-13T07:00:00+01:00"
    assert j["today"]["slots"] == []


def test_status_uses_exception(admin_client):
    admin_client.put("/api/admin/hours/weekly", json=weekly_body())
    admin_client.post(
        "/api/admin/exceptions",
        json=exc(start_date="2026-01-13", end_date="2026-01-14", label="Travaux"),
    )
    set_now(admin_client, datetime(2026, 1, 13, 10, 0, tzinfo=PARIS))
    j = admin_client.get("/api/status").json()
    assert j["is_open"] is False
    assert j["today"]["label"] == "Travaux"
    assert j["next_opening"] == "2026-01-15T07:00:00+01:00"


def test_status_default_clock_works(client):
    assert client.get("/api/status").status_code == 200


def test_admin_hours_require_auth(client):
    assert client.put("/api/admin/hours/weekly", json=weekly_body()).status_code == 401
    assert client.get("/api/admin/exceptions").status_code == 401
