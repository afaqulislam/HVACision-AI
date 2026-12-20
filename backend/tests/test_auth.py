"""Authentication and multi-tenant isolation tests."""

from __future__ import annotations

import uuid

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.config import settings
from app.middleware import CSRFMiddleware, RateLimitMiddleware

CSRF = {"X-Requested-With": "XMLHttpRequest"}


def _register(client: TestClient, email: str, password: str = "StrongPassw0rd!"):
    return client.post(
        "/api/auth/register",
        json={"name": "Engineer", "email": email, "password": password},
        headers=CSRF,
    )


def _post(client: TestClient, path: str, json: dict, headers: dict | None = None):
    return client.post(path, json=json, headers={**CSRF, **(headers or {})})


def test_register_login_me_refresh_logout(client):
    email = f"auth-{uuid.uuid4().hex[:10]}@example.com"
    registered = _register(client, email)
    assert registered.status_code == 201
    body = registered.json()
    assert body["access_token"] and body["refresh_token"]
    assert body["token_type"] == "bearer"
    assert body["user"]["email"] == email
    assert "hv_access=" in registered.headers.get("set-cookie", "")

    access = {"Authorization": f"Bearer {body['access_token']}"}
    me = client.get("/api/auth/me", headers=access)
    assert me.status_code == 200
    assert me.json()["email"] == email

    logged_in = _post(client, "/api/auth/login", {"email": email, "password": "StrongPassw0rd!"})
    assert logged_in.status_code == 200

    refreshed = _post(client, "/api/auth/refresh", {"refresh_token": body["refresh_token"]})
    assert refreshed.status_code == 200
    assert refreshed.json()["access_token"]

    logout = _post(client, "/api/auth/logout", {}, headers=access)
    assert logout.status_code == 204


def test_duplicate_email_and_weak_password_are_rejected(client):
    email = f"dup-{uuid.uuid4().hex[:10]}@example.com"
    assert _register(client, email).status_code == 201
    assert _register(client, email).status_code == 409
    assert _register(client, "weak@example.com", "short").status_code == 422


def test_bad_login_and_refresh_token_are_rejected(client):
    email = f"bad-{uuid.uuid4().hex[:10]}@example.com"
    _register(client, email)
    bad_login = _post(client, "/api/auth/login", {"email": email, "password": "WrongPass123!"})
    assert bad_login.status_code == 401
    bad_refresh = _post(client, "/api/auth/refresh", {"refresh_token": "not-a-token"})
    assert bad_refresh.status_code == 401


def test_users_cannot_read_each_others_projects_or_assessments(client, sample_payload):
    email_a = f"a-{uuid.uuid4().hex[:10]}@example.com"
    email_b = f"b-{uuid.uuid4().hex[:10]}@example.com"
    a = _register(client, email_a).json()["access_token"]
    b = _register(client, email_b).json()["access_token"]
    headers_a = {"Authorization": f"Bearer {a}"}
    headers_b = {"Authorization": f"Bearer {b}"}

    project_id = _post(client, "/api/projects", {"project_name": "Private"}, headers_a).json()["id"]
    created = _post(client, "/api/assessments", dict(sample_payload, project_id=project_id), headers_a)
    assert created.status_code == 201
    calculation_id = created.json()["id"]

    assert client.get(f"/api/projects/{project_id}", headers=headers_b).status_code == 404
    assert client.get(f"/api/assessments/{calculation_id}", headers=headers_b).status_code == 404
    assert client.get(f"/api/assessments/{calculation_id}/report", headers=headers_b).status_code == 404
    assert client.get("/api/projects", headers=headers_b).json()["items"] == []

    foreign = _post(client, "/api/projects", {"project_name": "Theirs"}, headers_b).json()["id"]
    assert _post(
        client, "/api/assessments", dict(sample_payload, project_id=foreign), headers_a
    ).status_code == 404


def test_csrf_header_required_for_cookie_auth():
    app = FastAPI()
    app.add_middleware(CSRFMiddleware)

    @app.post("/submit")
    def submit() -> dict:
        return {"ok": True}

    with TestClient(app) as c:
        c.cookies.set("hv_access", "fake-token")
        assert c.post("/submit").status_code == 403
        assert c.post("/submit", headers=CSRF).status_code == 200
        assert c.get("/submit", headers=CSRF).status_code == 405


def test_rate_limit_middleware(monkeypatch):
    monkeypatch.setattr(settings, "rate_limit_per_minute", 2)
    app = FastAPI()
    app.add_middleware(RateLimitMiddleware)

    @app.get("/ping")
    def ping() -> dict:
        return {"ok": True}

    with TestClient(app) as c:
        assert c.get("/ping").status_code == 200
        assert c.get("/ping").status_code == 200
        limited = c.get("/ping")
        assert limited.status_code == 429
        assert limited.headers["retry-after"] == "60"
