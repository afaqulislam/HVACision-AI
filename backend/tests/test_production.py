"""Production readiness, configuration guards, and async AI worker tests."""

from __future__ import annotations

import uuid

from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import select

from app.config import Settings
from app.database import SessionLocal
from app.middleware import SecurityHeadersMiddleware
from app.models import AIJob
from app.services import assessment as service


def test_production_configuration_requires_secrets_and_https():
    try:
        Settings(
            _env_file=None,
            environment="production",
            cors_origins="http://localhost:3000",
            secret_key="x" * 40,
        )
    except ValidationError:
        pass
    else:
        raise AssertionError("http CORS origin must be rejected in production")

    try:
        Settings(_env_file=None, environment="production", cors_origins="https://app.example.com")
    except ValidationError:
        pass
    else:
        raise AssertionError("missing SECRET_KEY must be rejected in production")

    valid = Settings(
        _env_file=None,
        environment="production",
        cors_origins="https://app.example.com",
        secret_key="x" * 40,
    )
    assert valid.docs_enabled is False
    assert valid.https_only is True
    assert valid.cors_origin_list == ["https://app.example.com"]


def test_security_headers_middleware():
    app = FastAPI()
    app.add_middleware(SecurityHeadersMiddleware)

    @app.get("/ping")
    def ping() -> dict:
        return {"ok": True}

    with TestClient(app) as c:
        response = c.get("/ping")
        assert response.headers["x-content-type-options"] == "nosniff"
        assert response.headers["x-frame-options"] == "DENY"
        assert "frame-ancestors 'none'" in response.headers["content-security-policy"]


def test_readiness_and_public_config(client):
    ready = client.get("/api/readyz").json()
    assert ready["ready"] is True
    assert ready["database"] == "ok"
    assert ready["engineering_governance"] == "pending sign-off"
    config = client.get("/api/system/config").json()
    assert config["environment"] == "development"
    assert config["allow_signup"] is True
    assert config["engineering_approval"]["approved"] is False


def test_ai_worker_persists_grounded_explanation(client, sample_payload):
    email = f"worker-{uuid.uuid4().hex[:10]}@example.com"
    registered = client.post(
        "/api/auth/register",
        json={"name": "Worker", "email": email, "password": "StrongPassw0rd!"},
    ).json()
    headers = {"Authorization": f"Bearer {registered['access_token']}"}
    record = client.post("/api/assessments", headers=headers, json=sample_payload).json()

    db = SessionLocal()
    try:
        jobs = [
            AIJob(calculation_id=record["id"], user_id=registered["user"]["id"], role=role, status="pending")
            for role in service.EXPLANATION_ROLES
        ]
        db.add_all(jobs)
        db.commit()
        for job in jobs:
            outcome = service.process_ai_job(db, job.id)
            assert outcome["status"] == "completed"
        pending = db.scalars(select(AIJob).where(AIJob.calculation_id == record["id"])).all()
        assert all(job.status == "completed" and job.result for job in pending)
    finally:
        db.close()

    saved = client.get(f"/api/assessments/{record['id']}", headers=headers).json()
    assert set(service.EXPLANATION_ROLES).issubset(saved["explanations"])
    assert saved["explanations"]["thermal"]["text"]
    # The worker never changed the saved engineering numbers.
    assert saved["calculation"]["total_load_w"] == record["calculation"]["total_load_w"]


def test_job_status_lists_worker_jobs(client, sample_payload):
    email = f"jobs-{uuid.uuid4().hex[:10]}@example.com"
    registered = client.post(
        "/api/auth/register",
        json={"name": "Jobs", "email": email, "password": "StrongPassw0rd!"},
    ).json()
    headers = {"Authorization": f"Bearer {registered['access_token']}"}
    record = client.post("/api/assessments", headers=headers, json=sample_payload).json()
    status = client.get(f"/api/assessments/{record['id']}/jobs", headers=headers).json()
    assert status["mode"] == "sync"
    assert isinstance(status["jobs"], list)
