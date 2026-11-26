"""M9 Landing page. The LLM writes copy against the fact ledger; code checks every line
(cited fact ids must exist, numbers must appear in a cited fact), renders a static HTML
page with an e-mail + test-price form, and logs visits / sign-ups for Evaluation.

Deploy the generated folder to Netlify (drag-and-drop; Netlify Forms collects the
sign-ups) or GitHub Pages with SV_FORM_ACTION pointing at a form service such as
Formspree. A `--baseline` variant writes the same page from the pain point alone, with
no evidence, for the "system vs plain LLM" comparison."""
from __future__ import annotations

import html
import json
import re
from datetime import datetime, timezone
from pathlib import Path

from .config import Settings
from .core.claims import Fact, audit, check_claim
from .db import Database
from .ledger import build_ledger, load_idea
from .llm import LLM
from .prompts import M9_BASELINE_SYSTEM, M9_LANDING_SYSTEM
from .schemas import LandingCopy

OUT_DIR = Path("outputs/landing")


def ledger_prompt(facts: list[Fact]) -> str:
    return "\n".join(f"[{f.id}] ({f.kind}) {f.text}" for f in facts)


def _price_ok(price: float | None, period: str) -> bool:
    return (period == "free" and not price) or (price is not None and 0 < price < 100000)


def verify_copy(copy: LandingCopy, ledger: dict[str, Fact], baseline: bool = False) -> dict:
    """Turn LLM copy into checked copy. Lines that fail are dropped (problem points must
    cite real evidence); headline-type lines with unsupported numbers have the numbers
    flagged and the line replaced by a neutral fallback. Baseline copy is only audited."""
    claims, out = [], {"product_name": copy.product_name.strip()[:40] or "Early access",
                       "cta": copy.cta.strip()[:40] or "Join the early list"}

    def chk(line, section):
        c = check_claim(line.text, line.fact_ids, ledger)
        c["section"] = section
        c["has_link"] = any(ledger[i].source_url.startswith("http") for i in c["fact_ids"])
        c["hypothesis_only"] = bool(c["fact_ids"]) and all(
            ledger[i].kind == "hypothesis" for i in c["fact_ids"])
        claims.append(c)
        return c

    for key in ("headline", "subheadline", "price_rationale"):
        c = chk(getattr(copy, key), key)
        out[key] = c if (baseline or c["status"] != "unsupported_number") else None
    probs = [chk(l, "problem") for l in copy.problem_points]
    sols = [chk(l, "solution") for l in copy.solution_points]
    if baseline:
        out["problem_points"], out["solution_points"] = probs, sols
    else:
        # problems must cite evidence; solutions may be hypotheses but no invented numbers
        out["problem_points"] = [c for c in probs if c["status"] == "supported" and any(
            ledger[i].kind in ("evidence", "metric", "gap") for i in c["fact_ids"])]
        out["solution_points"] = [c for c in sols if c["status"] != "unsupported_number"]
    out["price_options"] = [p.model_dump() for p in copy.price_options if _price_ok(p.price_sgd, p.period)][:3]
    for c in claims:
        c["kept"] = baseline or any(c is x for x in
                                    out["problem_points"] + out["solution_points"]) or any(
            out.get(k) is c for k in ("headline", "subheadline", "price_rationale"))
    out["audit"] = {**audit(claims), "dropped": sum(not c["kept"] for c in claims)}
    out["claims"] = claims
    return out


# ---------------------------------------------------------------- rendering
CSS = """*{box-sizing:border-box}body{margin:0;font:17px/1.55 system-ui,-apple-system,Segoe UI,
Roboto,sans-serif;color:#1d1b2e;background:#faf9ff}main{max-width:760px;margin:0 auto;padding:
48px 20px}h1{font-size:2.1rem;line-height:1.2;margin:.2em 0}.sub{font-size:1.15rem;color:#4a4766}
.tag{display:inline-block;font-size:.8rem;letter-spacing:.04em;text-transform:uppercase;color:#534AB7;
font-weight:600}section{margin:44px 0}h2{font-size:1.3rem}ul{padding-left:1.1em}li{margin:.5em 0}
blockquote{margin:.4em 0 .4em 0;padding:.5em .9em;border-left:3px solid #c9c4f2;background:#fff;
color:#3b3857;font-size:.93rem}blockquote a{color:#534AB7;font-size:.8rem}.tiers{display:grid;
grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:12px}.tier{display:block;border:1.5px
solid #d8d4f3;border-radius:12px;padding:14px;background:#fff;cursor:pointer}.tier input{margin-right:
6px}.price{font-size:1.4rem;font-weight:700}form{background:#fff;border:1px solid #e3e0f5;border-radius:
16px;padding:22px}input[type=email],textarea{width:100%;padding:12px;border:1.5px solid #d8d4f3;
border-radius:10px;font:inherit;margin:6px 0 14px}button{background:#534AB7;color:#fff;border:0;
border-radius:10px;padding:13px 22px;font:inherit;font-weight:600;cursor:pointer}.note{font-size:
.85rem;color:#6b6889}footer{font-size:.8rem;color:#6b6889;margin-top:50px;border-top:1px solid #e3e0f5;
padding-top:16px}"""


def _e(s) -> str:
    return html.escape(str(s or ""), quote=True)


def _safe_url(u: str) -> str:
    return u if re.match(r"^https?://", u or "") else ""


def _price_label(p: dict) -> str:
    if p["period"] == "free" or not p["price_sgd"]:
        return "Free"
    amt = f"S${p['price_sgd']:,.2f}".replace(".00", "")
    return amt + {"month": " / month", "year": " / year", "one_time": " one-time"}.get(p["period"], "")


def render_html(page: dict, ledger: dict[str, Fact], cluster_id: str, variant: str,
                form_action: str = "") -> str:
    form_name = f"waitlist-{cluster_id}-{variant}"
    head = page.get("headline")
    sub = page.get("subheadline")
    problems = []
    for c in page["problem_points"]:
        quotes = "".join(
            f"<blockquote>{_e(ledger[i].text)}"
            + (f' <a href="{_e(_safe_url(ledger[i].source_url))}" rel="nofollow noopener" '
               f'target="_blank">source</a>' if _safe_url(ledger[i].source_url) else "")
            + "</blockquote>"
            for i in c["fact_ids"] if i in ledger and ledger[i].kind == "evidence")
        problems.append(f"<li>{_e(c['text'])}{quotes}</li>")
    sols = "".join(f"<li>{_e(c['text'])}</li>" for c in page["solution_points"])
    tiers = "".join(
        f'<label class="tier"><input type="radio" name="price_option" value="{_e(p["label"])}" '
        f'required><b>{_e(p["label"])}</b><div class="price">{_e(_price_label(p))}</div>'
        f'<div class="note">{_e(p["description"])}</div></label>' for p in page["price_options"])
    action = (f'action="{_e(form_action)}"' if form_action
              else f'data-netlify="true" netlify-honeypot="company"')
    rationale = page.get("price_rationale")
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{_e(page['product_name'])}</title><style>{CSS}</style></head>
<body><main>
<span class="tag">{_e(page['product_name'])} · early access</span>
<h1>{_e(head['text'] if head else page['product_name'])}</h1>
{f'<p class="sub">{_e(sub["text"])}</p>' if sub else ''}
<section><h2>The problem</h2><ul>{''.join(problems) or '<li>Details coming soon.</li>'}</ul></section>
<section><h2>What we are building</h2><ul>{sols}</ul></section>
<section><h2>Get early access</h2>
<form name="{_e(form_name)}" method="POST" {action}>
<input type="hidden" name="form-name" value="{_e(form_name)}">
<input type="hidden" name="idea" value="{_e(cluster_id)}"><input type="hidden" name="variant" value="{_e(variant)}">
<p style="display:none"><label>Company <input name="company"></label></p>
<label>E-mail<input type="email" name="email" required placeholder="you@example.com"></label>
<p><b>Which option would you choose at launch?</b></p><div class="tiers">{tiers}</div>
{f'<p class="note">{_e(rationale["text"])}</p>' if rationale else ''}
<label>How do you deal with this today? (optional)<textarea name="current_solution" rows="2"></textarea></label>
<button type="submit">{_e(page['cta'])}</button>
<p class="note">We will only e-mail you about this product. Prices are test options; nothing is charged.</p>
</form></section>
<footer>Pre-launch test page. Quotes are public posts, linked to their source.</footer>
</main></body></html>"""


# ---------------------------------------------------------------- pipeline
def generate(llm: LLM, db: Database, s: Settings, cluster_id: str, baseline: bool = False,
             out_dir: Path = OUT_DIR) -> dict:
    idea = load_idea(db, cluster_id)
    facts = build_ledger(idea)
    ledger = {f.id: f for f in facts}
    variant = "baseline" if baseline else "system"
    if baseline:
        user = (f"Customer problem: {idea['fit']['canonical_pain']}\n"
                f"Product idea: {idea['fit'].get('solution_concept', '')}")
        copy = llm.parse(LandingCopy, M9_BASELINE_SYSTEM, user, model=s.model_main)
    else:
        copy = llm.parse(LandingCopy, M9_LANDING_SYSTEM,
                         f"FACT LEDGER:\n{ledger_prompt(facts)}", model=s.model_main)
    page = verify_copy(copy, ledger, baseline)
    html_text = render_html(page, ledger, cluster_id, variant, s.form_action)
    folder = out_dir / cluster_id / variant
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "index.html").write_text(html_text, encoding="utf-8")
    (folder / "copy.json").write_text(json.dumps(
        {"page": page, "raw_copy": copy.model_dump(), "ledger": [f.to_dict() for f in facts]},
        ensure_ascii=False, indent=2), encoding="utf-8")
    rec = {"cluster_id": cluster_id, "variant": variant, "path": str(folder / "index.html"),
           "product_name": page["product_name"], "audit": page["audit"],
           "price_options": page["price_options"],
           "created_at": datetime.now(timezone.utc).isoformat()}
    db.execute("INSERT OR REPLACE INTO landing_pages(cluster_id, variant, data) VALUES (?,?,?)",
               (cluster_id, variant, json.dumps(rec, ensure_ascii=False)))
    return rec


def top_ideas(db: Database, top: int) -> list[str]:
    fits = sorted((json.loads(r["data"]) for r in db.query("SELECT data FROM fit_results")),
                  key=lambda r: r["combined"], reverse=True)
    return [f["cluster_id"] for f in fits[:top]]


def log_metrics(db: Database, cluster_id: str, visits: int, signups: int,
                tiers: dict[str, int] | None = None, variant: str = "system", notes: str = "") -> dict:
    if visits < 0 or signups < 0 or signups > visits:
        raise SystemExit("visits and signups must be >= 0 and signups <= visits")
    db.execute("INSERT INTO landing_metrics(cluster_id, variant, visits, signups, tier_counts, notes, "
               "recorded_at) VALUES (?,?,?,?,?,?,?)",
               (cluster_id, variant, visits, signups, json.dumps(tiers or {}), notes,
                datetime.now(timezone.utc).isoformat()))
    return summary(db, cluster_id, variant)


def summary(db: Database, cluster_id: str, variant: str = "system") -> dict:
    from .ledger import traction
    return traction(db, cluster_id, variant) or {"visits": 0, "signups": 0, "tiers": {},
                                                  "conversion": None, "entries": 0}
