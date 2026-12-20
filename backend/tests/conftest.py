"""Test configuration: isolated SQLite DB, AI off, rate limiting off.

API tests register a unique account per test and send a Bearer token, which
exercises the same ownership checks used in production.
"""

from __future__ import annotations

import os
import tempfile
import uuid

os.environ["AI_ENABLED"] = "false"
os.environ["GOOGLE_API_KEY"] = ""
os.environ["ALLOW_GUEST"] = "false"
os.environ["ALLOW_SIGNUP"] = "true"
os.environ["RATE_LIMIT_PER_MINUTE"] = "0"
os.environ["AUTH_PBKDF2_ITERATIONS"] = "1000"
os.environ["DATABASE_URL"] = "sqlite:///" + os.path.join(
    tempfile.mkdtemp(prefix="hvacision-test-"), "test.db"
)

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402


@pytest.fixture()
def client() -> TestClient:
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture()
def auth_headers(client: TestClient) -> dict[str, str]:
    """Register a fresh user and return Bearer headers for that user."""
    email = f"test-{uuid.uuid4().hex[:12]}@example.com"
    response = client.post(
        "/api/auth/register",
        json={"name": "Test Engineer", "email": email, "password": "StrongPassw0rd!"},
    )
    assert response.status_code == 201, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


@pytest.fixture()
def sample_payload() -> dict:
    """The Karachi demonstration room from PRD section 14."""
    return {
        "project_name": "Karachi Demonstration",
        "building_type": "residential",
        "location": "Karachi",
        "room_name": "Living Room",
        "floor_level": "Ground",
        "length_m": 6,
        "width_m": 4,
        "height_m": 3,
        "wall_type": "brick_plaster_230",
        "roof_type": "flat_concrete_dark",
        "window_area_m2": 4,
        "orientation": "S",
        "glazing_type": "single_clear",
        "shading_type": "none",
        "occupants": 3,
        "lighting_w": 120,
        "equipment_w": 400,
        "indoor_db_c": 24,
        "outdoor_db_c": 40,
        "outdoor_wb_c": 27,
        "sources": {"outdoor_db_c": "assumed", "outdoor_wb_c": "assumed"},
    }
