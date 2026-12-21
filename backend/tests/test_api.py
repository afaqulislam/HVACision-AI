"""End-to-end API tests using an isolated SQLite database and real auth."""

from __future__ import annotations


def test_health_and_metadata(client):
    assert client.get("/api/health").json()["status"] == "ok"
    assert client.get("/").json()["name"] == "HVACision AI"
    assert "steady-state" in client.get("/api/reference/options").json()["method"]["limits"][0]
    assert "HVACISION-REF" in client.get("/api/reference/options").json()["method"]["reference_version"]


def test_ai_status_reports_unavailable_when_disabled(client):
    status = client.get("/api/ai/status").json()
    assert status["available"] is False


def test_unauthenticated_requests_are_rejected(client, sample_payload):
    assert client.get("/api/projects").status_code == 401
    assert client.post("/api/assessments", json=sample_payload).status_code == 401


def test_project_crud_and_history(client, auth_headers, sample_payload):
    created = client.post(
        "/api/projects",
        headers=auth_headers,
        json={"project_name": "API Project", "building_type": "residential", "location": "Karachi"},
    )
    assert created.status_code == 201
    project_id = created.json()["id"]

    listed = client.get("/api/projects", headers=auth_headers).json()
    assert listed["total"] >= 1
    assert any(p["id"] == project_id for p in listed["items"])

    payload = dict(sample_payload, project_id=project_id)
    assessment = client.post("/api/assessments", headers=auth_headers, json=payload)
    assert assessment.status_code == 201
    calculation_id = assessment.json()["id"]

    detail = client.get(f"/api/projects/{project_id}", headers=auth_headers).json()
    assert detail["project_name"] == "API Project"
    assert any(item["id"] == calculation_id for item in detail["assessments"])

    history = client.get("/api/assessments/history", headers=auth_headers).json()
    assert any(item["id"] == calculation_id for item in history["items"])

    deleted = client.delete(f"/api/projects/{project_id}", headers=auth_headers)
    assert deleted.status_code == 204
    assert client.get(f"/api/projects/{project_id}", headers=auth_headers).status_code == 404


def test_validate_endpoint_flags_missing_field(client, auth_headers, sample_payload):
    payload = dict(sample_payload)
    payload.pop("occupants")
    response = client.post("/api/assessments/validate", headers=auth_headers, json=payload)
    assert response.status_code == 200
    body = response.json()
    assert body["valid"] is False
    assert any(i["field"] == "occupants" for i in body["validation"]["issues"])


def test_invalid_assessment_is_not_calculated(client, auth_headers, sample_payload):
    payload = dict(sample_payload, window_area_m2=200)
    response = client.post("/api/assessments", headers=auth_headers, json=payload)
    assert response.status_code == 422
    assert response.json()["detail"]["valid"] is False


def test_full_workflow(client, auth_headers, sample_payload):
    created = client.post("/api/assessments", headers=auth_headers, json=sample_payload)
    assert created.status_code == 201
    record = created.json()

    assert record["calculation"]["total_load_w"] > 0
    assert record["calculation"]["component_breakdown"]
    assert record["capacity"]["recommended"] is True
    assert record["recommendations"]
    assert all("saving" not in r["description"].lower() for r in record["recommendations"])
    assert record["explanations"]["thermal"]["text"]

    fetched = client.get(f"/api/assessments/{record['id']}", headers=auth_headers).json()
    assert fetched["calculation"]["total_load_w"] == record["calculation"]["total_load_w"]

    exported = client.get(f"/api/assessments/{record['id']}/export", headers=auth_headers)
    assert exported.status_code == 200
    assert exported.json()["id"] == record["id"]

    pdf = client.get(f"/api/assessments/{record['id']}/report", headers=auth_headers)
    assert pdf.status_code == 200
    assert pdf.content.startswith(b"%PDF")
    text = pdf.content.decode("latin-1", errors="ignore")
    assert "Preliminary Cooling-Load Assessment" in text or "HVACision AI" in text

    answer = client.post(
        f"/api/assessments/{record['id']}/ask",
        headers=auth_headers,
        json={"question": "Why is the load high?"},
    )
    assert answer.status_code == 200
    assert "saved calculation" in answer.json()["text"].lower()

    jobs = client.get(f"/api/assessments/{record['id']}/jobs", headers=auth_headers).json()
    assert jobs["mode"] == "sync"
    assert jobs["jobs"] == []


def test_same_inputs_give_same_saved_numbers(client, auth_headers, sample_payload):
    first = client.post("/api/assessments", headers=auth_headers, json=sample_payload).json()
    second = client.post("/api/assessments", headers=auth_headers, json=sample_payload).json()
    assert first["calculation"] == second["calculation"]
    assert first["capacity"] == second["capacity"]


def test_refresh_explanations_returns_consistent_shape(client, auth_headers, sample_payload):
    created = client.post("/api/assessments", headers=auth_headers, json=sample_payload).json()
    refreshed = client.post(f"/api/assessments/{created['id']}/explanations/refresh", headers=auth_headers)
    assert refreshed.status_code == 200
    body = refreshed.json()
    assert body["status"] in {"completed", "pending"}
    assert "explanations" in body


def test_oversized_text_field_is_rejected(client, auth_headers, sample_payload):
    payload = dict(sample_payload, room_name="R" * 500)
    response = client.post("/api/assessments", headers=auth_headers, json=payload)
    assert response.status_code == 422
