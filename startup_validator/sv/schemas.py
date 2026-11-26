"""Pydantic models used as OpenAI structured-output schemas.
Length / range limits are NOT declared here (strict mode support for them varies);
they are enforced in code after parsing."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel

PainType = Literal["cost", "time", "quality", "missing_feature", "usability",
                   "reliability", "trust", "other", "none"]
PaySignal = Literal["explicit_wtp", "current_spend", "workaround", "switching_intent", "none"]


# ---- M1 ----
class ProfileExtraction(BaseModel):
    interests: list[str]
    skills: list[str]
    budget_sgd: int | None
    hours_per_week: float | None
    network: list[str]
    location: str | None
    vague_fields: list[str]
    follow_up_questions: list[str]


# ---- M2 ----
class PainScreen(BaseModel):
    is_complaint: bool


class PainExtraction(BaseModel):
    is_pain_point: bool
    is_sarcasm: bool
    is_one_off_event: bool
    is_rant_only: bool
    pain_summary: str
    quote: str
    pain_type: PainType
    target_user: str
    workaround_mentioned: str | None
    willingness_to_pay_signal: Literal["none", "implicit", "explicit"]
    confidence: float


class ClusterLabel(BaseModel):
    canonical_pain: str
    outlier_ids: list[str]
    reason: str


# ---- M3 ----
class SignalAnnotation(BaseModel):
    emotion_intensity: Literal[1, 2, 3, 4, 5]
    emotion_evidence: str
    payment_signal: PaySignal
    payment_evidence: str


# ---- M4 ----
class DimensionFit(BaseModel):
    score: Literal[0, 1, 2]
    profile_evidence: str   # text copied from the founder profile; verified in code
    reason: str


class FitAssessment(BaseModel):
    skills: DimensionFit
    budget: DimensionFit
    time: DimensionFit
    channel: DimensionFit
    missing: list[str]
    solution_concept: str   # a hypothesis, never treated as evidence
    mvp_test: str


# ---- M5 ----
class QueryPlan(BaseModel):
    queries: list[str]


class CompetitorExtraction(BaseModel):
    category: Literal["direct", "indirect_substitute", "not_relevant"]
    name: str
    one_liner: str
    target_user: str
    features: list[str]
    pricing_quote: str      # verbatim from the page snapshot, or ""
    price_model: Literal["free", "freemium", "subscription", "one_time",
                         "usage", "contact_sales", "unknown"]
    pricing_summary: str


class GapItem(BaseModel):
    gap: str
    review_id: str
    quote: str


class GapAnalysis(BaseModel):
    gaps: list[GapItem]


# ---- M9 / M10 (shared) ----
class CitedLine(BaseModel):
    text: str
    fact_ids: list[str]     # ids from the ledger; checked in code


# ---- M9 ----
class PriceOption(BaseModel):
    label: str
    price_sgd: float | None   # None only for a free tier
    period: Literal["month", "year", "one_time", "free"]
    description: str


class LandingCopy(BaseModel):
    product_name: str
    headline: CitedLine
    subheadline: CitedLine
    problem_points: list[CitedLine]
    solution_points: list[CitedLine]
    price_options: list[PriceOption]
    price_rationale: CitedLine
    cta: str


# ---- M10 ----
SlideKey = Literal["problem", "evidence", "solution", "why_us", "competition",
                   "business_model", "traction", "next_steps"]


class PitchSlide(BaseModel):
    key: SlideKey
    title: str
    claims: list[CitedLine]


class PitchDeck(BaseModel):
    company_name: str
    one_liner: CitedLine
    slides: list[PitchSlide]
