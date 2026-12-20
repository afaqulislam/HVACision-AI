"""Five grounded agent roles.

Every role reads only from the saved deterministic result. The model is
optional: when it is unavailable, or when it emits a number that is not in
the saved record, the text falls back to a deterministic explanation.
"""

from __future__ import annotations

import json
from typing import Any

from ..engine.validation import ValidationResult
from .client import LLMClient, LLMUnavailable
from .grounding import grounded_or_fallback

ROLE_LABELS = {
    "validation": "Input Validation Agent",
    "thermal": "Thermal Analysis Agent",
    "hvac": "HVAC Recommendation Agent",
    "energy": "Energy Optimization Agent",
    "report": "Report Generation Agent",
}

SYSTEM_PROMPT = """You are the {role} of HVACision AI, a preliminary HVAC decision-support tool.
Answer ONLY from the FACTS JSON provided by the user. Those facts come from a deterministic
engineering calculation saved for this assessment.

Hard rules:
- Use only numeric values that appear in FACTS. Never compute, convert, round, estimate or invent a number.
- If the answer needs a value that is not in FACTS, reply exactly: "That value is not available in the saved calculation and is not estimated."
- Do not claim ASHRAE or ACCA compliance, certified design, or exact energy/cost savings.
- Never change, re-derive or question the engineering numbers.
- Write plain language, at most 120 words, and name the largest contributors when relevant.
"""


def _facts(record: dict[str, Any]) -> str:
    calculation = record.get("calculation") or {}
    capacity = record.get("capacity") or {}
    compact = {
        "project": record.get("project") or {},
        "room": record.get("room") or {},
        "inputs": record.get("input_snapshot") or {},
        "loads": {
            "sensible_load_w": calculation.get("sensible_load_w"),
            "latent_load_w": calculation.get("latent_load_w"),
            "total_load_w": calculation.get("total_load_w"),
            "conversions": calculation.get("conversions") or {},
        },
        "component_breakdown": calculation.get("component_breakdown") or [],
        "assumptions": calculation.get("assumptions") or [],
        "omissions": calculation.get("omissions") or [],
        "capacity": capacity,
        "recommendations": record.get("recommendations") or [],
        "validation": record.get("validation") or {},
    }
    return json.dumps(compact, ensure_ascii=False, separators=(",", ":"))


def _fmt(value: Any, digits: int = 2) -> str:
    if value is None:
        return "not available"
    if isinstance(value, float):
        return f"{value:,.{digits}f}"
    return str(value)


def _fallback(role: str, record: dict[str, Any]) -> str:
    calculation = record.get("calculation") or {}
    capacity = record.get("capacity") or {}
    breakdown = calculation.get("component_breakdown") or []
    top = breakdown[:3]
    top_text = ", ".join(
        f"{item.get('label', item.get('key'))} ({_fmt(item.get('total_w'))} W)" for item in top
    )
    if role == "validation":
        validation = record.get("validation") or {}
        if validation.get("valid"):
            return "All required inputs are present and within their allowed ranges. Missing humidity values, if any, are shown as not provided and were not invented."
        issues = validation.get("issues") or []
        return "Validation found these issues: " + "; ".join(
            f"{issue.get('field')}: {issue.get('message')}" for issue in issues
        ) + ". No calculation was run on invalid input."
    if role == "thermal":
        return (
            f"The saved calculation records a total load of {_fmt(calculation.get('total_load_w'))} W, "
            f"made up of {_fmt(calculation.get('sensible_load_w'))} W sensible and "
            f"{_fmt(calculation.get('latent_load_w'))} W latent. The largest contributors are "
            f"{top_text}. These values come from the deterministic tool and are unchanged."
        )
    if role == "hvac":
        if not capacity.get("recommended"):
            return str(capacity.get("reason", "No capacity recommendation is available."))
        return str(capacity.get("explanation", "Capacity guidance is based on the calculated load."))
    if role == "energy":
        recommendations = record.get("recommendations") or []
        return "Recommendations are ranked by contribution: " + "; ".join(
            f"{rec.get('contributor_label')} - {rec.get('description')}"
            for rec in recommendations[:3]
        ) + ". No exact energy or cost saving is claimed."
    if role == "report":
        project = record.get("project") or {}
        return (
            f"The report for {project.get('project_name', 'this project')} records a calculated "
            f"total cooling load of {_fmt(calculation.get('total_load_w'))} W. It includes inputs "
            "with source labels, the method and assumptions, the load breakdown, capacity "
            "guidance, efficiency recommendations and the preliminary-use limitations."
        )
    return "This role is not supported."


def _complete(
    role: str, record: dict[str, Any], question: str | None, client: LLMClient | None
) -> dict[str, Any]:
    fallback = _fallback(role, record)
    result: dict[str, Any] = {
        "role": role,
        "agent": ROLE_LABELS.get(role, role),
        "text": fallback,
        "source": "deterministic",
        "status": "ok",
    }
    active_client = client or LLMClient()
    if not active_client.available:
        result["status"] = "ai-unavailable"
        result["message"] = active_client.status().get("reason", "AI provider unavailable")
        return result

    user_prompt = f"FACTS:\n{_facts(record)}\n\nUser question: {question or 'Explain this role’s view of the assessment.'}"
    try:
        model_text = active_client.generate(
            SYSTEM_PROMPT.format(role=ROLE_LABELS.get(role, role)), user_prompt
        )
    except LLMUnavailable as exc:
        result["status"] = "ai-unavailable"
        result["message"] = str(exc)
        return result

    safe_text, used_model = grounded_or_fallback(model_text, record, fallback)
    result["text"] = safe_text
    if used_model:
        result["source"] = "ai-grounded"
    else:
        result["status"] = "guardrail-fallback"
        result["message"] = "Model output contained an unsupported number; grounded fallback used."
    return result


def explain_role(role: str, record: dict[str, Any], client: LLMClient | None = None) -> dict[str, Any]:
    """Produce a grounded explanation for one of the five workflow roles."""
    if role not in ROLE_LABELS:
        raise ValueError(f"Unknown agent role: {role}")
    return _complete(role, record, None, client)


def answer_question(
    record: dict[str, Any], question: str, client: LLMClient | None = None
) -> dict[str, Any]:
    """Answer a user question using only the saved calculation record."""
    fallback = _fallback("thermal", record) + (
        " Any value not present in the saved calculation is not available and is not estimated."
    )
    result = _complete("thermal", record, question, client)
    if not result.get("text"):
        result["text"] = fallback
    return result


def run_validation_agent(validation: ValidationResult | dict[str, Any]) -> dict[str, Any]:
    """Input Validation Agent: reports issues, never invents missing values."""
    data = validation.as_dict() if isinstance(validation, ValidationResult) else dict(validation)
    record = {"validation": data}
    explanation = _fallback("validation", record)
    return {
        "role": "validation",
        "agent": ROLE_LABELS["validation"],
        "source": "deterministic-tool",
        "status": "ok",
        "text": explanation,
        "valid": data.get("valid", False),
        "issues": data.get("issues", []),
        "omissions": data.get("omissions", []),
        "error_messages": data.get("error_messages", []),
    }
