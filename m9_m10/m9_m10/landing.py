"""M9 customer landing page: confirmed idea + validation report -> structured copy ->
responsive HTML page with a sign-up form.

Checks in code: cited ids must exist in the report (others are removed); a problem
point without evidence is shown as "to be verified"; the price is always shown as an
assumption; up to three usable features."""
from __future__ import annotations

from urllib.parse import quote

from .common import BASE_CSS, E, clean_points, confirmed_brief, evidence_index, sources_html

from .drafts import landing_draft
from .style import style_css
from .prompts import M9_SYSTEM
from .schemas import LandingContent


def generate_landing(llm, confirmed: dict, report: dict) -> dict:
    """llm: any object with json(schema, system, user, purpose=...) returning a schema instance."""
    out = llm.json(LandingContent, M9_SYSTEM, confirmed_brief(confirmed, report), purpose="m9_landing")
    return check_landing(out.model_dump(), evidence_index(report), confirmed["idea"])


def check_landing(content: dict, idx: dict, idea: dict | None = None) -> dict:
    defaults = landing_draft(idea or {})
    for field in ("product_name", "headline", "subheadline", "solution", "cta_text", "signup_question"):
        content[field] = content[field].strip() or defaults[field]
    content["pricing"]["text"] = content["pricing"]["text"].strip() or defaults["pricing"]["text"]
    points = [point for point in content["problem_points"] if point["text"].strip()][:4]
    content["problem_points"], dropped = clean_points(points or defaults["problem_points"], idx)
    content["pricing"]["is_assumption"] = True        # no price has been validated with users
    flags = []
    if dropped:
        flags.append(f"{dropped} evidence id(s) not in the report were removed")
    for p in content["problem_points"]:
        p["unverified"] = not p["evidence_ids"]
    if any(p["unverified"] for p in content["problem_points"]):
        flags.append("some problem points cite no evidence; shown as 'to be verified'")
    content["features"] = [feature for feature in content["features"] if feature["title"].strip() and feature["description"].strip()][:3]
    content["checks"] = flags
    return content


def render_landing(content: dict, report: dict, gen_id: str, api_base: str = "") -> str:
    idx = evidence_index(report)
    signup_url = f"{api_base}/api/generations/{quote(gen_id, safe='')}/signups"
    pts = "".join(f'<li>{E(p["text"])} {"<span class=\'tag assume\'>to be verified</span>" if p.get("unverified") else ""}'
                  f'{sources_html(p["evidence_ids"], idx)}</li>' for p in content["problem_points"])
    feats = "".join(f'<div class="card"><h3>{E(f["title"])}</h3><p>{E(f["description"])}</p></div>'
                    for f in content["features"])
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{E(content['product_name'])}</title>
<style>{BASE_CSS}{style_css(report)}
body{{overflow-wrap:anywhere}}
.wrap{{width:min(1100px,100% - 32px);margin:auto;padding:24px 0 64px}}
.hero{{border-radius:var(--surface-radius);padding:clamp(24px,7vw,88px);background:linear-gradient(130deg,var(--tint),var(--card));border:1px solid var(--line)}}
.brand{{font-weight:750;color:var(--accent)}}h1{{font:700 clamp(36px,7vw,86px)/1.02 var(--display);letter-spacing:-.045em;margin:.25em 0;max-width:20ch}}
h2{{font:700 clamp(24px,4vw,42px)/1.12 var(--display);letter-spacing:-.02em}}
.primary{{display:inline-block;background:var(--accent);color:var(--button-ink);text-decoration:none;padding:12px 20px;border-radius:8px;font-weight:700}}
:focus-visible{{outline:3px solid var(--accent);outline-offset:3px}}
.sub{{color:var(--muted);font-size:19px}}.grid{{display:grid;gap:14px;grid-template-columns:repeat(auto-fit,minmax(min(100%,220px),1fr))}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:16px}}
section{{margin:0;padding:clamp(22px,5vw,54px) clamp(4px,3vw,32px);border-bottom:1px solid var(--line)}}ul.pts li{{margin:10px 0}}.src{{font-size:13px;color:var(--muted)}}
form{{display:grid;gap:10px;max-width:480px}}input,textarea,button{{font:inherit;padding:10px;border-radius:8px;
border:1px solid var(--line);background:var(--card);color:var(--fg)}}button{{background:var(--accent);color:var(--button-ink);border:0;cursor:pointer}}
textarea,input[type=email]{{width:100%}}#signup{{background:var(--tint);border-radius:20px;margin-top:32px}}
.layout{{display:grid;grid-template-columns:minmax(0,3fr) minmax(0,2fr);gap:16px;align-items:start}}
@media(max-width:700px){{.layout{{grid-template-columns:minmax(0,1fr)}}}}
.price{{font-size:22px;font-weight:600}}</style></head><body><div class="wrap">
<header class="hero"><p class="brand">{E(content['product_name'])}</p>
<h1>{E(content['headline'])}</h1><p class="sub">{E(content['subheadline'])}</p>
<a class="primary" href="#signup">{E(content['cta_text'])}</a></header>
<section><h2>The problem</h2><ul class="pts">{pts}</ul></section>
<section><h2>Our approach</h2><p>{E(content['solution'])}</p><div class="grid">{feats}</div></section>
<div class="layout"><section><h2>Pricing</h2><p class="price">{E(content['pricing']['text'])}</p>
<p><span class="tag assume">proposed price - assumption, not yet validated</span></p></section>
<section id="signup"><h2>{E(content['cta_text'])}</h2>
<form id="f" data-signup-url="{E(signup_url)}"><label>Email<input name="email" type="email" required autocomplete="email" placeholder="you@example.com"></label>
<label>{E(content['signup_question'])}<textarea name="reason" rows="3" maxlength="1000"></textarea></label>
<label><input type="checkbox" name="would_use"> I would use this</label>
<button>{E(content['cta_text'])}</button><p id="msg" class="sub" role="status"></p></form></section></div></div>
<script>
const form=document.getElementById('f'), message=document.getElementById('msg');
form.addEventListener('submit',async e=>{{e.preventDefault();const fd=new FormData(form);
const button=form.querySelector('button');button.disabled=true;message.textContent='Saving…';
try{{const r=await fetch(form.dataset.signupUrl,{{method:'POST',headers:{{'Content-Type':'application/json'}},
body:JSON.stringify({{email:fd.get('email'),reason:fd.get('reason')||'',would_use:!!fd.get('would_use')}})}});
if(!r.ok)throw new Error('Signup failed');
form.reset();message.textContent='Thanks - your response was saved.';
}}catch{{message.textContent='Could not save, please try again.';}}
finally{{button.disabled=false;}}}});
</script></body></html>"""
