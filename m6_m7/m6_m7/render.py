"""Markdown for the report and the page. Every number shows where it came from:
a link and the quote, 'assumption' with the reason, or the formula it was computed with."""
from __future__ import annotations

from .figures import fmt


def _cell(x) -> str:
    return str(x if x is not None else "-").replace("|", "\\|").replace("\n", " ")


def _origin(f: dict) -> str:
    if f.get("formula"):
        return f"computed: {f['formula']}" + (" (uses assumptions)" if f["assumption"] else "")
    if f["assumption"]:
        return f"**assumption** ({'default; ' if f.get('default') else ''}{f.get('rationale') or 'no source'})"
    yr = f" ({f['year']})" if f.get("year") else ""
    return f"[source]({f['source_url']}){yr}: \"{_cell(f.get('quote'))}\""


def _row(f: dict | None, label: str | None = None) -> str:
    if not f:
        return f"| {label or '-'} | - | not available |"
    return f"| {_cell(label or f['name'])} | {fmt(f['value'], f['unit'])} | {_origin(f)} |"


def sizing_markdown(r: dict) -> str:
    L = [f"## Market size (M6): {r['geography']}, customer unit: {r['customer_unit']}", "",
         f"Bottom-up: customer units × yearly price, narrowed to the reachable market. "
         f"{r['sourced']} figure(s) from sources, {r['assumptions']} assumption(s). Python did every calculation; "
         "numbers without a source are marked **assumption**.", "",
         "| figure | value | origin |", "|---|---|---|",
         _row(r["tam"], "TAM"), _row(r["sam"], "SAM"), _row(r["som"], "SOM"),
         _row(r["units"], "customer units"), _row(r["yearly_price"], "yearly price per customer")]
    L += [_row(f) for f in r["sam_filters"]] + [_row(r["som_share"], "SOM share")]
    L += [_row(f) for f in r["world_bank"]]
    if r["crosscheck"]:
        c = r["crosscheck"]
        L += ["", f"**Top-down cross-check: {c['status']}.** Bottom-up TAM is {c['ratio']}× the top-down figure "
                  f"({fmt(c['topdown']['value'], c['topdown']['unit'])}, [source]({c['topdown']['source_url']})). {c['note']}"]
    elif r["topdown"]:
        L += ["", "Top-down figures found: " + "; ".join(f"{f['name']} {fmt(f['value'], f['unit'])}" for f in r["topdown"])]
    else:
        L += ["", "No top-down figure was found to cross-check the estimate."]
    for n in r["notes"]:
        L.append(f"- {n}")
    miss = [lk for lk in r["lookups"] if not lk["found"]]
    if miss:
        L += ["", "Lookups without a verified number: " + "; ".join(
            f"{lk['name']} ({', '.join(a['status'] for a in lk['attempts'][:3]) or 'no attempt'})" for lk in miss)]
    return "\n".join(L) + "\n"


def pricing_markdown(r: dict) -> str:
    b, s = r["band"], r["payment_signals"]
    cur = b["currency"] or ""
    L = ["## Business model & pricing (M7)", ""]
    L += ["**Competitor price band** (parsed by code from the prices quoted on competitor pages):", "",
          "| kind | n | min | median | max |", "|---|---|---|---|---|"]
    for k, label in (("monthly", "per month (yearly / weekly converted)"), ("one_time", "one-time"),
                     ("in_app", "in-app item")):
        st = b[k]
        L.append(f"| {label} | {st['n']} | {fmt(st['min'], cur)} | {fmt(st['median'], cur)} | {fmt(st['max'], cur)} |"
                 if st else f"| {label} | 0 | - | - | - |")
    if b["free_share"] is not None:
        L.append(f"\nFree or freemium competitors: {b['free_share'] * 100:.0f}% of {len(b['competitors'])}.")
    L += ["", f"**Payment signals (M3, selected pains):** already paying {s['already_paying']}, would pay "
              f"{s['stated_wtp']}, indirect {s['indirect']}, none {s['none']}.", "",
          "| model | fit | why | evidence |", "|---|---|---|---|"]
    for m in r["models"]:
        star = " (recommended)" if m["model"] == r["recommended"] else ""
        L.append(f"| {m['model']}{star} | {m['fit']} | {_cell(m['reason'])} | {_cell(', '.join(m['evidence']) or '-')} |")
    p = r["price"]
    period = {"month": "per month", "year": "per year", "one_time": "one-time",
              "percent_of_transaction": "of each transaction"}[p["period"]]
    L += ["", f"**Recommended: {r['recommended']} at {fmt(p['value'], p['unit'])} {period}** "
              f"(a proposal, not a sourced fact: {_cell(p.get('rationale'))}).", "",
          "**Unit economics** (Python, from the price and the assumptions below):", "",
          "| figure | value | origin |", "|---|---|---|"]
    e = r["unit_economics"]
    for k in ("monthly_revenue", "ltv", "ltv_cac", "payback_months"):
        if e.get(k):
            L.append(_row(e[k]))
    L += [_row(a) for a in r["assumptions"].values()]
    L += ["", "**Consistency checks**", ""] + [f"- {c['status'].upper()}: {c['check']}: {c['detail']}" for c in r["checks"]]
    return "\n".join(L) + "\n"
