"""M9 customer landing page and M10 browser pitch deck for the Startup Validator.

Input: a confirmed idea ({"idea_version", "idea": {target_customer, problem, solution}})
and the validation report snapshot it was confirmed with (JSON from m1_m5). Output:
structured content (generate / validate_edit) and HTML (render_landing / render_pitch).
The only requirement on `llm` is a method json(schema, system, user, purpose=...)."""
from __future__ import annotations

from .drafts import landing_draft, pitch_draft
from .style import choose_style
from .common import evidence_index, report_brief
from .landing import check_landing, generate_landing, render_landing
from .pitch import SLIDE_ORDER, check_pitch, generate_pitch, prepare_pitch, render_pitch
from .schemas import LandingContent, LandingOptions, PitchContent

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


def generate_draft(kind: str, confirmed: dict, report: dict) -> dict:
    """Return a usable draft when the model has exhausted its schema retries."""
    idea = confirmed["idea"]
    idx = evidence_index(report)
    if kind == "landing":
        content = check_landing(landing_draft(idea), idx, idea)
    elif kind == "pitch":
        content = prepare_pitch(pitch_draft(idea), idea, report)
    else:
        raise ValueError(f"unknown kind {kind!r}")
    content["checks"].insert(0, "The model returned unusable content. This draft uses the confirmed idea; review before sharing.")
    return content


def validate_edit(kind: str, content: dict, report: dict, idea: dict | None = None) -> dict:
    """A user edit goes through the same schema and checks as generated content.
    Raises pydantic.ValidationError when the edit does not match the schema."""
    idx = evidence_index(report)
    clean = {k: v for k, v in content.items() if k != "checks"}
    if isinstance(clean.get("problem_points"), list):
        clean["problem_points"] = [
            {key: value for key, value in point.items() if key != "unverified"}
            if isinstance(point, dict) else point for point in clean["problem_points"]
        ]
    if kind == "landing":
        options = clean.pop("page_options", None)
        result = check_landing(LandingContent.model_validate(clean).model_dump(), idx, idea or report.get("idea"))
        if options is not None:
            result["page_options"] = LandingOptions.model_validate(options).model_dump()
        return result
    if kind == "pitch":
        return check_pitch(PitchContent.model_validate(clean).model_dump(), idx, idea or report.get("idea"))
    raise ValueError(f"unknown kind {kind!r}; use one of {KINDS}")
