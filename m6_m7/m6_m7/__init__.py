"""M6 market sizing and M7 business model & pricing for the Startup Validator.

Input: the validation report snapshot (JSON from m1_m5; uses idea, pains[].score.payment_breakdown and
pains[].competitors with M5's verbatim pricing quotes). The LLM only plans, quotes numbers from pages and
proposes labelled assumptions; Python parses and computes every number. The only requirement on `llm` is
json(schema, system, user, purpose=...); M6 also needs search(query, n) and fetch(url) callables.

    pricing = business_model(llm, report)                 # M7 (no network)
    sizing = market_size(llm, report, search, fetch, pricing)   # M6, uses M7's competitor price band"""
from .figures import parse_amount, quote_ok
from .pricing import business_model, parse_prices, price_band, unit_economics
from .render import pricing_markdown, sizing_markdown
from .sizing import find_figure, market_size

__all__ = ["business_model", "market_size", "price_band", "parse_prices", "unit_economics", "find_figure",
           "parse_amount", "quote_ok", "pricing_markdown", "sizing_markdown"]
