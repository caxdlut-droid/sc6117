"""Structured output of M9 and M10. The model must return exactly these fields; long
strings are cut to their maximum length instead of being rejected."""
from __future__ import annotations

from typing import Annotated, Literal

from .common import safe_source_url

from pydantic import AfterValidator, BaseModel, BeforeValidator, ConfigDict, Field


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


class LandingProblem(EvidencePoint):
    response: Str(260) | None = None


class LandingContent(Strict):
    product_name: Str(60)
    headline: Str(120)
    subheadline: Str(240)
    problem_points: list[LandingProblem]
    solution: Str(400)
    features: list[Feature]
    pricing: Pricing
    cta_text: Str(40)
    signup_question: Str(160)


def _public_url(value: str) -> str:
    if not safe_source_url(value) or value != value.strip():
        raise ValueError("Use an absolute HTTP or HTTPS URL")
    return value


PublicURL = Annotated[str, Field(max_length=2048), AfterValidator(_public_url)]


class PageLink(Strict):
    label: Str(60)
    url: PublicURL


class ProductImage(Strict):
    url: PublicURL
    alt: Str(180)


class Offer(Strict):
    description: Str(160)
    code: Str(40)


class Answer(Strict):
    question: Str(120)
    answer: Str(400)


class LandingOptions(Strict):
    """Publisher-supplied product content, outside the model output schema."""

    announcement: Str(160) = ""
    breadcrumbs: list[PageLink] = Field(default_factory=list, max_length=4)
    hero_image: ProductImage | None = None
    images: list[ProductImage] = Field(default_factory=list, max_length=6)
    product_action: PageLink | None = None
    offer: Offer | None = None
    differentiation: Str(400) = ""
    contact: PageLink | None = None
    faq: list[Answer] = Field(default_factory=list, max_length=6)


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
