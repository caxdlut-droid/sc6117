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


class IdeaExtraction(Strict):
    """The founder's own idea, as stated. null = not said (kept as unknown)."""
    target_customer: str | None
    problem: str | None
    solution: str | None
    follow_up_questions: list[str]


class Translation(Strict):
    english: str


class IdeaClusterMatch(Strict):
    cluster_id: str
    relation: Literal["same_problem", "related", "unrelated"]
    reason: Str(200)


class IdeaMatch(Strict):
    matches: list[IdeaClusterMatch]


# ---------------- M2 Auto-collect: where to search (no facts) ----------------
class SearchPlan(Strict):
    domain: str = Field(description="3-8 English keywords naming the problem area")
    hn_queries: list[str] = Field(description="3-5 short English Hacker News search phrases")
    app_search_terms: list[str] = Field(description="2-4 short English app-store search terms")
    app_category: str = Field(description="one app-store category name, e.g. Books, Finance")
    idea_type: str = Field("app", description="one of: app, b2b, local, hardware, marketplace")
    subreddits: list[str] = Field(default_factory=list, description="2-5 subreddit names without r/")
    stackexchange_sites: list[str] = Field(default_factory=list, description="0-3 sites from the given list")
    web_queries: list[str] = Field(default_factory=list, description="2-4 English web search queries")


# ---------------- M2 Probe: questions the report leaves open (agent step) ----------------
ProbeKind = Literal["segment", "contradiction", "payment", "coverage", "recency"]


class ProbeQuestion(Strict):
    question: str = Field(description="one open question the evidence cannot answer yet")
    kind: ProbeKind
    why: str = Field(description="which numbers in the summary raise the question")
    cluster_ids: list[str] = Field(default_factory=list, description="ids of the pains it is about")
    hn_queries: list[str] = Field(default_factory=list)
    subreddits: list[str] = Field(default_factory=list)
    stackexchange_sites: list[str] = Field(default_factory=list)
    web_queries: list[str] = Field(default_factory=list)


class ProbePlan(Strict):
    questions: list[ProbeQuestion]


class ProbeAnswer(Strict):
    status: Literal["answered", "inconclusive"]
    answer: str = Field(description="2-3 sentences, only what the given items say")
    item_ids: list[str] = Field(description="ids of the items the answer rests on")


# ---------------- M1 Pivot: the M11 direction as a new idea version ----------------
class IdeaPivot(Strict):
    target_customer: str
    problem: str
    solution: str
    changed: str = Field(description="one sentence: what changed from the previous version")


# ---------------- M2 Pain-point miner ----------------
class PainScreen(Strict):
    keep: bool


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
    reason: Str(200)                  # logged for audit
    confidence: Annotated[float, _clamp(0.0, 1.0), Field(ge=0, le=1)]   # logged; not used to filter yet


# ---------------- M3 Evidence scorer ----------------
class ClusterSubject(Strict):
    cluster_id: str
    subject: Literal["problem", "product"]
    reason: Str(200)


class SubjectBatch(Strict):
    items: list[ClusterSubject]


class SignalAnnotation(Strict):
    """Workflow 4.3 'signal_annotation'."""
    emotion_intensity: Annotated[int, Field(ge=1, le=5)]
    emotion_evidence: Str(200)
    payment_signal: PaySignal
    payment_evidence: Str(200)


# ---------------- M4 Fit matcher ----------------
FormFactor = Literal["web_app", "pwa", "telegram_bot", "telegram_mini_app", "native_mobile", "other"]


class MvpProposal(Strict):
    form_factor: FormFactor
    description: Str(300)              # leanest viable MVP, one or two sentences (hypothesis)
    native_required_reason: Str(200)   # why native OS APIs are strictly needed; "" otherwise


class DimensionFit(Strict):
    score: Literal[0, 1, 2, 3, 4]
    cited_from_profile: Str(300)       # exact facts copied from the profile; verified in code
    reasoning: Str(300)


class FitAssessment(Strict):
    mvp_proposal: MvpProposal
    estimated_build_hours: Annotated[int, Field(ge=0)]
    skills: DimensionFit
    budget: DimensionFit
    time: DimensionFit
    channel: DimensionFit
    missing: list[str]


# ---------------- M5 Competitor scan ----------------
class QueryPlan(Strict):
    queries: list[str]


class CompetitorExtraction(Strict):
    category: Literal["direct", "indirect_substitute", "not_relevant"]
    is_relevant_competitor: bool   # serves the pain's core scenario? false -> kept out of the matrix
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


# ---------------- M1 document input (business plan) ----------------
class DocText(Strict):
    value: str | None                # null = the document does not say
    quote: Str(300)                  # verbatim sentence from the document; checked in code


class DocList(Strict):
    values: list[str]
    quote: Str(300)


class DocNumber(Strict):
    value: float | None
    quote: Str(300)


class DocumentExtraction(Strict):
    interests: DocList
    skills: DocList
    budget_sgd: DocNumber
    hours_per_week: DocNumber
    network: DocList
    location: DocText
    target_customer: DocText
    problem: DocText
    solution: DocText
