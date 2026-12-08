"""M7 business model & pricing.

  1. Price band (code): every competitor price comes from M5's verbatim pricing quote; Python parses
     the amounts and periods and computes min / median / max per kind (monthly, one-time, in-app item).
  2. Payment signals (code): M3's payment breakdown of the selected pains.
  3. Model comparison (LLM): subscription / one-time / commission / freemium, a recommendation and a
     list price, plus labelled assumptions (CAC, churn, margin ...). Evidence names are checked.
  4. Unit economics (code): monthly revenue per customer, LTV, LTV/CAC, payback.
  5. Consistency checks against the competitor benchmark (code)."""
from __future__ import annotations

import re
import statistics

from .figures import assumed, computed, fmt, sourced
from .prompts import MODEL_SYSTEM
from .schemas import BusinessModelChoice

MODELS = ("subscription", "one_time", "commission", "freemium")
MONEY = re.compile(r"(?P<cur>S\$|US\$|RM|€|£|\$)\s?(?P<a>\d+(?:,\d{3})*(?:\.\d+)?)"
                   r"|(?P<b>\d+(?:,\d{3})*(?:\.\d+)?)\s?(?P<cur2>SGD|USD|MYR|EUR|GBP)\b", re.I)
PERIOD = (("month", r"/\s?mo\b|/\s?month|per month|a month|monthly|每月|/月"),
          ("year", r"/\s?yr\b|/\s?year|per year|a year|annual|annually|yearly|每年|/年"),
          ("week", r"/\s?wk\b|/\s?week|per week|weekly"),
          ("per_item", r"per item|in-app"),
          ("one_time", r"one[- ]time|lifetime|once|buy once|一次性"))
DEFAULTS = {"cac": (20.0, "currency", "default: a low-cost student-founder channel; replace with a real test"),
            "monthly_churn": (0.06, "share", "default: typical early consumer subscription churn"),
            "gross_margin": (0.8, "share", "default: software margin after app-store / payment fees"),
            "paid_conversion": (0.04, "share", "default: freemium free-to-paid conversion"),
            "avg_transaction": (30.0, "currency", "default"),
            "transactions_per_month": (1.0, "count", "default")}


def _cur(code: str | None) -> str:
    c = (code or "").upper()
    return {"S$": "SGD", "US$": "USD", "RM": "MYR", "€": "EUR", "£": "GBP"}.get(c, c or "$")


def parse_prices(quote: str) -> list[dict]:
    """Amounts in a verbatim pricing quote, each with currency and period (from the words after it)."""
    out = []
    for m in MONEY.finditer(quote or ""):
        amount = float((m.group("a") or m.group("b")).replace(",", ""))
        # the words of this price only: stop at the next price or separator
        after = re.split(r"[;,]| or |\$|€|£|\bsgd\b|\busd\b", quote[m.end():m.end() + 40].lower())[0]
        before = re.split(r"[;,.]| or ", quote[max(0, m.start() - 30):m.start()].lower())[-1]
        period = next((name for name, rx in PERIOD if re.search(rx, after)), None)
        if period is None:
            period = next((name for name, rx in PERIOD if re.search(rx, before)), "unknown")
        out.append({"amount": amount, "currency": _cur(m.group("cur") or m.group("cur2")), "period": period,
                    "text": m.group(0)})
    return out


def competitors(report: dict) -> list[dict]:
    seen, out = set(), []
    for p in report.get("pains") or []:
        for c in p.get("competitors") or []:
            if c.get("category") == "not_relevant" or c.get("is_relevant_competitor") is False:
                continue
            key = (c.get("name") or "").strip().lower()
            if not key or key in seen:
                continue
            seen.add(key)
            quote = c.get("pricing_quote") if c.get("price_verified") else ""
            out.append({"name": c["name"].strip(), "source_url": c.get("source_url") or c.get("url"),
                        "price_model": c.get("price_model", "unknown"), "quote": quote or "",
                        "prices": parse_prices(quote or "")})
    return out


def _stats(figs: list[dict]) -> dict | None:
    if not figs:
        return None
    vals = sorted(f["value"] for f in figs)
    med = statistics.median(vals)
    mid = min(figs, key=lambda f: abs(f["value"] - med))      # the competitor price closest to the median
    return {"n": len(vals), "min": vals[0], "median": med, "max": vals[-1], "median_figure": mid,
            "figures": figs}


def price_band(report: dict) -> dict:
    comps = competitors(report)
    monthly, one_time, in_app, currencies = [], [], [], []
    for c in comps:
        for pr in c["prices"]:
            if pr["amount"] <= 0:
                continue
            currencies.append(pr["currency"])
            base = dict(source_url=c["source_url"], quote=c["quote"], competitor=c["name"],
                        currency=pr["currency"], as_written=pr["text"])
            if pr["period"] in ("month", "year", "week"):
                per_month = pr["amount"] * {"month": 1, "year": 1 / 12, "week": 52 / 12}[pr["period"]]
                monthly.append(sourced(f"{c['name']} price per month", round(per_month, 2), pr["currency"],
                                       period=pr["period"], **base))
            elif pr["period"] == "one_time":
                one_time.append(sourced(f"{c['name']} one-time price", pr["amount"], pr["currency"], **base))
            elif pr["period"] == "per_item" or c["price_model"] == "freemium":
                in_app.append(sourced(f"{c['name']} in-app item price", pr["amount"], pr["currency"], **base))
    free = [c for c in comps if c["price_model"] in ("free", "freemium")
            or any(p["amount"] == 0 for p in c["prices"])]
    return {"competitors": comps, "monthly": _stats(monthly), "one_time": _stats(one_time),
            "in_app": _stats(in_app), "free_share": round(len(free) / len(comps), 3) if comps else None,
            "currency": max(set(currencies), key=currencies.count) if currencies else None}


def payment_signals(report: dict) -> dict:
    tot = {"already_paying": 0, "stated_wtp": 0, "indirect": 0, "none": 0, "authors": 0}
    for p in report.get("pains") or []:
        pb = (p.get("score") or {}).get("payment_breakdown") or {}
        for k in ("already_paying", "stated_wtp", "indirect", "none"):
            tot[k] += pb.get(k, 0)
        tot["authors"] += (p.get("score") or {}).get("n_authors", 0)
    return tot


def _brief(report: dict, band: dict, signals: dict) -> str:
    idea = report.get("idea") or {}
    L = [f"IDEA\nCustomer: {idea.get('target_customer') or '-'}\nProblem: {idea.get('problem') or '-'}\n"
         f"Solution: {idea.get('solution') or '-'}", "", "COMPETITORS (prices quoted from their pages)"]
    for c in band["competitors"]:
        L.append(f"- {c['name']} [{c['price_model']}]: " + (f"\"{c['quote']}\"" if c["quote"] else "no published price"))
    for k in ("monthly", "one_time", "in_app"):
        st = band[k]
        if st:
            L.append(f"PRICE BAND {k}: min {st['min']}, median {st['median']}, max {st['max']} "
                     f"({st['n']} prices, {band['currency']})")
    if band["free_share"] is not None:
        L.append(f"Free or freemium competitors: {band['free_share'] * 100:.0f}%")
    L.append(f"\nPAYMENT SIGNALS (independent authors, summed over the selected pains): already paying "
             f"{signals['already_paying']}, would pay {signals['stated_wtp']}, indirect {signals['indirect']}, "
             f"none {signals['none']}")
    return "\n".join(L)


def _check(name: str, status: str, detail: str) -> dict:
    return {"check": name, "status": status, "detail": detail}


def unit_economics(model: str, price: float, period: str, a: dict) -> dict:
    """All computed in Python from the price and the (labelled) assumptions."""
    margin, churn, cac = a["gross_margin"], a["monthly_churn"], a["cac"]
    if model == "commission":
        rev = computed("monthly revenue per customer", a["avg_transaction"]["value"] * price / 100
                       * a["transactions_per_month"]["value"], "currency",
                       "avg_transaction × take rate × transactions_per_month",
                       [a["avg_transaction"], a["transactions_per_month"], a["price"]])
    elif period == "one_time":
        rev = None
    else:
        per_month = price / 12 if period == "year" else price
        inputs = [a["price"]]
        if model == "freemium":
            per_month *= a["paid_conversion"]["value"]
            inputs.append(a["paid_conversion"])
        rev = computed("monthly revenue per customer", per_month, "currency",
                       "price per month" + (" × paid_conversion" if model == "freemium" else ""), inputs)
    if rev is None:          # one-time purchase: lifetime value is one sale
        ltv = computed("LTV", price * margin["value"], "currency", "price × gross_margin", [a["price"], margin])
        payback = None
    else:
        ltv = computed("LTV", rev["value"] * margin["value"] / max(churn["value"], 1e-6), "currency",
                       "monthly revenue × gross_margin / monthly_churn", [rev, margin, churn])
        gm = rev["value"] * margin["value"]
        payback = computed("payback months", cac["value"] / gm if gm else float("inf"), "months",
                           "cac / (monthly revenue × gross_margin)", [cac, rev, margin])
    ratio = computed("LTV / CAC", ltv["value"] / cac["value"] if cac["value"] else float("inf"), "ratio",
                     "LTV / cac", [ltv, cac])
    return {"monthly_revenue": rev, "ltv": ltv, "ltv_cac": ratio, "payback_months": payback}


def business_model(llm, report: dict) -> dict:
    band, signals = price_band(report), payment_signals(report)
    choice = llm.json(BusinessModelChoice, MODEL_SYSTEM, _brief(report, band, signals), purpose="m7_model")
    names = {c["name"].lower(): c["name"] for c in band["competitors"]}
    by_model = {}
    for m in choice.models:
        if m.model in by_model:
            continue
        ev = [names[e.strip().lower()] for e in m.evidence if e.strip().lower() in names]
        ev += ["payment signals"] if any(e.strip().lower() == "payment signals" for e in m.evidence) else []
        by_model[m.model] = {"model": m.model, "fit": m.fit, "reason": m.reason.strip(), "evidence": ev,
                             "dropped_evidence": [e for e in m.evidence if e.strip().lower() not in names
                                                  and e.strip().lower() != "payment signals"]}
    for m in MODELS:
        by_model.setdefault(m, {"model": m, "fit": "weak", "reason": "not assessed by the model", "evidence": [],
                                "dropped_evidence": []})
    cur = band["currency"] or "currency"
    a = {x.name.strip().lower(): assumed(x.name.strip().lower(), x.value, x.unit, x.rationale) for x in choice.assumptions}
    for k, (v, unit, why) in DEFAULTS.items():
        a.setdefault(k, assumed(k, v, cur if unit == "currency" else unit, why, default=True))
    for k in ("monthly_churn", "gross_margin", "paid_conversion"):     # shares given as percentages
        if a[k]["value"] > 1:
            a[k]["value"] /= 100
    rec, price, period = choice.recommended, max(0.0, choice.price), choice.price_period
    a["price"] = assumed("recommended price", price, "%" if period == "percent_of_transaction" else cur,
                         choice.price_rationale.strip(), period=period)
    econ = unit_economics(rec, price, period, a)

    checks = []
    st = band["monthly"] if period in ("month", "year") else band["one_time"] if period == "one_time" else None
    if rec == "freemium" and period in ("month", "year") and not st:
        st = band["in_app"]
    if period == "percent_of_transaction":
        checks.append(_check("price vs competitors", "info", "commission: no competitor take rates in the scan"))
    elif not st:
        checks.append(_check("price vs competitors", "info", "no comparable competitor price was found"))
    else:
        p = price / 12 if period == "year" else price
        lo, hi = st["min"] * 0.5, st["max"] * 1.5
        ok = lo <= p <= hi
        checks.append(_check("price vs competitors", "ok" if ok else "warn",
                             f"{fmt(p, cur)} {'per month' if period in ('month', 'year') else 'one-time'} vs band "
                             f"{fmt(st['min'], cur)}–{fmt(st['max'], cur)} (median {fmt(st['median'], cur)}, "
                             f"{st['n']} prices); accepted range 0.5×min–1.5×max"))
    used = {c["price_model"] for c in band["competitors"]}
    if band["competitors"]:
        checks.append(_check("model used by competitors", "ok" if rec in used else "info",
                             f"{rec} is used by {sum(c['price_model'] == rec for c in band['competitors'])} of "
                             f"{len(band['competitors'])} competitors"))
    paying = signals["already_paying"] + signals["stated_wtp"]
    if rec in ("subscription", "one_time") and paying == 0:
        checks.append(_check("payment signals", "warn", "no author is paying or says they would pay, but the "
                                                        "recommendation charges everyone"))
    else:
        checks.append(_check("payment signals", "ok" if paying else "info",
                             f"{paying} authors pay or would pay; {signals['indirect']} indirect signals"))
    if band["free_share"] is not None and band["free_share"] >= 0.5 and rec == "subscription":
        checks.append(_check("free competitors", "warn", f"{band['free_share'] * 100:.0f}% of competitors are free "
                                                         "or freemium; a paid-only product must beat them clearly"))
    r = econ["ltv_cac"]["value"]
    checks.append(_check("LTV / CAC", "ok" if r >= 3 else "warn" if r >= 1 else "fail",
                         f"{r:.1f} (3 or more is healthy; built on assumptions)" if r != float("inf") else "CAC is 0"))
    return {"band": band, "payment_signals": signals, "models": [by_model[m] for m in MODELS],
            "recommended": rec, "price": a["price"], "assumptions": {k: v for k, v in a.items() if k != "price"},
            "unit_economics": econ, "checks": checks}
