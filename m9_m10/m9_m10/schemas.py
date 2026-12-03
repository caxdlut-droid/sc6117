"""Structured output of M9 and M10. The model must return exactly these fields; long
strings are cut to their maximum length instead of being rejected."""
from __future__ import annotations

from typing import Annotated, Literal

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field


def _truncate(n: int):
    return BeforeValidator(lambda v: v[:n] if isinstance(v, str) else v)


def Str(n: int):
    """String with maxLength n; longer model output is cut to n instead of rejected."""
    return Annotated[str, _truncate(n), Field(max_length=n)]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")   # additionalProperties: false


class EvidencePoint(Strict):
    text: Str(300)
    evidence_ids: list[str]          # item ids from the report; checked in code


# ---------------- M9 Landing page ----------------
class Feature(Strict):
    title: Str(60)
    description: Str(200)


class Pricing(Strict):
    text: Str(120)                   # proposed price; always shown as an assumption
    is_assumption: bool


class LandingContent(Strict):
    product_name: Str(60)
    headline: Str(120)
    subheadline: Str(240)
    problem_points: list[EvidencePoint]
    solution: Str(400)
    features: list[Feature]
    pricing: Pricing
    cta_text: Str(40)
    signup_question: Str(160)


# ---------------- M10 Pitch deck ----------------
SlideKey = Literal["problem", "solution", "customer", "competition", "founder_fit", "next_steps"]


class Bullet(Strict):
    text: Str(240)
    evidence_ids: list[str]
    is_assumption: bool


class Slide(Strict):
    key: SlideKey
    title: Str(100)
    bullets: list[Bullet]
    speaker_note: Str(400)


class PitchContent(Strict):
    title: Str(100)
    slides: list[Slide]
