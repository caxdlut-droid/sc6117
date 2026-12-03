"""Layer 2 and 3 of the plan, built on a saved report snapshot:

  M11 advice    rule gate -> LLM devil's advocate -> code checks -> verdict
  M9 landing    confirmed idea + report -> structured copy -> HTML template
  M10 pitch     confirmed idea + report -> 6 structured slides -> HTML deck

The model only returns structured content; templates do the layout. Every evidence id
the model cites is checked against the report; uncited numbers become assumptions; the
price is always an assumption. Nothing here changes the evidence base."""
from __future__ import annotations

import html
import json
import re

from .llm import LLM
from .prompts import M9_SYSTEM, M10_SYSTEM, M11_SYSTEM
from .schemas import AdviceOut, LandingContent, PitchContent

SLIDE_ORDER = ("problem", "solution", "customer", "competition", "founder_fit", "next_steps")
_NUM = re.compile(r"\d")


# ------------------------------------------------------------------ report helpers
def evidence_index(report: dict) -> dict[str, dict]:
    """Citable ids in the report: every evidence item (quote + link) and every pain cluster
    (for pain-level facts: author counts, scores, fit, hours, competitors and prices)."""
    idx = {}
    for r in (report.get("idea_check") or {}).get("nearest", []):
        idx[r["cluster_id"]] = {"quote": f"{r['canonical_pain']} ({r['n_authors']} authors)",
                                "source_url": "", "platform": "cluster"}
    for p in report.get("pains", []):
        f, sc = p["fit"], p.get("score") or {}
        idx[f["cluster_id"]] = {"quote": f"{f.get('canonical_pain', '')} ({sc.get('n_authors', '?')} authors)",
                                "source_url": "", "platform": "cluster"}
        for e in sc.get("evidence", []):
            idx[e["item_id"]] = {"quote": e["quote"], "source_url": e["source_url"],
                                 "platform": e.get("platform", "")}
    return idx


def report_brief(report: dict, quotes_per_pain: int = 5) -> str:
    """Compact text of the report for the LLM. Evidence quotes carry [item_id] tags; pains
    are named 'cluster C001' (citable for pain-level facts). No other square brackets."""
    idea = report.get("idea") or {}
    prof = report.get("profile") or {}
    ic = report.get("idea_check") or {}
    L = ["IDEA", f"- target customer: {idea.get('target_customer') or 'unknown'}",
         f"- problem: {idea.get('problem') or 'unknown'}", f"- solution: {idea.get('solution') or 'unknown'}",
         "", "FOUNDER PROFILE", prof.get("profile_text", "unknown"), "",
         f"IDEA CHECK: {ic.get('verdict', 'not run')}; matched authors: {ic.get('matched_authors', 0)}"]
    for r in ic.get("nearest", [])[:6]:
        L.append(f"- cluster {r['cluster_id']} ({r['relation']}, {r['n_authors']} authors, "
                 f"flags: {', '.join(r['flags']) or 'none'}): {r['canonical_pain']}")
    for k, p in enumerate(report.get("pains", []), 1):
        f, sc, scan = p["fit"], p.get("score") or {}, p.get("competitor_scan") or {}
        L += ["", f"PAIN #{k}, cluster {f['cluster_id']}: {f.get('canonical_pain', '')}",
              f"- evidence score {f.get('evidence_score')} (rank {f.get('evidence_rank')}), "
              f"{sc.get('n_authors')} authors on {sc.get('n_platforms')} platform(s), "
              f"flags: {', '.join(f.get('flags') or []) or 'none'}",
              f"- payment evidence (authors): {sc.get('payment_breakdown', {})}",
              f"- fit {f.get('fit_score')}; MVP: {(f.get('mvp_proposal') or {}).get('form_factor')} - "
              f"{(f.get('mvp_proposal') or {}).get('description', '')}",
              f"- build hours: estimated {f.get('estimated_build_hours')} vs available {f.get('available_hours')}",
              f"- fit scores: " + ", ".join(f"{d} {v['score']}/4" for d, v in (f.get('dimensions') or {}).items()),
              f"- founder is missing: {', '.join(f.get('missing', [])) or 'nothing flagged'}"]
        for e in sc.get("evidence", [])[:quotes_per_pain]:
            L.append(f"  [{e['item_id']}] \"{e['quote'][:220]}\" (payment: {e.get('payment_signal', 'none')})")
        comps = [r for r in (scan.get("matrix") or {}).get("rows", [])]
        if comps:
            L.append("- competitors: " + "; ".join(f"{c['name']} ({c['category']}, price: {c['price']})" for c in comps))
        for g in scan.get("gaps", [])[:4]:
            L.append(f"- unmet need in competitor reviews: {g['gap']} (\"{g['quote'][:120]}\")")
        for c in p.get("counter_evidence", []):
            L.append(f"- counter-evidence: {c}")
    return "\n".join(L)


def _clean_points(points: list[dict], idx: dict) -> tuple[list[dict], int]:
    """Drop evidence ids not in the report; return points and how many ids were dropped."""
    dropped = 0
    for p in points:
        ids = [i for i in dict.fromkeys(p.get("evidence_ids", [])) if i in idx]
        dropped += len(p.get("evidence_ids", [])) - len(ids)
        p["evidence_ids"] = ids
    return points, dropped


# ------------------------------------------------------------------ M11
def rule_gate(report: dict) -> dict:
    """Hard rules from the plan, computed before the LLM: the strongest verdict allowed."""
    ic = report.get("idea_check") or {}
    verdict = ic.get("verdict")
    reasons = []
    if verdict != "supported":
        reasons.append(f"idea check is '{verdict}': no well-supported cluster states the idea's problem")
    matched = set(ic.get("matched_cluster_ids") or [])
    pains = [p for p in report.get("pains", []) if p["fit"]["cluster_id"] in matched]
    for p in pains:
        pb = (p.get("score") or {}).get("payment_breakdown") or {}
        if pb and pb.get("already_paying", 0) + pb.get("stated_wtp", 0) == 0:
            reasons.append(f"{p['fit']['cluster_id']}: no author pays or says they would pay")
    return {"continue_allowed": verdict == "supported", "idea_check": verdict, "reasons": reasons}


def advise(llm: LLM, report: dict) -> dict:
    gate = rule_gate(report)
    idx = evidence_index(report)
    out = llm.json(AdviceOut, M11_SYSTEM,
                   f"RULE GATE: {json.dumps(gate)}\n\nREPORT:\n{report_brief(report)}", purpose="m11_advice")
    d = out.model_dump()
    notes = []
    for key in ("supporting", "counter_evidence"):
        d[key], dropped = _clean_points(d[key], idx)
        if dropped:
            notes.append(f"{key}: {dropped} evidence id(s) not in the report were removed")
    if d["verdict"] == "continue" and not gate["continue_allowed"]:
        notes.append(f"verdict 'continue' not allowed by the rule gate ({gate['idea_check']}) "
                     "-> insufficient_evidence")
        d["verdict"] = "insufficient_evidence"
    if d["verdict"] == "continue" and not any(p["evidence_ids"] for p in d["supporting"]):
        notes.append("verdict 'continue' without any cited supporting evidence -> insufficient_evidence")
        d["verdict"] = "insufficient_evidence"
    if d["verdict"] != "pivot":
        d["pivot_suggestion"] = ""
    d.update(rule_gate=gate, adjustments=notes)
    return d


# ------------------------------------------------------------------ M9 / M10
def _confirmed_brief(confirmed: dict, report: dict) -> str:
    return (f"CONFIRMED IDEA (version {confirmed['idea_version']}):\n"
            f"{json.dumps(confirmed['idea'], ensure_ascii=False)}\n\nVALIDATION REPORT:\n{report_brief(report)}")


def check_landing(content: dict, idx: dict) -> dict:
    content["problem_points"], dropped = _clean_points(content["problem_points"], idx)
    content["pricing"]["is_assumption"] = True        # no price has been validated with users
    flags = []
    if dropped:
        flags.append(f"{dropped} evidence id(s) not in the report were removed")
    for p in content["problem_points"]:
        p["unverified"] = not p["evidence_ids"]
    if any(p["unverified"] for p in content["problem_points"]):
        flags.append("some problem points cite no evidence; shown as 'to be verified'")
    content["features"] = content["features"][:3]
    content["checks"] = flags
    return content


def check_pitch(content: dict, idx: dict) -> dict:
    flags = []
    by_key = {s["key"]: s for s in content["slides"]}
    missing = [k for k in SLIDE_ORDER if k not in by_key]
    if missing:
        flags.append(f"missing slide(s): {', '.join(missing)}")
    content["slides"] = [by_key[k] for k in SLIDE_ORDER if k in by_key]
    for s in content["slides"]:
        s["bullets"], dropped = _clean_points(s["bullets"], idx)
        if dropped:
            flags.append(f"{s['key']}: {dropped} evidence id(s) not in the report were removed")
        for b in s["bullets"]:
            if not b["evidence_ids"] and _NUM.search(b["text"]) and not b["is_assumption"]:
                b["is_assumption"] = True             # a number without a source is an assumption
                flags.append(f"{s['key']}: uncited number marked as assumption: {b['text'][:60]}")
    content["checks"] = flags
    return content


def generate(llm: LLM, kind: str, confirmed: dict, report: dict) -> dict:
    idx = evidence_index(report)
    if kind == "landing":
        out = llm.json(LandingContent, M9_SYSTEM, _confirmed_brief(confirmed, report), purpose="m9_landing")
        return check_landing(out.model_dump(), idx)
    if kind == "pitch":
        out = llm.json(PitchContent, M10_SYSTEM, _confirmed_brief(confirmed, report), purpose="m10_pitch")
        return check_pitch(out.model_dump(), idx)
    raise ValueError(f"unknown kind {kind!r}")


def validate_edit(kind: str, content: dict, report: dict) -> dict:
    """A user edit goes through the same schema and checks as generated content."""
    idx = evidence_index(report)
    clean = {k: v for k, v in content.items() if k != "checks"}
    for p in clean.get("problem_points", []):
        p.pop("unverified", None)
    if kind == "landing":
        return check_landing(LandingContent.model_validate(clean).model_dump(), idx)
    return check_pitch(PitchContent.model_validate(clean).model_dump(), idx)


# ------------------------------------------------------------------ HTML templates
# Self-contained pages (inline CSS/JS, one optional web font with system fallbacks). Text from the
# model is always escaped; evidence links come only from the report's evidence index.
E = html.escape

_PLATFORMS = {"googleplay": "Google Play", "appstore": "App Store", "apple": "App Store", "hn": "Hacker News",
              "reddit": "Reddit", "producthunt": "Product Hunt", "g2": "G2", "trustpilot": "Trustpilot",
              "amazon": "Amazon", "yelp": "Yelp", "cluster": "Pain cluster"}
_FONT = ('<link rel="preconnect" href="https://fonts.googleapis.com">'
         '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
         '<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap" '
         'rel="stylesheet">')
_SANS = "Inter,ui-sans-serif,system-ui,-apple-system,'Segoe UI',Roboto,'PingFang SC','Microsoft YaHei',sans-serif"
_SLIDE_LABEL = {"problem": "The problem", "solution": "Our solution", "customer": "Customer & opportunity",
                "competition": "Competition", "founder_fit": "Why us", "next_steps": "Next steps"}
_SLIDE_HUE = {"problem": "#ff6b6b", "solution": "#5b8cff", "customer": "#22c3a6", "competition": "#f5a524",
              "founder_fit": "#b38bff", "next_steps": "#3ecf8e"}
_NUMBER = re.compile(r"(?<![\w#])(\d+(?:[.,]\d+)*%?)")
_QUOTES = "\"“”'‘’"


def _t(text: str) -> str:
    """Escape body text (no attribute context, so quotes stay readable)."""
    return html.escape(str(text), quote=False)


def _hl_numbers(text: str) -> str:
    return _NUMBER.sub(r'<b class="n">\1</b>', _t(text))


def _platform(p: str) -> str:
    return _PLATFORMS.get(p, p.replace("_", " ").title() if p else "Source")


def _stats(report: dict) -> list[tuple[str, str]]:
    """Headline numbers that are facts in the report (never generated)."""
    tr, ic = report.get("traceability") or {}, report.get("idea_check") or {}
    plats, comps = set(), set()
    for p in report.get("pains", []):
        plats |= {e.get("platform") for e in (p.get("score") or {}).get("evidence", []) if e.get("platform")}
        comps |= {r["name"] for r in ((p.get("competitor_scan") or {}).get("matrix") or {}).get("rows", [])}
    out = []
    if tr.get("raw_posts"):
        out.append((f"{tr['raw_posts']:,}", "public posts and reviews analysed"))
    if ic.get("matched_authors"):
        out.append((f"{ic['matched_authors']:,}", "people describe this exact problem"))
    if plats:
        out.append((str(len(plats)), "source platforms quoted"))
    if comps:
        out.append((str(len(comps)), "competitors reviewed"))
    return out


def _sources(ids: list[str], idx: dict, label: str = "Sources") -> str:
    items = []
    for i in ids:
        if i not in idx:
            continue
        e = idx[i]
        if e["source_url"]:
            items.append(f'<li><q>{_t(e["quote"][:240])}</q><span class="src-meta">{E(_platform(e["platform"]))}'
                         f' · <a href="{E(e["source_url"])}" target="_blank" rel="noopener">open source ↗</a>'
                         f'</span></li>')
        else:                            # a pain cluster: name and author count
            items.append(f'<li>{_t(e["quote"][:240])}<span class="src-meta">pain cluster {E(i)}</span></li>')
    if not items:
        return ""
    return (f'<details class="src"><summary>{label} · {len(items)}</summary>'
            f'<ul>{"".join(items)}</ul></details>')


def _clip(text: str, n: int) -> str:
    text = str(text).strip(_QUOTES + " ")
    return text if len(text) <= n else text[:n].rsplit(" ", 1)[0].rstrip(",;:") + "…"


def _quotes_for(ids: list[str], idx: dict) -> list[dict]:
    return [idx[i] for i in ids if i in idx and idx[i]["source_url"]]


_LANDING_CSS = """
:root{--ink:#0b1020;--ink2:#3b4256;--muted:#6b7285;--line:#e6e8ef;--bg:#ffffff;--soft:#f6f7fb;
--a1:#5b5bf7;--a2:#22c3e6;--a3:#b05bf7;--warn:#b26a00;--warnbg:#fff6e5;--ok:#0f9d6b;
--grad:linear-gradient(120deg,var(--a1),var(--a3) 55%,var(--a2));--r:18px;
--shadow:0 1px 2px rgba(16,24,40,.04),0 12px 32px -12px rgba(16,24,40,.14)}
*{box-sizing:border-box}html{scroll-behavior:smooth}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.6 FONT;-webkit-font-smoothing:antialiased}
a{color:var(--a1);text-decoration:none}a:hover{text-decoration:underline}
.wrap{max-width:1120px;margin:0 auto;padding:0 24px}
nav.top{position:sticky;top:0;z-index:20;backdrop-filter:saturate(1.6) blur(14px);
background:rgba(255,255,255,.72);border-bottom:1px solid rgba(230,232,239,.7)}
nav.top .wrap{display:flex;align-items:center;gap:28px;height:64px}
.brand{display:flex;align-items:center;gap:10px;font-weight:700;font-size:17px;color:var(--ink);letter-spacing:-.01em}
.logo{width:30px;height:30px;border-radius:9px;background:var(--grad);display:grid;place-items:center;
color:#fff;font-weight:800;font-size:15px;box-shadow:0 6px 16px -6px var(--a1)}
nav.top .links{display:flex;gap:22px;margin-left:auto;font-size:14.5px}nav.top .links a{color:var(--ink2)}
.btn{display:inline-flex;align-items:center;gap:8px;border-radius:999px;padding:12px 22px;font:600 15px/1 FONT;
border:1px solid transparent;cursor:pointer;transition:transform .15s,box-shadow .15s;text-decoration:none!important}
.btn.primary{background:var(--ink);color:#fff;box-shadow:0 8px 24px -10px rgba(11,16,32,.6)}
.btn.primary:hover{transform:translateY(-1px);box-shadow:0 12px 28px -10px rgba(11,16,32,.7)}
.btn.ghost{background:#fff;color:var(--ink);border-color:var(--line)}.btn.ghost:hover{border-color:#c9cdd9}
.btn.sm{padding:9px 16px;font-size:14px}
header.hero{position:relative;overflow:hidden;padding:96px 0 72px}
header.hero:before{content:"";position:absolute;inset:-30% -10% auto;height:120%;z-index:-1;
background:radial-gradient(40% 50% at 20% 30%,rgba(91,91,247,.16),transparent 70%),
radial-gradient(35% 45% at 80% 20%,rgba(34,195,230,.16),transparent 70%),
radial-gradient(30% 40% at 60% 70%,rgba(176,91,247,.12),transparent 70%)}
header.hero:after{content:"";position:absolute;inset:0;z-index:-1;opacity:.5;
background-image:linear-gradient(var(--line) 1px,transparent 1px),linear-gradient(90deg,var(--line) 1px,transparent 1px);
background-size:44px 44px;mask-image:radial-gradient(ellipse 70% 60% at 50% 30%,#000 30%,transparent 75%)}
.hero-grid{display:grid;grid-template-columns:1.15fr .85fr;gap:56px;align-items:center}
.eyebrow{display:inline-flex;align-items:center;gap:8px;font-size:13px;font-weight:600;color:var(--ink2);
background:#fff;border:1px solid var(--line);border-radius:999px;padding:6px 14px 6px 8px;box-shadow:var(--shadow)}
.eyebrow i{width:8px;height:8px;border-radius:50%;background:var(--ok);box-shadow:0 0 0 4px rgba(15,157,107,.15)}
h1{font-size:clamp(38px,5.6vw,64px);line-height:1.04;letter-spacing:-.035em;margin:22px 0 18px;font-weight:800}
h1 .g{background:var(--grad);-webkit-background-clip:text;background-clip:text;color:transparent}
.lead{font-size:clamp(17px,1.6vw,20px);color:var(--ink2);max-width:560px;margin:0 0 32px}
.cta-row{display:flex;gap:12px;flex-wrap:wrap}
.quotes{position:relative;display:grid;gap:14px}
.qcard{background:#fff;border:1px solid var(--line);border-radius:var(--r);padding:20px 22px;box-shadow:var(--shadow);
position:relative}
.qcard:nth-child(2){margin-left:36px}.qcard:nth-child(3){margin-left:12px}
.qcard p{margin:0 0 12px;font-size:15.5px;color:var(--ink);line-height:1.55}
.qcard p:before{content:"“";font:800 40px/0 Georgia,serif;color:var(--a1);vertical-align:-14px;margin-right:4px}
.qmeta{display:flex;align-items:center;gap:8px;font-size:12.5px;color:var(--muted)}
.dot{width:6px;height:6px;border-radius:50%;background:var(--a2)}.qmeta a{margin-left:auto}
.qlabel{font-size:12px;font-weight:600;text-transform:uppercase;letter-spacing:.08em;color:var(--muted);margin:0 0 2px 4px}
.stats{border-block:1px solid var(--line);background:var(--soft)}
.stats .wrap{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:24px;padding-block:34px}
.stat b{display:block;font-size:40px;font-weight:800;letter-spacing:-.03em;line-height:1.1;
background:var(--grad);-webkit-background-clip:text;background-clip:text;color:transparent}
.stat span{color:var(--muted);font-size:14.5px}
section{padding:96px 0}
.kicker{font-size:13px;font-weight:700;text-transform:uppercase;letter-spacing:.12em;color:var(--a1);margin:0 0 12px}
h2{font-size:clamp(30px,3.6vw,44px);letter-spacing:-.03em;line-height:1.1;margin:0 0 16px;font-weight:800}
.sec-lead{color:var(--ink2);font-size:18px;max-width:640px;margin:0 0 44px}
.pgrid{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:18px}
.pgrid.two{grid-template-columns:repeat(auto-fit,minmax(380px,1fr))}
.pcard{background:#fff;border:1px solid var(--line);border-radius:var(--r);padding:26px;box-shadow:var(--shadow);
display:flex;flex-direction:column;gap:14px;transition:transform .2s,box-shadow .2s}
.pcard:hover{transform:translateY(-3px);box-shadow:0 1px 2px rgba(16,24,40,.04),0 20px 40px -16px rgba(16,24,40,.22)}
.pnum{font:800 14px/1 FONT;color:#fff;background:var(--ink);width:30px;height:30px;border-radius:9px;display:grid;place-items:center}
.pcard p{margin:0;font-size:16.5px;line-height:1.55}
.badge{align-self:flex-start;font-size:12px;font-weight:600;border-radius:999px;padding:4px 10px;
background:rgba(15,157,107,.1);color:var(--ok)}.badge.warn{background:var(--warnbg);color:var(--warn)}
details.src{font-size:13.5px;color:var(--muted);margin-top:auto}
details.src summary{cursor:pointer;list-style:none;font-weight:600;color:var(--ink2)}
details.src summary::-webkit-details-marker{display:none}
details.src summary:before{content:"+";display:inline-block;width:16px;color:var(--a1);font-weight:800}
details.src[open] summary:before{content:"–"}
details.src ul{list-style:none;padding:0;margin:10px 0 0;display:grid;gap:10px}
details.src li{background:var(--soft);border-radius:10px;padding:10px 12px;color:var(--ink2);line-height:1.5}
details.src q{font-style:italic}.src-meta{display:block;font-size:12px;color:var(--muted);margin-top:4px}
.dark{background:var(--ink);color:#e8eaf2;position:relative;overflow:hidden}
.dark:before{content:"";position:absolute;inset:auto -20% -60% -20%;height:110%;
background:radial-gradient(50% 50% at 50% 50%,rgba(91,91,247,.35),transparent 70%)}
.dark .wrap{position:relative}.dark h2{color:#fff}.dark .sec-lead{color:#aab0c4}.dark .kicker{color:#8f9bff}
.fgrid{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:18px}
.fcard{border:1px solid rgba(255,255,255,.1);background:rgba(255,255,255,.04);border-radius:var(--r);padding:28px}
.ficon{width:44px;height:44px;border-radius:12px;background:var(--grad);display:grid;place-items:center;
font:800 18px/1 FONT;color:#fff;margin-bottom:18px;box-shadow:0 10px 24px -10px var(--a1)}
.fcard h3{margin:0 0 8px;font-size:19px;color:#fff;letter-spacing:-.01em}.fcard p{margin:0;color:#aab0c4}
.price-wrap{display:grid;place-items:center}
.price{position:relative;max-width:560px;width:100%;text-align:center;border-radius:24px;padding:44px 36px;background:#fff;
box-shadow:0 30px 60px -30px rgba(91,91,247,.45)}
.price:before{content:"";position:absolute;inset:0;border-radius:24px;padding:1.5px;background:var(--grad);
-webkit-mask:linear-gradient(#000 0 0) content-box,linear-gradient(#000 0 0);-webkit-mask-composite:xor;mask-composite:exclude}
.price .amount{font-size:clamp(24px,3vw,32px);font-weight:800;letter-spacing:-.02em;line-height:1.25;margin:8px 0 18px}
.assume{display:inline-block;font-size:12.5px;font-weight:600;color:var(--warn);background:var(--warnbg);
border:1px dashed #f0c36d;border-radius:999px;padding:5px 12px}
.signup{background:var(--grad);border-radius:28px;padding:56px;color:#fff;display:grid;grid-template-columns:1fr 1fr;
gap:48px;align-items:center;box-shadow:0 40px 80px -40px rgba(91,91,247,.8)}
.signup h2{color:#fff}.signup p{color:rgba(255,255,255,.85);margin:0}
form{display:grid;gap:12px;background:rgba(255,255,255,.12);border:1px solid rgba(255,255,255,.25);border-radius:20px;
padding:22px;backdrop-filter:blur(6px)}
form label{font-size:14px;font-weight:500;display:grid;gap:6px}
input[type=email],textarea{font:15px/1.4 FONT;padding:13px 14px;border-radius:12px;border:1px solid rgba(255,255,255,.4);
background:rgba(255,255,255,.95);color:var(--ink);outline:none}
input[type=email]:focus,textarea:focus{box-shadow:0 0 0 4px rgba(255,255,255,.35)}
label.check{display:flex;align-items:center;gap:8px}
form button{font:700 15px/1 FONT;padding:15px;border-radius:12px;border:0;background:var(--ink);color:#fff;cursor:pointer}
form button:hover{background:#000}#msg{min-height:1.4em;font-size:14px;font-weight:600}
footer{padding:40px 0 56px;color:var(--muted);font-size:14px}
footer .wrap{display:flex;justify-content:space-between;gap:16px;flex-wrap:wrap;border-top:1px solid var(--line);padding-top:28px}
.reveal{opacity:0;transform:translateY(18px);transition:opacity .7s ease,transform .7s ease}
.reveal.in{opacity:1;transform:none}
@media (prefers-reduced-motion:reduce){.reveal{opacity:1;transform:none;transition:none}html{scroll-behavior:auto}}
@media (max-width:860px){.hero-grid,.signup{grid-template-columns:1fr}.signup{padding:32px}
nav.top .links{display:none}nav.top .btn{margin-left:auto}header.hero{padding:64px 0 48px}
.qcard:nth-child(n){margin-left:0}section{padding:72px 0}}
""".replace("FONT", _SANS)


def _split_headline(text: str) -> str:
    """Accent the last few words of the headline with the brand gradient."""
    words = str(text).split()
    if len(words) < 4:
        return _t(text)
    k = max(2, len(words) // 3)
    return f'{_t(" ".join(words[:-k]))} <span class="g">{_t(" ".join(words[-k:]))}</span>'


def render_landing(content: dict, report: dict, gen_id: str, api_base: str = "") -> str:
    idx = evidence_index(report)
    name = content["product_name"]
    quotes, seen = [], set()
    for p in content["problem_points"]:
        for q in _quotes_for(p["evidence_ids"], idx):
            if q["source_url"] not in seen and len(quotes) < 3:
                seen.add(q["source_url"])
                quotes.append(q)
    qhtml = "".join(
        f'<div class="qcard"><p>{_t(_clip(q["quote"], 170))}</p><div class="qmeta">'
        f'<span class="dot"></span>{E(_platform(q["platform"]))}'
        f'<a href="{E(q["source_url"])}" target="_blank" rel="noopener">source ↗</a></div></div>' for q in quotes)
    hero_right = (f'<div class="quotes reveal"><p class="qlabel">What people are saying today</p>{qhtml}</div>'
                  if quotes else "")
    stats = "".join(f'<div class="stat reveal"><b>{E(v)}</b><span>{E(k)}</span></div>' for v, k in _stats(report))
    stats_html = f'<div class="stats"><div class="wrap">{stats}</div></div>' if stats else ""
    pts = "".join(
        f'<div class="pcard reveal"><span class="pnum">{k:02d}</span><p>{_t(p["text"])}</p>'
        + (f'<span class="badge warn">to be verified</span>' if p.get("unverified") else
           f'<span class="badge">✓ backed by public evidence</span>')
        + f'{_sources(p["evidence_ids"], idx)}</div>' for k, p in enumerate(content["problem_points"], 1))
    feats = "".join(f'<div class="fcard reveal"><div class="ficon">{k}</div><h3>{_t(f["title"])}</h3>'
                    f'<p>{_t(f["description"])}</p></div>' for k, f in enumerate(content["features"], 1))
    cta = _t(content["cta_text"])
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{E(name)} · {E(content['headline'])}</title>
<meta name="description" content="{E(content['subheadline'])}">{_FONT}<style>{_LANDING_CSS}</style></head><body>
<nav class="top"><div class="wrap"><a class="brand" href="#"><span class="logo">{E(name[:1].upper())}</span>{_t(name)}</a>
<div class="links"><a href="#problem">Problem</a><a href="#approach">How it works</a><a href="#pricing">Pricing</a></div>
<a class="btn primary sm" href="#signup">{cta}</a></div></nav>
<header class="hero"><div class="wrap hero-grid"><div class="reveal">
<span class="eyebrow"><i></i>Early access · built from real user feedback</span>
<h1>{_split_headline(content['headline'])}</h1><p class="lead">{_t(content['subheadline'])}</p>
<div class="cta-row"><a class="btn primary" href="#signup">{cta} →</a><a class="btn ghost" href="#problem">See the evidence</a></div>
</div>{hero_right}</div></header>
{stats_html}
<section id="problem"><div class="wrap"><p class="kicker">The problem</p><h2 class="reveal">Sound familiar?</h2>
<p class="sec-lead reveal">These are not guesses. Each point below links to what real people wrote in public.</p>
<div class="pgrid{" two" if len(content["problem_points"]) in (2, 4) else ""}">{pts}</div></div></section>
<section id="approach" class="dark"><div class="wrap"><p class="kicker">Our approach</p>
<h2 class="reveal">A better way with {_t(name)}</h2><p class="sec-lead reveal">{_t(content['solution'])}</p>
<div class="fgrid">{feats}</div></div></section>
<section id="pricing"><div class="wrap price-wrap"><p class="kicker">Pricing</p>
<div class="price reveal"><p class="amount">{_t(content['pricing']['text'])}</p>
<span class="assume">proposed price - assumption, not yet validated</span></div></div></section>
<section id="signup" style="padding-top:0"><div class="wrap"><div class="signup reveal"><div>
<h2>Be the first to try {_t(name)}</h2><p>{_t(content['subheadline'])}</p></div>
<form id="f"><label>Email<input name="email" type="email" required placeholder="you@example.com" autocomplete="email"></label>
<label>{_t(content['signup_question'])}<textarea name="reason" rows="3" placeholder="Optional - it helps us build the right thing"></textarea></label>
<label class="check"><input type="checkbox" name="would_use" checked> I would use this</label>
<button>{cta}</button><p id="msg"></p></form></div></div></section>
<footer><div class="wrap"><span>© {_t(name)}</span><span>Problem statements link to public sources · pricing is a proposal, not a promise.</span></div></footer>
<script>
const io=new IntersectionObserver(es=>es.forEach(e=>{{if(e.isIntersecting){{e.target.classList.add('in');io.unobserve(e.target)}}}}),{{threshold:.12}});
document.querySelectorAll('.reveal').forEach((el,i)=>{{el.style.transitionDelay=(i%3)*80+'ms';io.observe(el)}});
document.getElementById('f').addEventListener('submit',async e=>{{e.preventDefault();const fd=new FormData(e.target),m=document.getElementById('msg');
try{{const r=await fetch('{api_base}/api/generations/{E(gen_id)}/signups',{{method:'POST',headers:{{'Content-Type':'application/json'}},
body:JSON.stringify({{email:fd.get('email'),reason:fd.get('reason')||'',would_use:!!fd.get('would_use')}})}});
m.textContent=r.ok?'Thanks - you are on the list.':'Could not save, please try again.';if(r.ok)e.target.reset();}}
catch(_){{m.textContent='Could not save, please try again.';}}}});
</script></body></html>"""


_PITCH_CSS = """
:root{--bg:#070a14;--ink:#f3f5fb;--ink2:#b8bfd3;--muted:#7d85a0;--line:rgba(255,255,255,.1);--card:rgba(255,255,255,.045);
--warn:#ffcf70;--hue:#5b8cff}
*{box-sizing:border-box}html,body{height:100%}
body{margin:0;background:#03050b;color:var(--ink);font:16px/1.5 FONT;overflow:hidden;-webkit-font-smoothing:antialiased}
#viewport{position:fixed;inset:0 0 60px 0;display:grid;place-items:center}
#stage{width:1280px;height:720px;position:relative;transform-origin:center;border-radius:18px;overflow:hidden;
background:var(--bg);box-shadow:0 40px 120px -40px rgba(0,0,0,.9),0 0 0 1px var(--line)}
:fullscreen #viewport{inset:0}:fullscreen #stage{border-radius:0;box-shadow:none}:fullscreen .bar{opacity:0}
:fullscreen .bar:hover{opacity:1}
.page{position:absolute;inset:0;padding:64px 84px 56px;display:flex;flex-direction:column;opacity:0;visibility:hidden;
transform:translateX(24px);transition:opacity .45s ease,transform .45s ease,visibility .45s}
.page.on{opacity:1;visibility:visible;transform:none}.page.past{transform:translateX(-24px)}
.page:before{content:"";position:absolute;inset:0;z-index:-1;
background:radial-gradient(55% 60% at 100% 0%,color-mix(in srgb,var(--hue) 30%,transparent),transparent 70%),
radial-gradient(40% 50% at 0% 100%,color-mix(in srgb,var(--hue) 14%,transparent),transparent 70%)}
.page:after{content:"";position:absolute;inset:0;z-index:-1;opacity:.35;
background-image:linear-gradient(var(--line) 1px,transparent 1px),linear-gradient(90deg,var(--line) 1px,transparent 1px);
background-size:48px 48px;mask-image:radial-gradient(ellipse 60% 70% at 90% 10%,#000 10%,transparent 70%)}
.head{display:flex;align-items:center;gap:14px;font-size:14px;color:var(--ink2);margin-bottom:20px}
.num{font:800 13px/1 FONT;color:#06080f;background:var(--hue);border-radius:8px;padding:7px 9px;letter-spacing:.02em}
.label{font-weight:700;text-transform:uppercase;letter-spacing:.14em;font-size:12.5px;color:var(--hue)}
.brand{margin-left:auto;color:var(--muted);font-weight:500}
h2{font-size:40px;line-height:1.12;letter-spacing:-.03em;margin:0 0 30px;font-weight:800;max-width:1040px}
.items{display:grid;grid-template-columns:1fr 1fr;gap:14px;align-content:start;flex:1;min-height:0}
.items.one{grid-template-columns:1fr}
.it{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:18px 20px;position:relative;
display:flex;flex-direction:column;gap:8px;min-height:0}
.it p{margin:0;font-size:17.5px;line-height:1.45;color:var(--ink)}
.it b.n{color:var(--hue);font-weight:800}
.it.quote{background:linear-gradient(160deg,color-mix(in srgb,var(--hue) 14%,transparent),var(--card))}
.it.quote p{font-style:italic;color:#e6e9f5}
.it.quote p:before{content:"“";font:800 44px/0 Georgia,serif;color:var(--hue);vertical-align:-16px;margin-right:6px;font-style:normal}
.it.wide{grid-column:1/-1}
.tag{align-self:flex-start;font-size:11.5px;font-weight:700;letter-spacing:.04em;text-transform:uppercase;border-radius:999px;
padding:3px 9px;color:var(--warn);border:1px dashed color-mix(in srgb,var(--warn) 60%,transparent)}
details.src{font-size:12.5px;color:var(--muted);margin-top:auto}
details.src summary{cursor:pointer;list-style:none;font-weight:600}details.src summary::-webkit-details-marker{display:none}
details.src summary:before{content:"↗ "}details.src[open] summary{color:var(--ink2)}
details.src ul{position:absolute;z-index:5;left:12px;right:12px;top:calc(100% - 8px);list-style:none;margin:0;padding:12px;
display:grid;gap:8px;background:#11162a;border:1px solid var(--line);border-radius:12px;box-shadow:0 20px 40px -10px #000;
max-height:260px;overflow:auto}
details.src li{color:var(--ink2);line-height:1.45}details.src q{font-style:italic}
.src-meta{display:block;font-size:11.5px;color:var(--muted);margin-top:3px}.src-meta a{color:var(--hue)}
.note{position:absolute;left:84px;right:84px;bottom:18px;font-size:14px;color:var(--ink2);background:rgba(10,14,28,.92);
border:1px solid var(--line);border-radius:12px;padding:12px 16px;display:none}
body.notes .note{display:block}.note b{color:var(--hue)}
.cover{justify-content:center;--hue:#7b7bff}
.cover .kick{font-size:14px;font-weight:700;letter-spacing:.16em;text-transform:uppercase;color:var(--hue);margin:0 0 18px}
.cover h1{font-size:68px;line-height:1.02;letter-spacing:-.04em;margin:0 0 22px;max-width:1000px;font-weight:800;
background:linear-gradient(120deg,#fff 30%,#a9b4ff 70%,#7fe3ff);-webkit-background-clip:text;background-clip:text;color:transparent}
.cover .sub{font-size:21px;color:var(--ink2);max-width:860px;margin:0 0 44px}
.kpis{display:flex;gap:16px;flex-wrap:wrap}
.kpi{border:1px solid var(--line);background:var(--card);border-radius:16px;padding:16px 22px;min-width:190px}
.kpi b{display:block;font-size:34px;font-weight:800;letter-spacing:-.03em}.kpi span{color:var(--muted);font-size:14px}
.bar{position:fixed;left:0;right:0;bottom:0;height:60px;display:flex;align-items:center;gap:10px;padding:0 20px;
background:#03050b;border-top:1px solid var(--line);transition:opacity .3s}
.bar button{font:600 14px/1 FONT;padding:9px 14px;border-radius:10px;border:1px solid var(--line);background:#0e1324;
color:var(--ink);cursor:pointer}.bar button:hover{background:#161d36}.bar button.on{border-color:#7b7bff;color:#b9c0ff}
.count{font:600 14px/1 FONT;color:var(--muted);min-width:64px;text-align:center;font-variant-numeric:tabular-nums}
.progress{flex:1;height:4px;border-radius:4px;background:#141a2e;overflow:hidden}
.progress i{display:block;height:100%;width:0;background:linear-gradient(90deg,#7b7bff,#22c3e6);transition:width .4s}
.hint{color:var(--muted);font-size:12.5px}
@media (prefers-reduced-motion:reduce){.page{transition:none}}
@media print{body{overflow:visible;background:#fff}.bar{display:none}#viewport{position:static;display:block}
#stage{transform:none!important;height:auto;box-shadow:none;border-radius:0}
.page{position:relative;opacity:1;visibility:visible;transform:none;height:720px;page-break-after:always}}
""".replace("FONT", _SANS)


def _bullet(b: dict, idx: dict, wide: bool) -> str:
    text = str(b["text"]).strip()
    is_quote = text[:1] in _QUOTES and text[-1:] in _QUOTES
    body = _t(text.strip(_QUOTES)) if is_quote else _hl_numbers(text)
    cls = "it" + (" quote" if is_quote else "") + (" wide" if wide else "")
    tag = '<span class="tag">assumption</span>' if b["is_assumption"] else ""
    return f'<div class="{cls}"><p>{body}</p>{tag}{_sources(b["evidence_ids"], idx, "Source")}</div>'


def render_pitch(content: dict, report: dict) -> str:
    idx = evidence_index(report)
    title = content["title"]
    short = re.split(r"\s[—–-]\s|:\s", title, maxsplit=1)
    brand = short[0]
    tagline = short[1] if len(short) > 1 else (report.get("idea") or {}).get("solution", "")
    n = len(content["slides"])
    kpis = "".join(f'<div class="kpi"><b>{E(v)}</b><span>{E(k)}</span></div>' for v, k in _stats(report)[:3])
    pages = [f'<section class="page cover on" data-key="cover"><p class="kick">Investor pitch · evidence-backed</p>'
             f'<h1>{_t(brand)}</h1><p class="sub">{_t(tagline)}</p><div class="kpis">{kpis}</div>'
             f'<p class="note"><b>Notes</b> · Use ← → to move, F for full screen, N for notes. '
             f'Every fact on the following slides opens its public source.</p></section>']
    for k, s in enumerate(content["slides"], 1):
        bl = s["bullets"]
        one = len(bl) <= 2 or all(len(b["text"]) > 150 for b in bl)
        odd_last = len(bl) % 2 == 1 and not one
        items = "".join(_bullet(b, idx, odd_last and j == len(bl) - 1) for j, b in enumerate(bl))
        hue = _SLIDE_HUE.get(s["key"], "#5b8cff")
        pages.append(
            f'<section class="slide page" data-key="{E(s["key"])}" style="--hue:{hue}">'
            f'<div class="head"><span class="num">{k:02d} / {n:02d}</span>'
            f'<span class="label">{E(_SLIDE_LABEL.get(s["key"], s["key"].replace("_", " ")))}</span>'
            f'<span class="brand">{_t(brand)}</span></div>'
            f'<h2>{_t(s["title"])}</h2><div class="items{" one" if one else ""}">{items}</div>'
            f'<p class="note"><b>Speaker notes</b> · {_t(s["speaker_note"])}</p></section>')
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{E(title)}</title>{_FONT}
<style>{_PITCH_CSS}</style></head><body>
<div id="viewport"><div id="stage">{''.join(pages)}</div></div>
<div class="bar"><button id="prev" title="Previous (←)">← Prev</button><span class="count" id="count"></span>
<button id="next" title="Next (→)">Next →</button><div class="progress"><i id="prog"></i></div>
<span class="hint">← → to navigate</span><button id="notes" title="Speaker notes (N)">Notes</button>
<button id="fs" title="Full screen (F)">Full screen</button></div>
<script>
const P=[...document.querySelectorAll('.page')],stage=document.getElementById('stage');let i=0;
const fit=()=>{{const v=document.getElementById('viewport').getBoundingClientRect();
stage.style.transform='scale('+Math.min(v.width/1280,v.height/720)*.96+')';}};
const go=n=>{{n=Math.max(0,Math.min(P.length-1,n));P.forEach((p,k)=>{{p.classList.toggle('on',k===n);p.classList.toggle('past',k<n);}});
i=n;count.textContent=(i+1)+' / '+P.length;prog.style.width=(i/(P.length-1)*100)+'%';history.replaceState(null,'','#'+(i+1));
document.querySelectorAll('details.src[open]').forEach(d=>d.open=false);}};
prev.onclick=()=>go(i-1);next.onclick=()=>go(i+1);
notes.onclick=()=>notes.classList.toggle('on',document.body.classList.toggle('notes'));
fs.onclick=()=>document.fullscreenElement?document.exitFullscreen():document.documentElement.requestFullscreen();
addEventListener('keydown',e=>{{if(e.target.closest('summary'))return;
if(['ArrowRight','PageDown',' '].includes(e.key)){{e.preventDefault();go(i+1)}}
if(['ArrowLeft','PageUp'].includes(e.key)){{e.preventDefault();go(i-1)}}
if(e.key==='Home')go(0);if(e.key==='End')go(P.length-1);if(e.key==='f')fs.onclick();if(e.key==='n')notes.onclick();}});
addEventListener('resize',fit);addEventListener('fullscreenchange',()=>setTimeout(fit,50));
fit();go((parseInt(location.hash.slice(1))||1)-1);
</script></body></html>"""
