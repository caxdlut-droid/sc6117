"""M10 browser pitch deck: confirmed idea + validation report -> 6 structured slides ->
HTML deck (prev / next, full screen, speaker notes, sources per bullet).

Checks in code: slides in a fixed order; cited ids must exist in the report (others are
removed); a claim without a citation is marked as an assumption."""
from __future__ import annotations

from .common import BASE_CSS, E, clean_points, confirmed_brief, evidence_index, sources_html
from .drafts import SLIDE_ORDER, pitch_draft
from .style import style_css
from .pitch_support import pitch_support
from .templates_css import PITCH_CSS
from .prompts import M10_SYSTEM
from .schemas import PitchContent



def generate_pitch(llm, confirmed: dict, report: dict) -> dict:
    """llm: any object with json(schema, system, user, purpose=...) returning a schema instance."""
    out = llm.json(PitchContent, M10_SYSTEM, confirmed_brief(confirmed, report), purpose="m10_pitch")
    return prepare_pitch(out.model_dump(), confirmed["idea"], report)


def prepare_pitch(content: dict, idea: dict, report: dict) -> dict:
    """Fill thin generated slides from the report; user edits remain author-controlled."""
    content = check_pitch(content, evidence_index(report), idea)
    support = pitch_support(idea, report)
    for slide in content["slides"]:
        bullets = slide["bullets"]
        if slide["key"] in {"competition", "founder_fit"} and all(
            bullet["text"].lower() in {"to be validated", "待验证"} for bullet in bullets
        ) and support[slide["key"]]:
            bullets.clear()
        existing = {bullet["text"].casefold().strip(' .。“”"') for bullet in bullets}
        extras = []
        for candidate in support[slide["key"]]:
            if candidate["text"].casefold().strip(' .。“”"') in existing:
                continue
            if slide["key"] == "competition":
                same = next((bullet for bullet in bullets if bullet["evidence_ids"] == candidate["evidence_ids"]), None)
                if same is not None:
                    # Complete a bare competitor label without adding a second card.
                    name = candidate["text"].split(" (", 1)[0]
                    if same["text"].strip().casefold() == name.casefold():
                        same.update(candidate)
                    continue
            extras.append(candidate)
        if len(bullets) < 3:
            bullets.extend(extras[:4 - len(bullets)])
    return content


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
    def references(bullet):
        assumption = ' <span class="tag assume">assumption</span>' if bullet["is_assumption"] else ""
        return assumption + sources_html(bullet["evidence_ids"], idx)

    sections = {
        "problem": "Problem", "solution": "Product", "customer": "Customer & opportunity",
        "competition": "Alternatives", "founder_fit": "Founder fit", "next_steps": "Next steps",
    }
    slides = []
    default_titles = {slide["key"]: slide["title"].lower() for slide in pitch_draft({})["slides"]}
    for k, slide in enumerate(content["slides"]):
        key = slide["key"]
        title = slide["title"]
        bullets = slide["bullets"]
        takeaways = {key.replace("_", " "), sections[key].lower(), default_titles[key]}
        promoted = None
        if bullets and title.strip().lower().rstrip(".:") in takeaways and len(bullets[0]["text"]) <= 110:
            promoted, *bullets = bullets
            title = promoted["text"]
        supporting = "".join(f'<li>{E(b["text"])}{references(b)}</li>' for b in bullets)
        claims = f'<ul class="claims">{supporting}</ul>' if supporting else ""
        css_class = "stage-content has-support" if supporting else "stage-content"
        if key in {"competition", "founder_fit"} and not promoted and len(bullets) > 1:
            css_class = "stage-content comparison"
        evidence = references(promoted) if promoted else ""
        slides.append(
            f'<section class="slide{" on" if k == 0 else ""}" data-key="{E(key)}"><div class="stage">'
            f'<header class="stage-head"><b>{E(content["title"])}</b>'
            f'<span class="chapter">{E(sections[key])}</span></header>'
            f'<div class="{css_class}"><div class="takeaway"><h2>{E(title)}</h2>{evidence}</div>{claims}</div>'
            f'<p class="note">{E(slide["speaker_note"])}</p></div></section>'
        )
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{E(content['title'])}</title>
<style>{BASE_CSS}{style_css(report)}{PITCH_CSS}</style></head><body>{''.join(slides)}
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
