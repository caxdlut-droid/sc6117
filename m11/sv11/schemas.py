"""Request and response contracts of the M11 service (exported to contracts/ as JSON Schema).

Verdicts are proceed / pivot / drop. There is no "insufficient evidence" verdict; weak
evidence shows as low confidence."""
from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

Verdict = Literal["proceed", "pivot", "drop"]
Confidence = Literal["low", "medium", "high"]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


# ---------------- request ----------------
class AdviceIn(Strict):
    report: dict = Field(description="The M1-M5 report snapshot: the 'report' field of GET /api/reports/{id}")
    report_id: Optional[str] = Field(None, description="M1-M5 report id, stored with the advice for tracing")
    refresh: bool = Field(False, description="Ignore a saved advice for the same report (LLM answers stay cached)")


# ---------------- response ----------------
class Point(Strict):
    claim: str
    evidence_ids: list[str]


class EvidenceItem(Strict):
    id: str
    type: str
    source: str
    date: Optional[str] = None
    text: str
    original: Optional[str] = None
    url: Optional[str] = None


class RunOut(Strict):
    run: int
    verdict: Optional[Verdict]
    raw_confidence: Optional[Confidence]
    confidence: Optional[Confidence]
    valid: bool
    retried: bool
    errors: list[str]
    fabricated_ids: list[str]
    gate_notes: list[str]
    prompt_tokens: int
    completion_tokens: int
    cache_hit: bool


class Agreement(Strict):
    runs: int = Field(description="valid runs that voted")
    majority: int = Field(description="runs that chose the returned verdict")
    votes: dict[str, int]
    has_majority: bool


class Meta(Strict):
    prompt_version: str
    converter_version: str
    model: str
    temperature: float
    runs_requested: int
    created_at: str
    prompt_tokens: int
    completion_tokens: int
    features: dict


class AdviceOut(Strict):
    advice_id: str
    report_id: Optional[str]
    verdict: Verdict
    confidence: Confidence
    agreement: Agreement
    reasons: list[Point]
    counter_evidence: list[Point]
    pivot_target: Optional[str]
    pivot_evidence_ids: list[str]
    key_gaps: list[str]
    next_steps: list[str]
    gate_notes: list[str] = Field(description="confidence gates (G1-G3) applied to the returned run")
    service_notes: list[str] = Field(description="service rules applied after the vote, e.g. confidence capped by disagreement")
    idea: str
    evidence: list[EvidenceItem] = Field(description="the converted input; every cited id is one of these")
    runs: list[RunOut]
    meta: Meta
