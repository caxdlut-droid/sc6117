"""M6 market sizing: bottom-up (customer units × yearly price) first, top-down only to cross-check.

  1. Plan (LLM): geography, the customer unit, one lookup for how many units exist, 0-2 shares that
     narrow it to the reachable market, 0-2 total-market figures, World Bank indicators from a fixed
     list, and labelled assumptions (always som_share). No numbers are taken from the plan except
     the assumptions, which stay labelled as assumptions.
  2. Look up (code + LLM): web search -> pages ranked by source tier (official statistics first) ->
     the LLM quotes the number from the page -> code checks the quote is verbatim in the page and holds
     the number, and parses the number itself. Unverified numbers are dropped.
  3. Yearly price: the median competitor price from M7's band (a quoted price), else the price M7
     recommends, else the plan's 'annual_price' assumption.
  4. Compute (Python): TAM = units × yearly price; SAM = TAM × shares; SOM = SAM × som_share. The
     top-down figure is compared with TAM (consistent within a factor of 3).
Every figure is {value, source_url, assumption, ...} (see figures.py)."""
from __future__ import annotations

from .figures import assumed, computed, parse_amount, quote_ok, sourced
from .prompts import EXTRACT_SYSTEM, SIZING_PLAN_SYSTEM
from .schemas import FoundFigure, SizingPlan
from .sources import WORLD_BANK, tier, world_bank

PAGE_CHARS = 14000


def find_figure(llm, search, fetch, name: str, query: str, geography: str, want_share: bool,
                max_pages: int = 3) -> tuple[dict | None, list[dict]]:
    """(verified figure or None, attempts). Pages are tried best source tier first."""
    attempts = []
    try:
        hits = search(query, 8) or []
    except Exception as e:  # noqa: BLE001
        return None, [{"query": query, "status": f"search failed: {str(e)[:120]}"}]
    hits = sorted(hits, key=lambda h: tier(h["url"]))
    for h in hits[:max_pages]:
        url = h["url"]
        text = fetch(url)
        if not text:
            attempts.append({"url": url, "status": "page not readable"})
            continue
        text = text[:PAGE_CHARS]
        try:
            got = llm.json(FoundFigure, EXTRACT_SYSTEM,
                           f"NUMBER WANTED: {name} ({'a share or percentage' if want_share else 'a count or amount'}) "
                           f"in {geography}\nPAGE {url}\n\n{text}", purpose="m6_extract")
        except Exception as e:  # noqa: BLE001
            attempts.append({"url": url, "status": f"model error: {str(e)[:100]}"})
            continue
        if not got.found:
            attempts.append({"url": url, "status": "not on page"})
            continue
        if not quote_ok(text, got.quote, got.value_text):
            attempts.append({"url": url, "status": "quote not found verbatim on the page (dropped)"})
            continue
        amt = parse_amount(got.value_text)
        if want_share and not amt["percent"]:
            attempts.append({"url": url, "status": f"not a share: {got.value_text!r} (dropped)"})
            continue
        attempts.append({"url": url, "status": "verified"})
        unit = "share" if amt["percent"] else (amt["currency"] or "count")
        return sourced(name, amt["value"], unit, url, got.quote.strip(), year=got.year or None,
                       as_written=got.value_text, source_tier=tier(url)), attempts
    if not hits:
        attempts.append({"query": query, "status": "no search results"})
    return None, attempts


def yearly_price(pricing: dict | None, plan_assumptions: dict) -> dict | None:
    band = (pricing or {}).get("band") or {}
    if band.get("monthly"):
        mid = band["monthly"]["median_figure"]
        return computed("yearly price per customer", band["monthly"]["median"] * 12, mid["unit"],
                        "median competitor price per month × 12", [mid])
    if pricing and pricing.get("price") and pricing["price"].get("period") in ("month", "year"):
        p = pricing["price"]
        return computed("yearly price per customer", p["value"] * (12 if p["period"] == "month" else 1), p["unit"],
                        f"M7 recommended price per {p['period']}" + (" × 12" if p["period"] == "month" else ""), [p])
    return plan_assumptions.get("annual_price")


def market_size(llm, report: dict, search, fetch, pricing: dict | None = None) -> dict:
    idea = report.get("idea") or {}
    user = (f"IDEA\nCustomer: {idea.get('target_customer') or '-'}\nProblem: {idea.get('problem') or '-'}\n"
            f"Solution: {idea.get('solution') or '-'}\n\nWORLD BANK INDICATORS: "
            + "; ".join(f"{k} ({v[0]})" for k, v in WORLD_BANK.items()))
    plan = llm.json(SizingPlan, SIZING_PLAN_SYSTEM, user, purpose="m6_plan")
    geo = plan.geography.strip() or "Singapore"
    assumptions = {}
    for x in plan.assumptions:
        v = x.value / 100 if x.unit == "share" and x.value > 1 else x.value
        assumptions[x.name.strip()] = assumed(x.name.strip(), v, x.unit, x.rationale)
    lookups, notes = [], []

    def look(lk, want_share: bool) -> dict | None:
        fig, attempts = find_figure(llm, search, fetch, lk.name.strip(), lk.query, geo, want_share)
        lookups.append({"name": lk.name.strip(), "query": lk.query, "found": bool(fig), "attempts": attempts})
        if fig:
            return fig
        fb = assumptions.get(lk.name.strip())
        if fb:
            notes.append(f"'{lk.name.strip()}' was not found in a source; the planner's assumption is used.")
        return fb

    units = look(plan.unit_count, False)
    wb = []
    for code in [c for c in dict.fromkeys(plan.world_bank_indicators) if c in WORLD_BANK][:3]:
        got = world_bank(fetch, code, geo)
        if got:
            wb.append(sourced(got["label"], got["value"], got["unit"], got["source_url"], got["quote"],
                              year=got["year"], source_tier=1, indicator=code))
        else:
            lookups.append({"name": WORLD_BANK[code][0], "query": f"World Bank {code} {geo}", "found": False,
                            "attempts": [{"status": "World Bank API returned nothing (or the geography is not in the list)"}]})
    filters = [f for f in (look(lk, True) for lk in plan.sam_filters[:2]) if f]
    topdown = [f for f in (look(lk, False) for lk in plan.topdown[:2]) if f]
    price = yearly_price(pricing, assumptions)
    som_share = assumptions.get("som_share") or assumed("som_share", 0.01, "share",
                                                        "default 1%: the planner gave no capture share")

    tam = sam = som = None
    if units and price:
        tam = computed("TAM", units["value"] * price["value"], price["unit"], "customer units × yearly price",
                       [units, price])
        if filters:
            share = 1.0
            for f in filters:
                share *= f["value"]
            sam = computed("SAM", tam["value"] * share, price["unit"],
                           "TAM × " + " × ".join(f["name"] for f in filters), [tam, *filters])
        else:
            sam = computed("SAM", tam["value"], price["unit"], "TAM (no narrowing share found)", [tam])
            notes.append("No share narrowed the market, so SAM equals TAM.")
        som = computed("SOM", sam["value"] * som_share["value"], price["unit"], "SAM × som_share", [sam, som_share])
    else:
        notes.append("TAM was not computed: " + ("the number of customer units" if not units else "a yearly price")
                     + " is missing (not found and not assumed).")

    cross = None
    td = next((f for f in topdown if f["unit"] not in ("share", "count")), None)
    if tam and td:
        ratio = tam["value"] / td["value"] if td["value"] else float("inf")
        same = td["unit"] == tam["unit"] or "$" in (td["unit"], tam["unit"])
        cross = {"topdown": td, "ratio": round(ratio, 3),
                 "status": "consistent" if 1 / 3 <= ratio <= 3 else "inconsistent",
                 "note": ("" if same else f"currencies differ ({tam['unit']} vs {td['unit']}); compare with care. ")
                 + ("The top-down figure is the whole existing market; a bottom-up TAM far above it usually means the "
                    "price or the unit count is too high, far below means the customer unit is too narrow."
                    if not 1 / 3 <= ratio <= 3 else "Bottom-up and top-down agree within a factor of 3.")}
    elif topdown:
        notes.append("A top-down figure was found but is not a currency amount, so it was not compared.")
    figs = [x for x in [units, price, *filters, som_share, *wb, *topdown] if x]
    return {"geography": geo, "customer_unit": plan.customer_unit.strip(), "units": units, "yearly_price": price,
            "sam_filters": filters, "som_share": som_share, "tam": tam, "sam": sam, "som": som,
            "world_bank": wb, "topdown": topdown, "crosscheck": cross, "lookups": lookups, "notes": notes,
            "sourced": sum(1 for f in figs if not f["assumption"]), "assumptions": sum(1 for f in figs if f["assumption"])}
