"""Pydantic models for every LLM output. DeepSeek's JSON mode guarantees valid JSON but
not a schema, so the schema below is (1) shown to the model in the system prompt and
(2) enforced in code after the call; a non-conforming answer is retried once.

M2-A, M2-B and M3-A mirror the JSON Schemas in workflow section 4 field for field
(additionalProperties=false, enums, maxLength, numeric ranges)."""
from __future__ import annotations

from typing import Annotated, Literal

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field


def _truncate(n: int):
    return BeforeValidator(lambda v: v[:n] if isinstance(v, str) else v)


def _clamp(lo: float, hi: float):
    return BeforeValidator(lambda v: min(hi, max(lo, float(v)))
                           if isinstance(v, (int, float)) and not isinstance(v, bool) else v)


def Str(n: int):
    """String with maxLength n; longer model output is cut to n instead of rejected."""
    return Annotated[str, _truncate(n), Field(max_length=n)]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")   # additionalProperties: false


PainType = Literal["cost", "time", "quality", "missing_feature", "usability",
                   "reliability", "trust", "other", "none"]
PaySignal = Literal["explicit_wtp", "current_spend", "workaround", "switching_intent", "none"]


# ---------------- M1 Founder profile ----------------
class ProfileExtraction(Strict):
    interests: list[str]
    skills: list[str]
    budget_sgd: float | None
    hours_per_week: float | None
    network: list[str]
    location: str | None
    vague_fields: list[str]
    follow_up_questions: list[str]


# ---------------- M2 Pain-point miner ----------------
class PainScreen(Strict):
    is_complaint: bool


class PainExtraction(Strict):
    """Workflow 4.1 'pain_extraction'."""
    is_pain_point: bool
    pain_summary: Str(200)
    quote: Str(300)
    pain_type: PainType
    target_user: Str(100)
    workaround_mentioned: str | None
    willingness_to_pay_signal: Literal["none", "implicit", "explicit"]
    confidence: Annotated[float, _clamp(0.0, 1.0), Field(ge=0, le=1)]


class ClusterLabel(Strict):
    """Workflow 4.2 'cluster_label'."""
    canonical_pain: Str(200)
    outlier_ids: list[str]
    reason: Str(200)


class MergeDecision(Strict):
    """Second pass: are two already-named clusters the same root problem?"""
    is_same_problem: bool
    merged_canonical_pain: Str(300)   # "" unless is_same_problem; <= 25 words (checked in code)


# ---------------- M3 Evidence scorer ----------------
class SignalAnnotation(Strict):
    """Workflow 4.3 'signal_annotation'."""
    emotion_intensity: Annotated[int, Field(ge=1, le=5)]
    emotion_evidence: Str(200)
    payment_signal: PaySignal
    payment_evidence: Str(200)


# ---------------- M4 Fit matcher ----------------
class DimensionFit(Strict):
    requirement: Str(300)        # what an MVP for THIS pain needs on this dimension (hypothesis)
    score: Literal[0, 1, 2, 3, 4]
    profile_evidence: Str(300)   # copied from the founder profile; verified in code
    reason: Str(300)


class FitAssessment(Strict):
    skills: DimensionFit
    budget: DimensionFit
    time: DimensionFit
    channel: DimensionFit
    missing: list[str]
    solution_concept: Str(300)   # a hypothesis used for M5 search, never evidence


# ---------------- M5 Competitor scan ----------------
class QueryPlan(Strict):
    queries: list[str]


class CompetitorExtraction(Strict):
    category: Literal["direct", "indirect_substitute", "not_relevant"]
    name: Str(120)
    target_user: Str(200)
    features: list[str]
    pricing_quote: Str(300)      # verbatim from the snapshot, or ""
    price_model: Literal["free", "freemium", "subscription", "one_time",
                         "usage", "contact_sales", "unknown"]
    price: Str(200)              # short summary, e.g. "S$12/month"; "not published" if none


class FeatureGroup(Strict):
    name: Str(60)
    raw_features: list[str]      # must be copied from the input list; checked in code


class FeatureGroups(Strict):
    groups: list[FeatureGroup]


class GapItem(Strict):
    gap: Str(200)
    review_id: str
    quote: Str(300)


class GapAnalysis(Strict):
    gaps: list[GapItem]
