"""M10 browser pitch deck: confirmed idea + validation report -> 6 structured slides ->
HTML deck (prev / next, full screen, speaker notes, sources per bullet).

Checks in code: slides in a fixed order; cited ids must exist in the report (others are
removed); a claim without a citation is marked as an assumption."""
from __future__ import annotations

from .common import BASE_CSS, E, clean_points, confirmed_brief, evidence_index, sources_html
from .drafts import SLIDE_ORDER, pitch_draft
from .style import style_css
from .prompts import M10_SYSTEM
from .schemas import PitchContent



def generate_pitch(llm, confirmed: dict, report: dict) -> dict:
    """llm: any object with json(schema, system, user, purpose=...) returning a schema instance."""
    out = llm.json(PitchContent, M10_SYSTEM, confirmed_brief(confirmed, report), purpose="m10_pitch")
    return check_pitch(out.model_dump(), evidence_index(report), confirmed["idea"])


def check_pitch(content: dict, idx: dict, idea: dict | None = None) -> dict:
    flags = []
    by_key = {}
    draft = pitch_draft(idea or {})
    defaults = {slide["key"]: slide for slide in draft["slides"]}
    for slide in content["slides"]:
        if slide["title"].strip() and any(b["text"].strip() for b in slide["bullets"]):
            by_key.setdefault(slide["key"], slide)
    content["title"] = content["title"].strip() or draft["title"]
    missing = [k for k in SLIDE_ORDER if k not in by_key]
    if missing:
        flags.append(f"missing slide(s): {', '.join(missing)}")
    content["slides"] = [by_key.get(k, defaults[k]) for k in SLIDE_ORDER]
    for s in content["slides"]:
        bullets = [bullet for bullet in s["bullets"] if bullet["text"].strip()][:4]
        s["bullets"], dropped = clean_points(bullets, idx)
        if dropped:
            flags.append(f"{s['key']}: {dropped} evidence id(s) not in the report were removed")
        for b in s["bullets"]:
            if not b["evidence_ids"] and not b["is_assumption"]:
                b["is_assumption"] = True
                flags.append(f"{s['key']}: uncited claim marked as assumption: {b['text'][:60]}")
    content["checks"] = flags
    return content


def render_pitch(content: dict, report: dict) -> str:
    idx = evidence_index(report)
    if [slide["key"] for slide in content["slides"]] != list(SLIDE_ORDER):
        from copy import deepcopy

        content = check_pitch(deepcopy(content), idx, report.get("idea"))
    slides = []
    for k, s in enumerate(content["slides"]):
        bullets = "".join(
            f'<li>{E(b["text"])}{" <span class=\'tag assume\'>assumption</span>" if b["is_assumption"] else ""}'
            f'{sources_html(b["evidence_ids"], idx)}</li>' for b in s["bullets"])
        slides.append(f'<section class="slide{" on" if k == 0 else ""}" data-key="{E(s["key"])}">'
                      f'<p class="chapter">{E(s["key"].replace("_", " "))}</p>'
                      f'<h2>{E(s["title"])}</h2><ul class="claims">{bullets}</ul>'
                      f'<p class="note">{E(s["speaker_note"])}</p></section>')
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{E(content['title'])}</title>
<style>{BASE_CSS}{style_css(report)}
body{{background:linear-gradient(135deg,var(--bg) 40%,var(--tint));height:100dvh;overflow:hidden;display:grid;grid-template-rows:minmax(0,1fr) auto}}.slide{{display:none;min-height:0;padding:clamp(20px,6vh,68px) max(5vw,calc((100vw - 1080px)/2));overflow:auto}}
.slide.on{{display:block}}h2{{font:700 clamp(30px,6vw,76px)/1.04 var(--display);letter-spacing:-.035em;margin:.3em 0 .55em;overflow-wrap:anywhere}}li{{margin:12px 0;font-size:clamp(16px,2vw,22px)}}
.chapter{{color:var(--accent);font-weight:700;text-transform:uppercase;letter-spacing:.13em}}
.claims{{list-style:none;padding:0;margin:0}}.claims>li{{border-top:1px solid var(--line);padding:12px 0;overflow-wrap:anywhere}}
.slide[data-key="solution"] .claims{{background:var(--card);border-left:5px solid var(--accent);border-radius:var(--surface-radius);padding:12px 20px}}
.slide[data-key="solution"] .claims>li:first-child{{border:0}}
.slide[data-key="next_steps"] .claims{{list-style:decimal;padding-left:1.5em}}
.slide[data-key="next_steps"] .claims>li::marker{{color:var(--accent);font-weight:bold}}
nav button:disabled{{opacity:.45;cursor:default}}#status{{min-width:3em;text-align:center}}
:focus-visible{{outline:3px solid var(--accent);outline-offset:3px}}
.src{{font-size:13px;color:var(--muted)}}.note{{display:none;color:var(--muted);border-top:1px solid var(--line);padding-top:8px}}
body.notes .note{{display:block}}nav{{grid-row:2;min-height:66px;padding:8px;display:flex;flex-wrap:wrap;gap:4px;
align-items:center;justify-content:center;border-top:1px solid var(--line);background:var(--card)}}
nav button{{font:inherit;padding:6px clamp(6px,1.3vw,14px);border-radius:8px;border:1px solid var(--line);background:var(--bg);color:var(--fg);cursor:pointer}}
</style></head><body>{''.join(slides)}
<nav><button id="prev">← Prev</button><span id="status" aria-live="polite"></span><button id="next">Next →</button>
<button id="notes">Notes</button><button id="fs">Full screen</button></nav>
<script>
const prev=document.getElementById("prev"),next=document.getElementById("next");
const notes=document.getElementById("notes"),fs=document.getElementById("fs"),status=document.getElementById("status");
const S=[...document.querySelectorAll('.slide')];let i=0;
const go=n=>{{S[i].classList.remove('on');i=Math.max(0,Math.min(S.length-1,n));S[i].classList.add('on');S[i].scrollTop=0;
prev.disabled=i===0;next.disabled=i===S.length-1;status.textContent=(i+1)+' / '+S.length;}};
go(0);
prev.onclick=()=>go(i-1);next.onclick=()=>go(i+1);notes.onclick=()=>document.body.classList.toggle('notes');
fs.disabled=!document.fullscreenEnabled;
fs.onclick=async()=>{{try{{if(document.fullscreenElement)await document.exitFullscreen();
else await document.documentElement.requestFullscreen();}}catch{{fs.textContent='Full screen unavailable';}}}};
addEventListener('keydown',e=>{{if(e.defaultPrevented||e.altKey||e.ctrlKey||e.metaKey||e.target.closest('input,textarea,select,[contenteditable]')||(e.key===' '&&e.target.closest('button,a,summary')))return;
if(['ArrowRight','PageDown',' '].includes(e.key)){{e.preventDefault();go(i+1);}}
if(['ArrowLeft','PageUp'].includes(e.key)){{e.preventDefault();go(i-1);}}if(e.key==='f')fs.onclick();}});
</script></body></html>"""
