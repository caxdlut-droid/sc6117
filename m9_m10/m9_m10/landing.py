"""M9 customer landing page: confirmed idea + validation report -> structured copy ->
responsive HTML page with a sign-up form.

Checks in code: cited ids must exist in the report (others are removed); a problem
point without evidence is shown as "to be verified"; the price is always shown as an
assumption; exactly three features."""
from __future__ import annotations

from .common import BASE_CSS, E, clean_points, confirmed_brief, evidence_index, sources_html
from .prompts import M9_SYSTEM
from .schemas import LandingContent


def generate_landing(llm, confirmed: dict, report: dict) -> dict:
    """llm: any object with json(schema, system, user, purpose=...) returning a schema instance."""
    out = llm.json(LandingContent, M9_SYSTEM, confirmed_brief(confirmed, report), purpose="m9_landing")
    return check_landing(out.model_dump(), evidence_index(report))


def check_landing(content: dict, idx: dict) -> dict:
    content["problem_points"], dropped = clean_points(content["problem_points"], idx)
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


def render_landing(content: dict, report: dict, gen_id: str, api_base: str = "") -> str:
    idx = evidence_index(report)
    pts = "".join(f'<li>{E(p["text"])} {"<span class=\'tag assume\'>to be verified</span>" if p.get("unverified") else ""}'
                  f'{sources_html(p["evidence_ids"], idx)}</li>' for p in content["problem_points"])
    feats = "".join(f'<div class="card"><h3>{E(f["title"])}</h3><p>{E(f["description"])}</p></div>'
                    for f in content["features"])
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{E(content['product_name'])}</title>
<style>{BASE_CSS}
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
