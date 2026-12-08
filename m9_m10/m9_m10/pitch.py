"""M10 browser pitch deck: confirmed idea + validation report -> 6 structured slides ->
HTML deck (prev / next, full screen, speaker notes, sources per bullet).

Checks in code: slides in a fixed order; cited ids must exist in the report (others are
removed); a number without a citation is marked as an assumption."""
from __future__ import annotations

import re

from .common import (E, FONT_LINKS, FRESHNESS_JS, QUOTES, SANS, clean_points, confirmed_brief,
                     evidence_index,
                     highlight_numbers, report_stats, sources_html, esc_text)
from .prompts import M10_SYSTEM
from .schemas import PitchContent

SLIDE_ORDER = ("problem", "solution", "customer", "competition", "founder_fit", "next_steps")
_NUM = re.compile(r"\d")
SLIDE_LABEL = {"problem": "The problem", "solution": "Our solution", "customer": "Customer & opportunity",
                "competition": "Competition", "founder_fit": "Why us", "next_steps": "Next steps"}
SLIDE_HUE = {"problem": "#ff6b6b", "solution": "#5b8cff", "customer": "#22c3a6", "competition": "#f5a524",
              "founder_fit": "#b38bff", "next_steps": "#3ecf8e"}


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
""".replace("FONT", SANS)


def _bullet(b: dict, idx: dict, wide: bool) -> str:
    text = str(b["text"]).strip()
    is_quote = text[:1] in QUOTES and text[-1:] in QUOTES
    body = esc_text(text.strip(QUOTES)) if is_quote else highlight_numbers(text)
    cls = "it" + (" quote" if is_quote else "") + (" wide" if wide else "")
    tag = '<span class="tag">assumption</span>' if b["is_assumption"] else ""
    return f'<div class="{cls}"><p>{body}</p>{tag}{sources_html(b["evidence_ids"], idx, "Source")}</div>'


def render_pitch(content: dict, report: dict) -> str:
    idx = evidence_index(report)
    title = content["title"]
    short = re.split(r"\s[—–-]\s|:\s", title, maxsplit=1)
    brand = short[0]
    tagline = short[1] if len(short) > 1 else (report.get("idea") or {}).get("solution", "")
    n = len(content["slides"])
    kpis = "".join(f'<div class="kpi"><b>{E(v)}</b><span>{E(k)}</span></div>' for v, k in report_stats(report)[:3])
    pages = [f'<section class="page cover on" data-key="cover"><p class="kick">Investor pitch · evidence-backed</p>'
             f'<h1>{esc_text(brand)}</h1><p class="sub">{esc_text(tagline)}</p><div class="kpis">{kpis}</div>'
             f'<p class="note"><b>Notes</b> · Use ← → to move, F for full screen, N for notes. '
             f'Every fact on the following slides opens its public source.</p></section>']
    for k, s in enumerate(content["slides"], 1):
        bl = s["bullets"]
        one = len(bl) <= 2 or all(len(b["text"]) > 150 for b in bl)
        odd_last = len(bl) % 2 == 1 and not one
        items = "".join(_bullet(b, idx, odd_last and j == len(bl) - 1) for j, b in enumerate(bl))
        hue = SLIDE_HUE.get(s["key"], "#5b8cff")
        pages.append(
            f'<section class="slide page" data-key="{E(s["key"])}" style="--hue:{hue}">'
            f'<div class="head"><span class="num">{k:02d} / {n:02d}</span>'
            f'<span class="label">{E(SLIDE_LABEL.get(s["key"], s["key"].replace("_", " ")))}</span>'
            f'<span class="brand">{esc_text(brand)}</span></div>'
            f'<h2>{esc_text(s["title"])}</h2><div class="items{" one" if one else ""}">{items}</div>'
            f'<p class="note"><b>Speaker notes</b> · {esc_text(s["speaker_note"])}</p></section>')
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{E(title)}</title>{FONT_LINKS}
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
</script>{FRESHNESS_JS}</body></html>"""
