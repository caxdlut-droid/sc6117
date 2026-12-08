"""LLM output schemas. The LLM plans searches, quotes numbers and proposes labelled assumptions;
it never computes a market size, a price band or unit economics (Python does)."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Lookup(Strict):
    name: str = Field(description="short name of the quantity, e.g. 'resident households'")
    query: str = Field(description="English web search query for an official or published figure")


class Assumption(Strict):
    name: str
    value: float
    unit: str = Field(description="'share' for fractions 0-1, otherwise e.g. 'SGD', 'months'")
    rationale: str


# ---------------- M6 market sizing ----------------
class SizingPlan(Strict):
    geography: str = Field(description="country or city of the first market, e.g. Singapore")
    customer_unit: str = Field(description="what one paying customer is: 'household', 'university student', 'clinic'")
    unit_count: Lookup = Field(description="how many customer units exist in the geography")
    world_bank_indicators: list[str] = Field(default_factory=list, description="codes from the given list, 0-3")
    sam_filters: list[Lookup] = Field(default_factory=list, description="0-2 shares narrowing TAM to the reachable market")
    topdown: list[Lookup] = Field(default_factory=list, description="0-2 total market spending / revenue figures")
    assumptions: list[Assumption] = Field(default_factory=list, description="values that cannot be looked up")


class FoundFigure(Strict):
    found: bool
    value_text: str = Field(description="the number exactly as written on the page, e.g. '1.37 million', '87%'")
    year: str = Field(description="year the figure refers to, '' if not stated")
    quote: str = Field(description="the sentence or table row from the page, verbatim, containing value_text")


# ---------------- M7 business model & pricing ----------------
ModelName = Literal["subscription", "one_time", "commission", "freemium"]


class ModelFit(Strict):
    model: ModelName
    fit: Literal["strong", "possible", "weak"]
    reason: str
    evidence: list[str] = Field(description="competitor names from the list, or 'payment signals'")


class BusinessModelChoice(Strict):
    models: list[ModelFit]
    recommended: ModelName
    price: float = Field(description="list price of the recommended model (percent for commission, 0-100)")
    price_period: Literal["month", "year", "one_time", "percent_of_transaction"]
    price_rationale: str
    assumptions: list[Assumption] = Field(description="cac, monthly_churn, gross_margin and, if needed, "
                                                      "paid_conversion, avg_transaction, transactions_per_month")
