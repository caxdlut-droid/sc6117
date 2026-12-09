"""M9 customer landing page: confirmed idea + validation report -> structured copy ->
responsive HTML page with a sign-up form.

Checks in code: cited ids must exist in the report (others are removed); a problem
point without evidence is shown as "to be verified"; the price is always shown as an
assumption; up to three usable features."""
from __future__ import annotations

from urllib.parse import quote

from .common import BASE_CSS, E, clean_points, confirmed_brief, evidence_index, safe_source_url

from .style import choose_style, style_css
from .templates_css import LANDING_CSS
from .landing_storefront import STOREFRONT_CSS, STOREFRONT_SCRIPT, difference_section, page_link, storefront
from .prompts import M9_SYSTEM
from .schemas import LandingContent, LandingOptions


def generate_landing(llm, confirmed: dict, report: dict) -> dict:
    """llm: any object with json(schema, system, user, purpose=...) returning a schema instance."""
    out = llm.json(LandingContent, M9_SYSTEM, confirmed_brief(confirmed, report, landing=True), purpose="m9_landing")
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


def _visitor_summary(content: dict, report: dict) -> str:
    """Summarize what a visitor can do and what the team is still validating."""
    idea = report.get("idea") or {}
    audience = (idea.get("target_customer") or "").strip()
    trial = (content.get("solution") or "").strip()
    items = [("Who it’s for", audience, ""), ("What you can try", trial, "")]

    nearest = (report.get("idea_check") or {}).get("nearest") or []
    matched = {row["cluster_id"] for row in nearest
               if row.get("cluster_id") and row.get("relation") == "same_problem"}
    for pain in report.get("pains") or []:
        fit = pain.get("fit") or {}
        if not (fit.get("matches_idea") or fit.get("idea_relation") == "same_problem"
                or fit.get("cluster_id") in matched):
            continue
        gaps = (pain.get("competitor_scan") or {}).get("gaps") or []
        gap = next((gap for gap in gaps if (gap.get("gap") or "").strip()), None)
        if gap:
            items.append(("What we’re validating", gap["gap"], safe_source_url(gap.get("source_url") or "")))
            break

    cells = []
    for label, detail, url in items:
        if detail and detail.casefold() not in {"unknown", "to be validated", "solution to be validated", "待验证", "方案待验证"}:
            source = f' <a href="{E(url)}" target="_blank" rel="noopener">Source</a>' if url else ""
            cells.append(f'<div><dt>{label}</dt><dd>{E(detail)}{source}</dd></div>')
    return f'<dl class="visitor-summary" aria-label="Is this for me?">{"".join(cells)}</dl>' if cells else ""


def _pain_card(point: dict, idx: dict) -> str:
    refs = [ref for ref in point["evidence_ids"] if ref in idx]
    quote_text = next((idx[ref]["quote"].strip() for ref in refs
                       if safe_source_url(idx[ref]["source_url"]) and idx[ref]["quote"].strip()), "")
    snippet = quote_text[:170].rstrip() + ("…" if len(quote_text) > 170 else "")
    same_text = quote_text.casefold().strip(" .。") == point["text"].casefold().strip(" .。")
    excerpt = f'<blockquote>{E(snippet)}</blockquote>' if snippet and not same_text else ""
    sources = []
    for ref in refs:
        item = idx[ref]
        url = safe_source_url(item["source_url"])
        if url:
            sources.append(f'<li><a href="{E(url)}" target="_blank" rel="noopener">Read original feedback</a></li>')
        else:
            sources.append(f'<li>{E(item["quote"][:220])}</li>')
    details = (f'<details class="src"><summary>Sources ({len(sources)})</summary><ul>{"".join(sources)}</ul></details>'
               if sources else '<span class="tag assume">to be verified</span>')
    return f'<li class="pain-card"><p>{E(point["text"])}</p>{excerpt}{details}</li>'


def render_landing(content: dict, report: dict, gen_id: str, api_base: str = "",
                   *, generated_hero_url: str = "") -> str:
    idx = evidence_index(report)
    signup_url = f"{api_base}/api/generations/{quote(gen_id, safe='')}/signups"
    pts = "".join(_pain_card(point, idx) for point in content["problem_points"])
    theme, _, _ = choose_style(report)
    name = E(content["product_name"])
    options = LandingOptions.model_validate(content.get("page_options") or {})
    extras = storefront(options, E(content["headline"]))
    primary = page_link(options.product_action, "primary")
    signup_label = E(content["cta_text"])
    signup_link = f'<a href="#signup">{signup_label}</a>'
    nav_action = primary or f'<a class="primary nav-cta" href="#signup">{signup_label}</a>'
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
    quotes_caption = ('<p class="landing-eyebrow">Early access · built from real user feedback</p>'
                      if any(ref in idx for point in content["problem_points"] for ref in point["evidence_ids"]) else "")
    intro = f"""<div class="intro">{quotes_caption}<h1>{E(content['headline'])}</h1><p class="sub">{E(content['subheadline'])}</p>
<div class="hero-actions">{primary}<a class="evidence-cta" href="#problem">See the evidence</a></div>
{help_html}{extras['offer']}</div>"""
    hero_media = extras["gallery"]
    if not hero_media and (options.hero_image or generated_hero_url):
        photo = options.hero_image
        url = photo.url if photo else generated_hero_url
        alt = photo.alt if photo else ""
        caption = '<figcaption>Concept image</figcaption>' if photo is None else ""
        hero_media = (f'<figure class="editorial-image"><img src="{E(url)}" alt="{E(alt)}" '
                      f'fetchpriority="high" decoding="async" referrerpolicy="no-referrer">{caption}</figure>')
    if hero_media:
        product_hero = (f'<section class="product-hero evidence-hero">{intro}'
                        f'<div class="hero-proof">{hero_media}</div></section>')
    else:
        product_hero = f'<section class="hero">{intro}</section>'
    has_public_quotes = any(safe_source_url((idx.get(ref) or {}).get("source_url") or "")
                            for point in content["problem_points"] for ref in point["evidence_ids"])
    feedback_title = "What people are saying today" if has_public_quotes else "The problem"
    evidence = (f'<div class="problem-evidence"><p class="landing-eyebrow">{feedback_title}</p>'
                f'<h2 id="problem-heading">Sound familiar?</h2><ul class="pts">{pts}</ul></div>')
    solution = E(content["solution"])
    steps = f'<ul class="capabilities">{features}</ul>' if features else ""
    if theme == "operations":
        main = f"""<section class="hero workflow-hero">
<div id="approach" class="workflow"><div class="workflow-title"><div><p class="landing-eyebrow">Our approach</p><h2>A better way with {name}</h2><p>{solution}</p></div></div>{steps}</div>
</section>"""
    elif theme == "community":
        main = f"""<section class="hero service-hero">
<div id="approach" class="service-panel"><div class="service-lead"><div><p class="landing-eyebrow">Our approach</p><h2>A better way with {name}</h2><p>{solution}</p></div></div>{steps}</div>
</section>"""
    elif theme == "field":
        main = f"""<section class="hero field-hero"><div id="approach" class="field-spec">
<p class="landing-eyebrow">Our approach</p><h2>A better way with {name}</h2><p>{solution}</p>{steps}</div></section>"""
    else:
        main = f"""<section id="approach" class="editorial-method"><div><p class="landing-eyebrow">Our approach</p><h2>A better way with {name}</h2><p>{solution}</p></div>{steps}</section>"""
    visitor_summary = _visitor_summary(content, report)
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{name} · {E(content['headline'])}</title>
<meta name="description" content="{E(content['subheadline'])}">
<style>{BASE_CSS}{style_css(report, landing=True)}{LANDING_CSS}{STOREFRONT_CSS}</style></head>
<body data-style="{theme}">{extras['announcement']}
<header class="landing-nav"><div class="wrap masthead">{nameplate}
<nav aria-label="Page sections"><a href="#problem">Problem</a><a href="#approach">How it works</a><a href="#pricing">Pricing</a></nav>
{nav_action}</div></header><div class="wrap">
{extras['breadcrumbs']}
<main class="{'preview-has-gallery' if hero_media else ''}">{product_hero}{visitor_summary}
<section id="problem" class="problem-response" aria-labelledby="problem-heading">{evidence}{main}</section>
{difference_section(options)}
<div class="layout"><section id="pricing"><h2>Pricing</h2><p class="price">{E(content['pricing']['text'])}</p>
<p><span class="tag assume">proposed price - assumption, not yet validated</span></p></section>
<section id="signup"><h2>Be the first to try {name}</h2><p>{E(content["subheadline"])}</p>
<form id="f" data-signup-url="{E(signup_url)}"><label>Email<input name="email" type="email" required autocomplete="email" placeholder="you@example.com"></label>
<label>{E(content['signup_question'])}<textarea name="reason" rows="3" maxlength="1000" placeholder="Optional - it helps us build the right thing"></textarea></label>
<label><input type="checkbox" name="would_use" checked> I would use this</label>
<button>{E(content['cta_text'])}</button><p id="msg" class="sub" role="status"></p></form></section></div>{extras['support']}</main><footer class="landing-footer">© {name} · Problem statements link to public sources · pricing is a proposal, not a promise.</footer></div>
<script>
const form=document.getElementById('f'), message=document.getElementById('msg');
form.addEventListener('submit',async e=>{{e.preventDefault();const fd=new FormData(form);
const button=form.querySelector('button');button.disabled=true;message.textContent='Saving…';
try{{const r=await fetch(form.dataset.signupUrl,{{method:'POST',headers:{{'Content-Type':'application/json'}},
body:JSON.stringify({{email:fd.get('email'),reason:fd.get('reason')||'',would_use:!!fd.get('would_use')}})}});
if(!r.ok)throw new Error('Signup failed');
form.reset();message.textContent='Thanks - you are on the list.';
}}catch{{message.textContent='Could not save, please try again.';}}
finally{{button.disabled=false;}}}});
{STOREFRONT_SCRIPT}
</script></body></html>"""
