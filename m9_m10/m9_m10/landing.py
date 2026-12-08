"""M9 customer landing page: confirmed idea + validation report -> structured copy ->
responsive HTML page with a sign-up form.

Checks in code: cited ids must exist in the report (others are removed); a problem
point without evidence is shown as "to be verified"; the price is always shown as an
assumption; up to three usable features."""
from __future__ import annotations

from urllib.parse import quote

from .common import BASE_CSS, E, clean_points, confirmed_brief, evidence_index, sources_html

from .drafts import landing_draft
from .style import choose_style, style_css
from .templates_css import LANDING_CSS
from .landing_storefront import STOREFRONT_CSS, STOREFRONT_SCRIPT, difference_section, page_link, storefront
from .prompts import M9_SYSTEM
from .schemas import LandingContent, LandingOptions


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


def render_landing(content: dict, report: dict, gen_id: str, api_base: str = "",
                   *, generated_hero_url: str = "") -> str:
    idx = evidence_index(report)
    signup_url = f"{api_base}/api/generations/{quote(gen_id, safe='')}/signups"
    pts = "".join(f'<li>{E(p["text"])} {"<span class=\'tag assume\'>to be verified</span>" if p.get("unverified") else ""}'
                  f'{sources_html(p["evidence_ids"], idx)}</li>' for p in content["problem_points"])
    theme, _, _ = choose_style(report)
    name = E(content["product_name"])
    options = LandingOptions.model_validate(content.get("page_options") or {})
    extras = storefront(options, E(content["headline"]))
    primary = page_link(options.product_action, "primary")
    signup_label = E(content["cta_text"])
    signup_link = f'<a href="#signup">{signup_label}</a>'
    nav_action = primary or signup_link
    help_links = []
    if primary:
        help_links.append(signup_link)
    if extras["support"]:
        help_links.append('<a href="#support">Contact &amp; FAQs</a>')
    help_html = f'<div class="help-links">{" ".join(help_links)}</div>' if help_links else ""
    if not primary:
        primary = f'<a class="primary" href="#signup">{signup_label} <span aria-hidden="true">↗</span></a>'
    mark = E(content["product_name"][0].upper()) if content["product_name"] else ""
    features = "".join(
        f'<li><span class="symbol" aria-hidden="true">{number:02}</span><div><strong>{E(feature["title"])}</strong>'
        f'<small>{E(feature["description"])}</small></div></li>'
        for number, feature in enumerate(content["features"], 1)
    )
    nameplate = f'<span class="brand"><span class="mark" aria-hidden="true">{mark}</span>{name}</span>'
    intro = f"""<div class="intro"><h1>{E(content['headline'])}</h1><p class="sub">{E(content['subheadline'])}</p>
{primary}{help_html}{extras['offer']}</div>"""
    product_hero = ""
    hero_media = extras["gallery"]
    if not hero_media and (options.hero_image or generated_hero_url):
        photo = options.hero_image
        url = photo.url if photo else generated_hero_url
        alt = photo.alt if photo else ""
        caption = '<figcaption>Concept image</figcaption>' if photo is None else ""
        hero_media = (f'<figure class="editorial-image"><img src="{E(url)}" alt="{E(alt)}" '
                      f'fetchpriority="high" decoding="async" referrerpolicy="no-referrer">{caption}</figure>')
    if hero_media:
        product_hero = f'<div class="product-hero">{hero_media}{intro}</div>'
        intro = ""
    evidence = f'<section class="problem"><h2>The problem</h2><ul class="pts">{pts}</ul></section>'
    solution = E(content["solution"])
    steps = f'<ul class="capabilities">{features}</ul>' if features else ""
    if theme == "operations":
        main = f"""<section class="hero workflow-hero">{intro}
<div class="workflow"><div class="workflow-title"><div><h2>How it works</h2><p>{solution}</p></div></div>{steps}</div>
</section>{evidence}"""
    elif theme == "community":
        main = f"""<section class="hero service-hero">{intro}
<div class="service-panel"><div class="service-lead"><div><h2>How it works</h2><p>{solution}</p></div></div>{steps}</div>
</section>{evidence}"""
    elif theme == "field":
        main = f"""<section class="hero field-hero">{intro}<div class="field-spec">
<h2>How it works</h2><p>{solution}</p>{steps}</div></section>{evidence}"""
    else:
        main = f"""<div class="hero editorial-hero">{intro}{evidence}</div>
<section class="editorial-method"><div><h2>How it works</h2><p>{solution}</p></div>{steps}</section>"""
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{E(content['product_name'])}</title>
<style>{BASE_CSS}{style_css(report, landing=True)}{LANDING_CSS}{STOREFRONT_CSS}</style></head>
<body data-style="{theme}">{extras['announcement']}<div class="wrap">
<header class="masthead">{nameplate}{nav_action}</header>
{extras['breadcrumbs']}
<main class="{'preview-has-gallery' if product_hero else ''}">{product_hero}{main}
{difference_section(options, report)}
<div class="layout"><section><h2>Pricing</h2><p class="price">{E(content['pricing']['text'])}</p>
<p><span class="tag assume">proposed price - assumption, not yet validated</span></p></section>
<section id="signup"><h2>{E(content['cta_text'])}</h2>
<form id="f" data-signup-url="{E(signup_url)}"><label>Email<input name="email" type="email" required autocomplete="email" placeholder="you@example.com"></label>
<label>{E(content['signup_question'])}<textarea name="reason" rows="3" maxlength="1000"></textarea></label>
<label><input type="checkbox" name="would_use"> I would use this</label>
<button>{E(content['cta_text'])}</button><p id="msg" class="sub" role="status"></p></form></section></div>{extras['support']}</main></div>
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
{STOREFRONT_SCRIPT}
</script></body></html>"""
