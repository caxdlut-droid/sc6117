"""M10 Pitch output: one-pager (Markdown) + 10-slide HTML deck from M3-M9 results.

Every claim is one atomic sentence that cites ledger facts; code keeps it only if the
cited ids exist and every number in it appears in a cited fact. Claims without a fact
are dropped, except on the solution / business-model / next-steps slides where they are
shown labelled "Hypothesis". The risks slide is written by code from M3/M4/M5 flags,
so weaknesses can't be talked away. Each kept claim gets footnotes to its sources."""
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
from .m9_landing import ledger_prompt
from .prompts import M10_PITCH_SYSTEM
from .schemas import PitchDeck

OUT_DIR = Path("outputs/pitch")
SLIDE_ORDER = ["problem", "evidence", "solution", "why_us", "competition",
               "business_model", "traction", "next_steps"]
DEFAULT_TITLES = {"problem": "The problem", "evidence": "Demand evidence", "solution": "Solution",
                  "why_us": "Why this founder", "competition": "Competition",
                  "business_model": "Business model", "traction": "Validation so far",
                  "next_steps": "Next steps"}
HYPOTHESIS_OK = {"solution", "business_model", "next_steps"}
FLAG_TEXT = {
    "low_evidence": "Few independent authors: demand evidence is thin.",
    "single_platform": "All evidence comes from a single platform (source bias).",
    "no_payment_signal": "No one in the evidence says they pay or would pay.",
    "stale": "Most evidence is more than two years old.",
}
COVERAGE_TEXT = {
    "insufficient_coverage": "Competitor search coverage was insufficient; competitors may exist.",
    "none_found_after_adequate_search": "No competitor found; this may mean no demand, not an open market.",
    "substitutes_only": "Only substitutes found: users already cope with other tools.",
}


def risk_facts(idea: dict) -> list[Fact]:
    """Deterministic risks from stored flags (not written by the LLM)."""
    out, sc, scan = [], idea["score"], idea.get("scan")
    for f in sc.get("flags", []):
        if f in FLAG_TEXT:
            out.append(Fact(f"X{len(out) + 1}", "risk", FLAG_TEXT[f], "M3 flags"))
    if scan and scan["coverage"] in COVERAGE_TEXT:
        out.append(Fact(f"X{len(out) + 1}", "risk", COVERAGE_TEXT[scan["coverage"]], "M5 coverage"))
    if not scan:
        out.append(Fact(f"X{len(out) + 1}", "risk", "Competitor scan not run yet.", "M5"))
    if not idea.get("traction"):
        out.append(Fact(f"X{len(out) + 1}", "risk", "No landing-page or interview data yet.", "M9"))
    out.append(Fact(f"X{len(out) + 1}", "risk", "Market size not estimated (M6 not in scope).", "M6"))
    return out


def verify_deck(deck: PitchDeck, ledger: dict[str, Fact]) -> dict:
    by_key = {}
    for sl in deck.slides:
        by_key.setdefault(sl.key, sl)
    slides, claims = [], []
    for key in SLIDE_ORDER:
        sl = by_key.get(key)
        kept = []
        for line in (sl.claims if sl else []):
            c = check_claim(line.text, line.fact_ids, ledger)
            c["slide"] = key
            c["has_link"] = any(ledger[i].source_url.startswith("http") for i in c["fact_ids"])
            hyp_only = bool(c["fact_ids"]) and all(ledger[i].kind == "hypothesis" for i in c["fact_ids"])
            if c["status"] == "supported":
                c["label"] = "hypothesis" if hyp_only else "fact"
                c["kept"] = True
            elif c["status"] == "no_fact" and key in HYPOTHESIS_OK:
                c["label"], c["kept"] = "hypothesis", True
            else:
                c["label"], c["kept"] = "dropped", False
            claims.append(c)
            if c["kept"]:
                kept.append(c)
        if key == "traction" and not any(ledger[i].kind == "traction" for c in kept for i in c["fact_ids"]):
            # traction can only be stated from logged M9 data; write it from the ledger in code
            tfacts = [f for f in ledger.values() if f.kind == "traction"]
            kept = [{"text": f.text, "fact_ids": [f.id], "label": "fact", "status": "system",
                     "kept": True} for f in tfacts] or [
                {"text": "No landing-page or interview results recorded yet.", "fact_ids": [],
                 "label": "status", "status": "system", "kept": True}]
        if not kept:
            kept = [{"text": "No generated claim on this slide passed the evidence check.",
                     "fact_ids": [], "label": "status", "status": "system", "kept": True}]
        slides.append({"key": key, "title": (sl.title if sl else "") or DEFAULT_TITLES[key],
                       "claims": kept})
    one = check_claim(deck.one_liner.text, deck.one_liner.fact_ids, ledger)
    one["slide"], one["has_link"] = "title", False
    one["kept"] = one["status"] != "unsupported_number"
    claims.append(one)
    return {"company_name": deck.company_name.strip()[:40] or "Working title",
            "one_liner": one if one["kept"] else None, "slides": slides, "claims": claims,
            "audit": {**audit(claims), "dropped": sum(not c["kept"] for c in claims)}}


# ---------------------------------------------------------------- rendering
def _e(s) -> str:
    return html.escape(str(s or ""), quote=True)


def _url(u: str) -> str:
    return u if re.match(r"^https?://", u or "") else ""


class Footnotes:
    """Numbers sources in order of first use, shared by the deck and the one-pager."""

    def __init__(self, ledger: dict[str, Fact]):
        self.ledger, self.order = ledger, []

    def refs(self, ids: list[str]) -> list[int]:
        out = []
        for i in ids:
            if i not in self.order:
                self.order.append(i)
            out.append(self.order.index(i) + 1)
        return sorted(set(out))

    def entry(self, n: int) -> tuple[Fact, str]:
        f = self.ledger[self.order[n - 1]]
        return f, _url(f.source_url)


def render_markdown(page: dict, risks: list[Fact], ledger: dict[str, Fact], cid: str) -> str:
    fn = Footnotes(ledger)
    lines = [f"# {page['company_name']}: one-pager", ""]
    if page["one_liner"]:
        r = fn.refs(page["one_liner"]["fact_ids"])
        lines += [f"> {page['one_liner']['text']}" + "".join(f"[^{n}]" for n in r), ""]
    for sl in page["slides"]:
        lines += [f"## {sl['title']}", ""]
        for c in sl["claims"]:
            tag = " *(hypothesis)*" if c["label"] == "hypothesis" else ""
            lines.append(f"- {c['text']}{tag}" + "".join(f"[^{n}]" for n in fn.refs(c["fact_ids"])))
        lines.append("")
    lines += ["## Risks and open questions", ""] + [f"- {r.text} ({r.source_url})" for r in risks]
    a = page["audit"]
    lines += ["", f"*Traceability: {a['supported']} of {a['claims']} generated claims kept with a "
              f"cited fact; {a['dropped']} dropped (no fact or unsupported number). Idea {cid}.*", ""]
    for n in range(1, len(fn.order) + 1):
        f, u = fn.entry(n)
        lines.append(f"[^{n}]: {f.text} " + (f"<{u}>" if u else f"({f.source_url})"))
    return "\n".join(lines) + "\n"


DECK_CSS = """*{box-sizing:border-box}html,body{margin:0;height:100%;background:#16142a;
font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif}.slide{display:none;width:min(100vw,
calc(100vh*16/9));aspect-ratio:16/9;margin:auto;position:absolute;inset:0;background:#faf9ff;color:
#1d1b2e;padding:5% 6%;flex-direction:column}.slide.on{display:flex}.slide h1{font-size:clamp(28px,
4.6vw,64px);margin:0 0 .3em;line-height:1.1}.slide h2{font-size:clamp(20px,2.8vw,40px);margin:0 0
.6em;color:#534AB7}.slide ul{font-size:clamp(14px,1.6vw,24px);line-height:1.45;padding-left:1em;
margin:0}.slide li{margin:.35em 0}sup{color:#534AB7;font-size:.6em}.hyp{font-size:.7em;color:#8a6d00;
background:#fff4cc;border-radius:4px;padding:0 .35em;margin-left:.4em}.fn{margin-top:auto;font-size:
clamp(9px,.85vw,13px);color:#6b6889;border-top:1px solid #e3e0f5;padding-top:.6em;max-height:30%;
overflow:hidden}.fn a{color:#534AB7;word-break:break-all}.lead{font-size:clamp(16px,2vw,30px);
color:#4a4766}.nav{position:fixed;bottom:10px;right:14px;color:#aaa;font-size:12px}"""


def render_deck(page: dict, risks: list[Fact], ledger: dict[str, Fact]) -> str:
    slides = []
    title_fn = Footnotes(ledger)
    one = page["one_liner"]
    r = title_fn.refs(one["fact_ids"]) if one else []
    slides.append(f'<section class="slide"><h1>{_e(page["company_name"])}</h1>'
                  + (f'<p class="lead">{_e(one["text"])}<sup>{",".join(map(str, r))}</sup></p>' if one else "")
                  + _fn_block(title_fn) + "</section>")
    for sl in page["slides"]:
        fn = Footnotes(ledger)
        items = []
        for c in sl["claims"]:
            refs = fn.refs(c["fact_ids"])
            items.append(f"<li>{_e(c['text'])}"
                         + (f"<sup>{','.join(map(str, refs))}</sup>" if refs else "")
                         + ('<span class="hyp">hypothesis</span>' if c["label"] == "hypothesis" else "")
                         + "</li>")
        slides.append(f'<section class="slide"><h2>{_e(sl["title"])}</h2><ul>{"".join(items)}</ul>'
                      + _fn_block(fn) + "</section>")
    slides.append('<section class="slide"><h2>Risks and open questions</h2><ul>'
                  + "".join(f"<li>{_e(x.text)}</li>" for x in risks)
                  + '</ul><div class="fn">Generated by rules from M3 flags, M4 gaps and M5 coverage, '
                    'not by the LLM.</div></section>')
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{_e(page['company_name'])} pitch</title>
<style>{DECK_CSS}</style></head><body>{''.join(slides)}<div class="nav">← → to navigate</div>
<script>const s=[...document.querySelectorAll('.slide')];let i=0;const show=n=>{{i=Math.max(0,Math.min(s.length-1,n));
s.forEach((x,k)=>x.classList.toggle('on',k===i));location.hash=i+1}};
addEventListener('keydown',e=>{{if(['ArrowRight','PageDown',' '].includes(e.key))show(i+1);
if(['ArrowLeft','PageUp'].includes(e.key))show(i-1)}});addEventListener('click',e=>{{if(e.target.tagName!=='A')
show(i+(e.clientX>innerWidth/2?1:-1))}});show((parseInt(location.hash.slice(1))||1)-1);</script></body></html>"""


def _fn_block(fn: Footnotes) -> str:
    if not fn.order:
        return ""
    parts = []
    for n in range(1, len(fn.order) + 1):
        f, u = fn.entry(n)
        txt = _e(f.text if len(f.text) < 140 else f.text[:137] + "...")
        parts.append(f"{n}. {txt} " + (f'<a href="{_e(u)}" target="_blank" rel="noopener">{_e(u)}</a>'
                                       if u else f"({_e(f.source_url)})"))
    return '<div class="fn">' + "<br>".join(parts) + "</div>"


# ---------------------------------------------------------------- pipeline
def generate(llm: LLM, db: Database, s: Settings, cluster_id: str, out_dir: Path = OUT_DIR) -> dict:
    idea = load_idea(db, cluster_id)
    facts = build_ledger(idea)
    ledger = {f.id: f for f in facts}
    deck = llm.parse(PitchDeck, M10_PITCH_SYSTEM, f"FACT LEDGER:\n{ledger_prompt(facts)}",
                     model=s.model_main)
    page = verify_deck(deck, ledger)
    risks = risk_facts(idea) + [f for f in facts if f.kind == "risk"]
    folder = out_dir / cluster_id
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "deck.html").write_text(render_deck(page, risks, ledger), encoding="utf-8")
    (folder / "onepager.md").write_text(render_markdown(page, risks, ledger, cluster_id), encoding="utf-8")
    (folder / "ledger.json").write_text(json.dumps([f.to_dict() for f in facts], ensure_ascii=False,
                                                   indent=2), encoding="utf-8")
    (folder / "audit.json").write_text(json.dumps({"audit": page["audit"], "claims": page["claims"],
                                                   "raw_deck": deck.model_dump()},
                                                  ensure_ascii=False, indent=2), encoding="utf-8")
    rec = {"cluster_id": cluster_id, "company_name": page["company_name"],
           "deck": str(folder / "deck.html"), "onepager": str(folder / "onepager.md"),
           "audit": page["audit"], "created_at": datetime.now(timezone.utc).isoformat()}
    db.put_json("pitches", "cluster_id", cluster_id, rec)
    return rec
