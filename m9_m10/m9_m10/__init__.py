"""M9 customer landing page and M10 browser pitch deck for the Startup Validator.

Input: a confirmed idea ({"idea_version", "idea": {target_customer, problem, solution}})
and the validation report snapshot it was confirmed with (JSON from m1_m5). Output:
structured content (generate / validate_edit) and HTML (render_landing / render_pitch).
The only requirement on `llm` is a method json(schema, system, user, purpose=...)."""
from __future__ import annotations

from .common import evidence_index, report_brief
from .landing import check_landing, generate_landing, render_landing
from .pitch import SLIDE_ORDER, check_pitch, generate_pitch, render_pitch
from .schemas import LandingContent, PitchContent

KINDS = ("landing", "pitch")

__all__ = ["KINDS", "SLIDE_ORDER", "evidence_index", "report_brief", "generate", "validate_edit",
           "render_landing", "render_pitch", "generate_landing", "generate_pitch",
           "check_landing", "check_pitch"]


def generate(llm, kind: str, confirmed: dict, report: dict) -> dict:
    if kind == "landing":
        return generate_landing(llm, confirmed, report)
    if kind == "pitch":
        return generate_pitch(llm, confirmed, report)
    raise ValueError(f"unknown kind {kind!r}; use one of {KINDS}")


def validate_edit(kind: str, content: dict, report: dict) -> dict:
    """A user edit goes through the same schema and checks as generated content.
    Raises pydantic.ValidationError when the edit does not match the schema."""
    idx = evidence_index(report)
    clean = {k: v for k, v in content.items() if k != "checks"}
    for p in clean.get("problem_points", []):
        p.pop("unverified", None)
    if kind == "landing":
        return check_landing(LandingContent.model_validate(clean).model_dump(), idx)
    if kind == "pitch":
        return check_pitch(PitchContent.model_validate(clean).model_dump(), idx)
    raise ValueError(f"unknown kind {kind!r}; use one of {KINDS}")
