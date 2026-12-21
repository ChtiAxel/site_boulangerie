from datetime import timedelta

import pytest

from app.auth.models import AdminSession
from app.auth.security import ensure_admin, hash_password, verify_password
from app.timeutil import now_paris

EMAIL = "boulanger@aupaindedunkerque.example"
PASSWORD = "mot-de-passe-solide"


@pytest.fixture
def admin(db):
    return ensure_admin(db, EMAIL, PASSWORD)


def login(client, password=PASSWORD, email=EMAIL):
    return client.post("/api/auth/login", json={"email": email, "password": password})


def test_hash_and_verify():
    h = hash_password("abc")
    assert h != "abc"
    assert verify_password("abc", h)
    assert not verify_password("abd", h)


def test_login_sets_cookie_and_me(client, admin):
    r = login(client)
    assert r.status_code == 204
    cookie = r.headers["set-cookie"].lower()
    assert "session=" in cookie
    assert "httponly" in cookie
    assert "samesite=strict" in cookie
    assert "path=/" in cookie
    assert "max-age=604800" in cookie
    assert "secure" not in cookie
    me = client.get("/api/auth/me")
    assert me.status_code == 200
    assert me.json() == {"email": EMAIL}


def test_session_token_stored_hashed(client, admin, db):
    login(client)
    token = client.cookies.get("session")
    row = db.query(AdminSession).one()
    assert row.token_hash != token
    assert len(row.token_hash) == 64


def test_wrong_password(client, admin):
    r = login(client, "mauvais")
    assert r.status_code == 401
    assert r.json() == {"detail": "Identifiants incorrects"}


def test_unknown_email(client, admin):
    r = login(client, email="inconnu@example.com")
    assert r.status_code == 401
    assert r.json() == {"detail": "Identifiants incorrects"}


def test_sixth_failure_is_limited_even_with_right_password(client, admin):
    for _ in range(5):
        assert login(client, "mauvais").status_code == 401
    r = login(client, PASSWORD)
    assert r.status_code == 429
    assert r.json() == {"detail": "Trop de tentatives, réessayez dans 15 minutes"}


def test_success_clears_counter(client, admin):
    for _ in range(4):
        login(client, "mauvais")
    assert login(client).status_code == 204
    for _ in range(4):
        assert login(client, "mauvais").status_code == 401
    assert login(client).status_code == 204


def test_logout(client, admin, db):
    login(client)
    r = client.post("/api/auth/logout")
    assert r.status_code == 204
    assert db.query(AdminSession).count() == 0
    assert client.get("/api/auth/me").status_code == 401


def test_me_without_cookie(client):
    r = client.get("/api/auth/me")
    assert r.status_code == 401
    assert r.json() == {"detail": "Authentification requise"}


def test_expired_session(client, admin, db):
    login(client)
    row = db.query(AdminSession).one()
    row.expires_at = now_paris() - timedelta(minutes=1)
    db.commit()
    assert client.get("/api/auth/me").status_code == 401


def test_ensure_admin_updates_password(client, db):
    ensure_admin(db, EMAIL, "ancien-mdp")
    ensure_admin(db, EMAIL, "nouveau-mdp")
    assert login(client, "ancien-mdp").status_code == 401
    assert login(client, "nouveau-mdp").status_code == 204


def test_ensure_admin_refuses_empty_password(db):
    with pytest.raises(ValueError):
        ensure_admin(db, EMAIL, "")


def test_password_change_revokes_sessions(client, db):
    ensure_admin(db, EMAIL, PASSWORD)
    login(client)
    assert client.get("/api/auth/me").status_code == 200
    ensure_admin(db, EMAIL, "autre-mdp")
    assert client.get("/api/auth/me").status_code == 401
    assert db.query(AdminSession).count() == 0


def test_unchanged_password_keeps_sessions(client, db):
    ensure_admin(db, EMAIL, PASSWORD)
    login(client)
    ensure_admin(db, EMAIL, PASSWORD)
    assert client.get("/api/auth/me").status_code == 200
