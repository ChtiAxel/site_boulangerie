import re

import pytest
from fastapi import APIRouter, Depends
from fastapi.testclient import TestClient

from app.auth.deps import require_admin
from app.db import get_db
from app.main import create_app

HTTP_METHODS = {"get", "post", "put", "patch", "delete"}


def admin_violations(app, db) -> tuple[int, list[str]]:
    """Call every /api/admin operation anonymously; return (checked, non-401 results).

    Uses app.openapi() because include_router no longer flattens app.routes.
    It omits routes declared with include_in_schema=False: never use that under /api/admin.
    """
    app.dependency_overrides[get_db] = lambda: db
    checked, bad = 0, []
    with TestClient(app) as c:
        for path, ops in app.openapi()["paths"].items():
            if not path.startswith("/api/admin"):
                continue
            url = re.sub(r"\{[^}]+\}", "1", path)
            for method in ops.keys() & HTTP_METHODS:
                r = c.request(method.upper(), url)
                checked += 1
                if r.status_code != 401:
                    bad.append(f"{method.upper()} {path} -> {r.status_code}")
    return checked, bad


def test_me_requires_auth(client):
    assert client.get("/api/auth/me").status_code == 401


def test_detection_flags_unprotected_router(db):
    app = create_app()
    open_router = APIRouter(prefix="/api/admin/x")
    open_router.get("/{item_id}")(lambda item_id: {"id": item_id})
    app.include_router(open_router)
    checked, bad = admin_violations(app, db)
    assert checked == 1
    assert bad == ["GET /api/admin/x/{item_id} -> 200"]


def test_detection_passes_protected_router(db):
    app = create_app()
    guarded = APIRouter(prefix="/api/admin/y", dependencies=[Depends(require_admin)])
    guarded.get("/{item_id}")(lambda item_id: {"id": item_id})
    guarded.post("")(lambda: {})
    app.include_router(guarded)
    checked, bad = admin_violations(app, db)
    assert checked == 2
    assert bad == []


def test_all_admin_routes_require_auth(db):
    checked, bad = admin_violations(create_app(), db)
    assert bad == []
    if checked == 0:
        pytest.skip("aucune route /api/admin pour l'instant")
