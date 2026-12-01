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
E = html.escape

_BASE_CSS = """
:root{--bg:#fbfaf7;--fg:#1d1d1f;--muted:#5f6368;--accent:#3d5afe;--card:#fff;--line:#e5e3dc;--warn:#b26a00}
@media (prefers-color-scheme:dark){:root{--bg:#15161a;--fg:#ececec;--muted:#a0a4ab;--accent:#8c9eff;
--card:#1e2026;--line:#2e3138;--warn:#ffb74d}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);
font:16px/1.55 system-ui,-apple-system,Segoe UI,Roboto,sans-serif}
a{color:var(--accent)}.tag{font-size:12px;border:1px solid var(--line);border-radius:999px;padding:1px 8px;
color:var(--muted);white-space:nowrap}.assume{color:var(--warn);border-color:var(--warn)}
"""


def _sources(ids: list[str], idx: dict) -> str:
    if not ids:
        return ""
    def item(i):
        e = idx[i]
        if not e["source_url"]:          # a pain cluster: name and author count
            return f'<li>{E(e["quote"][:220])} <span class="tag">{E(i)}</span></li>'
        return (f'<li>"{E(e["quote"][:220])}" <a href="{E(e["source_url"])}" target="_blank" rel="noopener">'
                f'source</a> <span class="tag">{E(e["platform"])}</span></li>')
    items = "".join(item(i) for i in ids if i in idx)
    return f'<details class="src"><summary>Sources ({len(ids)})</summary><ul>{items}</ul></details>'


def render_landing(content: dict, report: dict, gen_id: str, api_base: str = "") -> str:
    idx = evidence_index(report)
    pts = "".join(f'<li>{E(p["text"])} {"<span class=\'tag assume\'>to be verified</span>" if p.get("unverified") else ""}'
                  f'{_sources(p["evidence_ids"], idx)}</li>' for p in content["problem_points"])
    feats = "".join(f'<div class="card"><h3>{E(f["title"])}</h3><p>{E(f["description"])}</p></div>'
                    for f in content["features"])
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{E(content['product_name'])}</title>
<style>{_BASE_CSS}
.wrap{{max-width:920px;margin:0 auto;padding:40px 16px}}h1{{font-size:clamp(28px,5vw,44px);line-height:1.15;margin:.2em 0}}
.sub{{color:var(--muted);font-size:19px}}.grid{{display:grid;gap:14px;grid-template-columns:repeat(auto-fit,minmax(220px,1fr))}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:16px}}
section{{margin:36px 0}}ul.pts li{{margin:10px 0}}.src{{font-size:13px;color:var(--muted)}}
form{{display:grid;gap:10px;max-width:480px}}input,textarea,button{{font:inherit;padding:10px;border-radius:8px;
border:1px solid var(--line);background:var(--card);color:var(--fg)}}button{{background:var(--accent);color:#fff;border:0;cursor:pointer}}
.price{{font-size:22px;font-weight:600}}</style></head><body><div class="wrap">
<p class="tag">{E(content['product_name'])}</p>
<h1>{E(content['headline'])}</h1><p class="sub">{E(content['subheadline'])}</p>
<section><h2>The problem</h2><ul class="pts">{pts}</ul></section>
<section><h2>Our approach</h2><p>{E(content['solution'])}</p><div class="grid">{feats}</div></section>
<section><h2>Pricing</h2><p class="price">{E(content['pricing']['text'])}</p>
<p><span class="tag assume">proposed price - assumption, not yet validated</span></p></section>
<section id="signup"><h2>{E(content['cta_text'])}</h2>
<form id="f"><input name="email" type="email" required placeholder="you@example.com">
<label>{E(content['signup_question'])}<textarea name="reason" rows="3"></textarea></label>
<label><input type="checkbox" name="would_use" checked> I would use this</label>
<button>{E(content['cta_text'])}</button><p id="msg" class="sub"></p></form></section></div>
<script>
document.getElementById('f').addEventListener('submit',async e=>{{e.preventDefault();const fd=new FormData(e.target);
const r=await fetch('{api_base}/api/generations/{E(gen_id)}/signups',{{method:'POST',headers:{{'Content-Type':'application/json'}},
body:JSON.stringify({{email:fd.get('email'),reason:fd.get('reason')||'',would_use:!!fd.get('would_use')}})}});
document.getElementById('msg').textContent=r.ok?'Thanks - you are on the list.':'Could not save, please try again.';}});
</script></body></html>"""


def render_pitch(content: dict, report: dict) -> str:
    idx = evidence_index(report)
    slides = []
    for k, s in enumerate(content["slides"]):
        bullets = "".join(
            f'<li>{E(b["text"])}{" <span class=\'tag assume\'>assumption</span>" if b["is_assumption"] else ""}'
            f'{_sources(b["evidence_ids"], idx)}</li>' for b in s["bullets"])
        slides.append(f'<section class="slide{" on" if k == 0 else ""}" data-key="{E(s["key"])}">'
                      f'<p class="tag">{k + 1} / {len(content["slides"])} · {E(s["key"].replace("_", " "))}</p>'
                      f'<h2>{E(s["title"])}</h2><ul>{bullets}</ul>'
                      f'<p class="note">{E(s["speaker_note"])}</p></section>')
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{E(content['title'])}</title>
<style>{_BASE_CSS}
body{{height:100vh;overflow:hidden}}.slide{{display:none;height:calc(100vh - 56px);padding:5vh 6vw;overflow:auto}}
.slide.on{{display:block}}h2{{font-size:clamp(24px,4vw,40px);margin:.3em 0 .6em}}li{{margin:12px 0;font-size:clamp(16px,2vw,22px)}}
.src{{font-size:13px;color:var(--muted)}}.note{{display:none;color:var(--muted);border-top:1px solid var(--line);padding-top:8px}}
body.notes .note{{display:block}}nav{{position:fixed;bottom:0;left:0;right:0;height:56px;display:flex;gap:8px;
align-items:center;justify-content:center;border-top:1px solid var(--line);background:var(--card)}}
nav button{{font:inherit;padding:6px 14px;border-radius:8px;border:1px solid var(--line);background:var(--bg);color:var(--fg);cursor:pointer}}
</style></head><body>{''.join(slides)}
<nav><button id="prev">← Prev</button><button id="next">Next →</button>
<button id="notes">Notes</button><button id="fs">Full screen</button></nav>
<script>
const S=[...document.querySelectorAll('.slide')];let i=0;
const go=n=>{{S[i].classList.remove('on');i=Math.max(0,Math.min(S.length-1,n));S[i].classList.add('on');}};
prev.onclick=()=>go(i-1);next.onclick=()=>go(i+1);notes.onclick=()=>document.body.classList.toggle('notes');
fs.onclick=()=>document.fullscreenElement?document.exitFullscreen():document.documentElement.requestFullscreen();
addEventListener('keydown',e=>{{if(['ArrowRight','PageDown',' '].includes(e.key))go(i+1);
if(['ArrowLeft','PageUp'].includes(e.key))go(i-1);if(e.key==='f')fs.onclick();}});
</script></body></html>"""
