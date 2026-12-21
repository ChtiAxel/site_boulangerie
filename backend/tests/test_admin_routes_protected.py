import re

import pytest
from fastapi.routing import APIRoute

from app.main import create_app


def test_me_requires_auth(client):
    assert client.get("/api/auth/me").status_code == 401


def test_all_admin_routes_require_auth(client):
    app = create_app()
    checked = 0
    for route in app.routes:
        if not isinstance(route, APIRoute) or not route.path.startswith("/api/admin"):
            continue
        path = re.sub(r"\{[^}]+\}", "1", route.path)
        for method in route.methods - {"HEAD", "OPTIONS"}:
            r = client.request(method, path)
            assert r.status_code == 401, f"{method} {route.path} -> {r.status_code}"
            checked += 1
    if checked == 0:
        pytest.skip("aucune route /api/admin pour l'instant")
