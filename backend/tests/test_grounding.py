"""AI grounding guardrail tests (PRD M8 and AC-05.1/AC-05.2)."""

from __future__ import annotations

from app.ai import answer_question, explain_role, run_validation_agent
from app.ai.grounding import allowed_numbers, has_ungrounded_number
from app.engine.validation import validate_input


class FakeClient:
    def __init__(self, text: str) -> None:
        self.text = text

    @property
    def available(self) -> bool:
        return True

    def status(self) -> dict:
        return {"available": True, "provider": "fake"}

    def generate(self, system_prompt: str, user_prompt: str) -> str:
        return self.text


def _record() -> dict:
    return {
        "project": {"project_name": "Demo"},
        "room": {"room_name": "Living Room"},
        "input_snapshot": {"length_m": 6, "occupants": 3},
        "calculation": {
            "sensible_load_w": 900.0,
            "latent_load_w": 100.0,
            "total_load_w": 1000.0,
            "conversions": {"total_kw": 1.0, "total_tr": 0.284},
            "component_breakdown": [
                {"key": "roof", "label": "Roof heat gain", "sensible_w": 600.0,
                 "latent_w": 0.0, "total_w": 600.0}
            ],
            "assumptions": ["Demonstration assumptions"],
            "omissions": [],
        },
        "capacity": {
            "recommended": True,
            "selected_capacity_tr": 1.0,
            "selected_capacity_kw": 3.517,
            "difference_kw": 2.52,
            "difference_pct": 252.0,
            "explanation": "A 1 TR unit was selected.",
        },
        "recommendations": [
            {
                "contributor_label": "Roof heat gain",
                "description": "Improve roof insulation.",
                "priority": 1,
            }
        ],
        "validation": {"valid": True, "issues": []},
    }


def test_allowed_numbers_come_from_saved_record():
    numbers = allowed_numbers(_record())
    assert 1000.0 in numbers
    assert 3.517 in numbers
    assert 999.0 not in numbers


def test_ungrounded_number_detected():
    record = _record()
    assert has_ungrounded_number("The load is 1000 W.", record) is False
    assert has_ungrounded_number("The load is 999 W.", record) is True


def test_model_answer_with_invented_number_falls_back():
    record = _record()
    answer = answer_question(record, "Why is the load high?", FakeClient("The load is 999 W."))
    assert answer["status"] == "guardrail-fallback"
    assert answer["source"] == "deterministic"
    assert "999" not in answer["text"]


def test_model_answer_with_grounded_number_is_used():
    record = _record()
    answer = answer_question(record, "Why is the load high?", FakeClient("The load is 1000 W."))
    assert answer["source"] == "ai-grounded"
    assert answer["text"] == "The load is 1000 W."


def test_all_five_roles_produce_text():
    record = _record()
    for role in ("validation", "thermal", "hvac", "energy", "report"):
        result = explain_role(role, record)
        assert result["text"]
        assert result["role"] == role


def test_validation_agent_never_invents_values(sample_payload):
    payload = dict(sample_payload)
    payload.pop("room_name")
    result = run_validation_agent(validate_input(payload))
    assert result["valid"] is False
    assert any(issue["field"] == "room_name" for issue in result["issues"])
    assert "No calculation was run" in result["text"]
