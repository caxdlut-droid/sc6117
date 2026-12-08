SIZING_PLAN_SYSTEM = """You plan a market-size estimate for a startup idea. You decide only WHAT to look up
and which values must be assumed; Python fetches the pages and does every calculation.
Return json with:
- geography: the first market (default Singapore unless the idea names another place).
- customer_unit: what one paying customer is (household, student, small clinic ...).
- unit_count: {name, query}: a web search query that finds the official or published number of those
  customer units in the geography (prefer the national statistics office, e.g. SingStat, data.gov.sg).
- world_bank_indicators: 0-3 codes from WORLD BANK INDICATORS that help (e.g. population) - only if relevant.
- sam_filters: 0-2 {name, query} for shares that narrow all units to the ones the product can reach
  (e.g. 'share of households with a smartphone'); each must be a share that can be looked up.
- topdown: 0-2 {name, query} for the total yearly spending or revenue of the existing market, used only to
  cross-check the bottom-up estimate.
- assumptions: values nobody publishes, each {name, value, unit, rationale}. Always include
  'som_share' (share of the reachable market the startup can win in 3 years, unit 'share'). Add a fallback
  for the unit count and for every sam filter, named exactly like the lookup, used only if the lookup finds
  nothing. Add 'annual_price' (what one customer unit would pay per year) only as a fallback: prices come
  from the competitor scan when it has any.
State no facts; numbers in assumptions are guesses and will be shown as assumptions."""

EXTRACT_SYSTEM = """You read ONE web page and look for ONE number. Return json:
- found: true only if the page states this number for the requested geography.
- value_text: the number exactly as written (keep units words like 'million' and '%').
- year: the year it refers to, '' if not stated.
- quote: one sentence or table row copied verbatim from the page that contains value_text.
Do not compute, convert or round. If the page does not state it, found=false and empty strings."""

MODEL_SYSTEM = """You compare business models for a startup idea using ONLY the competitor prices and payment
signals given. Python computes the price band and unit economics; you choose and explain.
Return json with:
- models: exactly four entries, one per model (subscription, one_time, commission, freemium):
  fit strong / possible / weak, a one-sentence reason, evidence = competitor names from the list
  or 'payment signals'.
- recommended: the best model.
- price, price_period: the list price you recommend (month, year, one_time, or percent_of_transaction
  for commission). Stay inside the competitor price band unless you say why in price_rationale.
- assumptions: {name, value, unit, rationale} for cac (cost to acquire one paying customer, currency),
  monthly_churn (share), gross_margin (share); add paid_conversion (share) for freemium, and
  avg_transaction (currency) and transactions_per_month for commission. These are guesses and will be
  labelled as assumptions."""
