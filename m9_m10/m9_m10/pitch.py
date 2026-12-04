"""M10 browser pitch deck: confirmed idea + validation report -> 6 structured slides ->
HTML deck (prev / next, full screen, speaker notes, sources per bullet).

Checks in code: slides in a fixed order; cited ids must exist in the report (others are
removed); a number without a citation is marked as an assumption."""
from __future__ import annotations

import re

from .common import BASE_CSS, E, clean_points, confirmed_brief, evidence_index, sources_html
from .prompts import M10_SYSTEM
from .schemas import PitchContent

SLIDE_ORDER = ("problem", "solution", "customer", "competition", "founder_fit", "next_steps")
_NUM = re.compile(r"\d")


def generate_pitch(llm, confirmed: dict, report: dict) -> dict:
    """llm: any object with json(schema, system, user, purpose=...) returning a schema instance."""
    out = llm.json(PitchContent, M10_SYSTEM, confirmed_brief(confirmed, report), purpose="m10_pitch")
    return check_pitch(out.model_dump(), evidence_index(report))


def check_pitch(content: dict, idx: dict) -> dict:
    flags = []
    by_key = {s["key"]: s for s in content["slides"]}
    missing = [k for k in SLIDE_ORDER if k not in by_key]
    if missing:
        flags.append(f"missing slide(s): {', '.join(missing)}")
    content["slides"] = [by_key[k] for k in SLIDE_ORDER if k in by_key]
    for s in content["slides"]:
        s["bullets"], dropped = clean_points(s["bullets"], idx)
        if dropped:
            flags.append(f"{s['key']}: {dropped} evidence id(s) not in the report were removed")
        for b in s["bullets"]:
            if not b["evidence_ids"] and _NUM.search(b["text"]) and not b["is_assumption"]:
                b["is_assumption"] = True             # a number without a source is an assumption
                flags.append(f"{s['key']}: uncited number marked as assumption: {b['text'][:60]}")
    content["checks"] = flags
    return content


def render_pitch(content: dict, report: dict) -> str:
    idx = evidence_index(report)
    slides = []
    for k, s in enumerate(content["slides"]):
        bullets = "".join(
            f'<li>{E(b["text"])}{" <span class=\'tag assume\'>assumption</span>" if b["is_assumption"] else ""}'
            f'{sources_html(b["evidence_ids"], idx)}</li>' for b in s["bullets"])
        slides.append(f'<section class="slide{" on" if k == 0 else ""}" data-key="{E(s["key"])}">'
                      f'<p class="tag">{k + 1} / {len(content["slides"])} · {E(s["key"].replace("_", " "))}</p>'
                      f'<h2>{E(s["title"])}</h2><ul>{bullets}</ul>'
                      f'<p class="note">{E(s["speaker_note"])}</p></section>')
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{E(content['title'])}</title>
<style>{BASE_CSS}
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
