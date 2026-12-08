"""M9 customer landing page: confirmed idea + validation report -> structured copy ->
responsive HTML page with a sign-up form.

Checks in code: cited ids must exist in the report (others are removed); a problem
point without evidence is shown as "to be verified"; the price is always shown as an
assumption; exactly three features."""
from __future__ import annotations

from .common import (E, FONT_LINKS, FRESHNESS_JS, SANS, clean_points, clip, confirmed_brief,
                     evidence_index,
                     platform_name, quotes_for, report_stats, sources_html, esc_text)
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


_LANDING_CSS = """
:root{--ink:#0b1020;--ink2:#3b4256;--muted:#6b7285;--line:#e6e8ef;--bg:#ffffff;--soft:#f6f7fb;
--a1:#5b5bf7;--a2:#22c3e6;--a3:#b05bf7;--warn:#b26a00;--warnbg:#fff6e5;--ok:#0f9d6b;
--grad:linear-gradient(120deg,var(--a1),var(--a3) 55%,var(--a2));--r:18px;
--shadow:0 1px 2px rgba(16,24,40,.04),0 12px 32px -12px rgba(16,24,40,.14)}
*{box-sizing:border-box}html{scroll-behavior:smooth}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.6 FONT;-webkit-font-smoothing:antialiased}
a{color:var(--a1);text-decoration:none}a:hover{text-decoration:underline}
.wrap{max-width:1120px;margin:0 auto;padding:0 24px}
nav.top{position:sticky;top:0;z-index:20;backdrop-filter:saturate(1.6) blur(14px);
background:rgba(255,255,255,.72);border-bottom:1px solid rgba(230,232,239,.7)}
nav.top .wrap{display:flex;align-items:center;gap:28px;height:64px}
.brand{display:flex;align-items:center;gap:10px;font-weight:700;font-size:17px;color:var(--ink);letter-spacing:-.01em}
.logo{width:30px;height:30px;border-radius:9px;background:var(--grad);display:grid;place-items:center;
color:#fff;font-weight:800;font-size:15px;box-shadow:0 6px 16px -6px var(--a1)}
nav.top .links{display:flex;gap:22px;margin-left:auto;font-size:14.5px}nav.top .links a{color:var(--ink2)}
.btn{display:inline-flex;align-items:center;gap:8px;border-radius:999px;padding:12px 22px;font:600 15px/1 FONT;
border:1px solid transparent;cursor:pointer;transition:transform .15s,box-shadow .15s;text-decoration:none!important}
.btn.primary{background:var(--ink);color:#fff;box-shadow:0 8px 24px -10px rgba(11,16,32,.6)}
.btn.primary:hover{transform:translateY(-1px);box-shadow:0 12px 28px -10px rgba(11,16,32,.7)}
.btn.ghost{background:#fff;color:var(--ink);border-color:var(--line)}.btn.ghost:hover{border-color:#c9cdd9}
.btn.sm{padding:9px 16px;font-size:14px}
header.hero{position:relative;overflow:hidden;padding:96px 0 72px}
header.hero:before{content:"";position:absolute;inset:-30% -10% auto;height:120%;z-index:-1;
background:radial-gradient(40% 50% at 20% 30%,rgba(91,91,247,.16),transparent 70%),
radial-gradient(35% 45% at 80% 20%,rgba(34,195,230,.16),transparent 70%),
radial-gradient(30% 40% at 60% 70%,rgba(176,91,247,.12),transparent 70%)}
header.hero:after{content:"";position:absolute;inset:0;z-index:-1;opacity:.5;
background-image:linear-gradient(var(--line) 1px,transparent 1px),linear-gradient(90deg,var(--line) 1px,transparent 1px);
background-size:44px 44px;mask-image:radial-gradient(ellipse 70% 60% at 50% 30%,#000 30%,transparent 75%)}
.hero-grid{display:grid;grid-template-columns:1.15fr .85fr;gap:56px;align-items:center}
.eyebrow{display:inline-flex;align-items:center;gap:8px;font-size:13px;font-weight:600;color:var(--ink2);
background:#fff;border:1px solid var(--line);border-radius:999px;padding:6px 14px 6px 8px;box-shadow:var(--shadow)}
.eyebrow i{width:8px;height:8px;border-radius:50%;background:var(--ok);box-shadow:0 0 0 4px rgba(15,157,107,.15)}
h1{font-size:clamp(38px,5.6vw,64px);line-height:1.04;letter-spacing:-.035em;margin:22px 0 18px;font-weight:800}
h1 .g{background:var(--grad);-webkit-background-clip:text;background-clip:text;color:transparent}
.lead{font-size:clamp(17px,1.6vw,20px);color:var(--ink2);max-width:560px;margin:0 0 32px}
.cta-row{display:flex;gap:12px;flex-wrap:wrap}
.quotes{position:relative;display:grid;gap:14px}
.qcard{background:#fff;border:1px solid var(--line);border-radius:var(--r);padding:20px 22px;box-shadow:var(--shadow);
position:relative}
.qcard:nth-child(2){margin-left:36px}.qcard:nth-child(3){margin-left:12px}
.qcard p{margin:0 0 12px;font-size:15.5px;color:var(--ink);line-height:1.55}
.qcard p:before{content:"“";font:800 40px/0 Georgia,serif;color:var(--a1);vertical-align:-14px;margin-right:4px}
.qmeta{display:flex;align-items:center;gap:8px;font-size:12.5px;color:var(--muted)}
.dot{width:6px;height:6px;border-radius:50%;background:var(--a2)}.qmeta a{margin-left:auto}
.qlabel{font-size:12px;font-weight:600;text-transform:uppercase;letter-spacing:.08em;color:var(--muted);margin:0 0 2px 4px}
.stats{border-block:1px solid var(--line);background:var(--soft)}
.stats .wrap{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:24px;padding-block:34px}
.stat b{display:block;font-size:40px;font-weight:800;letter-spacing:-.03em;line-height:1.1;
background:var(--grad);-webkit-background-clip:text;background-clip:text;color:transparent}
.stat span{color:var(--muted);font-size:14.5px}
section{padding:96px 0}
.kicker{font-size:13px;font-weight:700;text-transform:uppercase;letter-spacing:.12em;color:var(--a1);margin:0 0 12px}
h2{font-size:clamp(30px,3.6vw,44px);letter-spacing:-.03em;line-height:1.1;margin:0 0 16px;font-weight:800}
.sec-lead{color:var(--ink2);font-size:18px;max-width:640px;margin:0 0 44px}
.pgrid{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:18px}
.pgrid.two{grid-template-columns:repeat(auto-fit,minmax(380px,1fr))}
.pcard{background:#fff;border:1px solid var(--line);border-radius:var(--r);padding:26px;box-shadow:var(--shadow);
display:flex;flex-direction:column;gap:14px;transition:transform .2s,box-shadow .2s}
.pcard:hover{transform:translateY(-3px);box-shadow:0 1px 2px rgba(16,24,40,.04),0 20px 40px -16px rgba(16,24,40,.22)}
.pnum{font:800 14px/1 FONT;color:#fff;background:var(--ink);width:30px;height:30px;border-radius:9px;display:grid;place-items:center}
.pcard p{margin:0;font-size:16.5px;line-height:1.55}
.badge{align-self:flex-start;font-size:12px;font-weight:600;border-radius:999px;padding:4px 10px;
background:rgba(15,157,107,.1);color:var(--ok)}.badge.warn{background:var(--warnbg);color:var(--warn)}
details.src{font-size:13.5px;color:var(--muted);margin-top:auto}
details.src summary{cursor:pointer;list-style:none;font-weight:600;color:var(--ink2)}
details.src summary::-webkit-details-marker{display:none}
details.src summary:before{content:"+";display:inline-block;width:16px;color:var(--a1);font-weight:800}
details.src[open] summary:before{content:"–"}
details.src ul{list-style:none;padding:0;margin:10px 0 0;display:grid;gap:10px}
details.src li{background:var(--soft);border-radius:10px;padding:10px 12px;color:var(--ink2);line-height:1.5}
details.src q{font-style:italic}.src-meta{display:block;font-size:12px;color:var(--muted);margin-top:4px}
.dark{background:var(--ink);color:#e8eaf2;position:relative;overflow:hidden}
.dark:before{content:"";position:absolute;inset:auto -20% -60% -20%;height:110%;
background:radial-gradient(50% 50% at 50% 50%,rgba(91,91,247,.35),transparent 70%)}
.dark .wrap{position:relative}.dark h2{color:#fff}.dark .sec-lead{color:#aab0c4}.dark .kicker{color:#8f9bff}
.fgrid{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:18px}
.fcard{border:1px solid rgba(255,255,255,.1);background:rgba(255,255,255,.04);border-radius:var(--r);padding:28px}
.ficon{width:44px;height:44px;border-radius:12px;background:var(--grad);display:grid;place-items:center;
font:800 18px/1 FONT;color:#fff;margin-bottom:18px;box-shadow:0 10px 24px -10px var(--a1)}
.fcard h3{margin:0 0 8px;font-size:19px;color:#fff;letter-spacing:-.01em}.fcard p{margin:0;color:#aab0c4}
.price-wrap{display:grid;place-items:center}
.price{position:relative;max-width:560px;width:100%;text-align:center;border-radius:24px;padding:44px 36px;background:#fff;
box-shadow:0 30px 60px -30px rgba(91,91,247,.45)}
.price:before{content:"";position:absolute;inset:0;border-radius:24px;padding:1.5px;background:var(--grad);
-webkit-mask:linear-gradient(#000 0 0) content-box,linear-gradient(#000 0 0);-webkit-mask-composite:xor;mask-composite:exclude}
.price .amount{font-size:clamp(24px,3vw,32px);font-weight:800;letter-spacing:-.02em;line-height:1.25;margin:8px 0 18px}
.assume{display:inline-block;font-size:12.5px;font-weight:600;color:var(--warn);background:var(--warnbg);
border:1px dashed #f0c36d;border-radius:999px;padding:5px 12px}
.signup{background:var(--grad);border-radius:28px;padding:56px;color:#fff;display:grid;grid-template-columns:1fr 1fr;
gap:48px;align-items:center;box-shadow:0 40px 80px -40px rgba(91,91,247,.8)}
.signup h2{color:#fff}.signup p{color:rgba(255,255,255,.85);margin:0}
form{display:grid;gap:12px;background:rgba(255,255,255,.12);border:1px solid rgba(255,255,255,.25);border-radius:20px;
padding:22px;backdrop-filter:blur(6px)}
form label{font-size:14px;font-weight:500;display:grid;gap:6px}
input[type=email],textarea{font:15px/1.4 FONT;padding:13px 14px;border-radius:12px;border:1px solid rgba(255,255,255,.4);
background:rgba(255,255,255,.95);color:var(--ink);outline:none}
input[type=email]:focus,textarea:focus{box-shadow:0 0 0 4px rgba(255,255,255,.35)}
label.check{display:flex;align-items:center;gap:8px}
form button{font:700 15px/1 FONT;padding:15px;border-radius:12px;border:0;background:var(--ink);color:#fff;cursor:pointer}
form button:hover{background:#000}#msg{min-height:1.4em;font-size:14px;font-weight:600}
footer{padding:40px 0 56px;color:var(--muted);font-size:14px}
footer .wrap{display:flex;justify-content:space-between;gap:16px;flex-wrap:wrap;border-top:1px solid var(--line);padding-top:28px}
.reveal{opacity:0;transform:translateY(18px);transition:opacity .7s ease,transform .7s ease}
.reveal.in{opacity:1;transform:none}
@media (prefers-reduced-motion:reduce){.reveal{opacity:1;transform:none;transition:none}html{scroll-behavior:auto}}
@media (max-width:860px){.hero-grid,.signup{grid-template-columns:1fr}.signup{padding:32px}
nav.top .links{display:none}nav.top .btn{margin-left:auto}header.hero{padding:64px 0 48px}
.qcard:nth-child(n){margin-left:0}section{padding:72px 0}}
""".replace("FONT", SANS)


def _split_headline(text: str) -> str:
    """Accent the last few words of the headline with the brand gradient."""
    words = str(text).split()
    if len(words) < 4:
        return esc_text(text)
    k = max(2, len(words) // 3)
    return f'{esc_text(" ".join(words[:-k]))} <span class="g">{esc_text(" ".join(words[-k:]))}</span>'


def render_landing(content: dict, report: dict, gen_id: str, api_base: str = "") -> str:
    idx = evidence_index(report)
    name = content["product_name"]
    quotes, seen = [], set()
    for p in content["problem_points"]:
        for q in quotes_for(p["evidence_ids"], idx):
            if q["source_url"] not in seen and len(quotes) < 3:
                seen.add(q["source_url"])
                quotes.append(q)
    qhtml = "".join(
        f'<div class="qcard"><p>{esc_text(clip(q["quote"], 170))}</p><div class="qmeta">'
        f'<span class="dot"></span>{E(platform_name(q["platform"]))}'
        f'<a href="{E(q["source_url"])}" target="_blank" rel="noopener">source ↗</a></div></div>' for q in quotes)
    hero_right = (f'<div class="quotes reveal"><p class="qlabel">What people are saying today</p>{qhtml}</div>'
                  if quotes else "")
    stats = "".join(f'<div class="stat reveal"><b>{E(v)}</b><span>{E(k)}</span></div>' for v, k in report_stats(report))
    stats_html = f'<div class="stats"><div class="wrap">{stats}</div></div>' if stats else ""
    pts = "".join(
        f'<div class="pcard reveal"><span class="pnum">{k:02d}</span><p>{esc_text(p["text"])}</p>'
        + ('<span class="badge warn">to be verified</span>' if p.get("unverified") else
           '<span class="badge">✓ backed by public evidence</span>')
        + f'{sources_html(p["evidence_ids"], idx)}</div>' for k, p in enumerate(content["problem_points"], 1))
    feats = "".join(f'<div class="fcard reveal"><div class="ficon">{k}</div><h3>{esc_text(f["title"])}</h3>'
                    f'<p>{esc_text(f["description"])}</p></div>' for k, f in enumerate(content["features"], 1))
    cta = esc_text(content["cta_text"])
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{E(name)} · {E(content['headline'])}</title>
<meta name="description" content="{E(content['subheadline'])}">{FONT_LINKS}<style>{_LANDING_CSS}</style></head><body>
<nav class="top"><div class="wrap"><a class="brand" href="#"><span class="logo">{E(name[:1].upper())}</span>{esc_text(name)}</a>
<div class="links"><a href="#problem">Problem</a><a href="#approach">How it works</a><a href="#pricing">Pricing</a></div>
<a class="btn primary sm" href="#signup">{cta}</a></div></nav>
<header class="hero"><div class="wrap hero-grid"><div class="reveal">
<span class="eyebrow"><i></i>Early access · built from real user feedback</span>
<h1>{_split_headline(content['headline'])}</h1><p class="lead">{esc_text(content['subheadline'])}</p>
<div class="cta-row"><a class="btn primary" href="#signup">{cta} →</a><a class="btn ghost" href="#problem">See the evidence</a></div>
</div>{hero_right}</div></header>
{stats_html}
<section id="problem"><div class="wrap"><p class="kicker">The problem</p><h2 class="reveal">Sound familiar?</h2>
<p class="sec-lead reveal">These are not guesses. Each point below links to what real people wrote in public.</p>
<div class="pgrid{" two" if len(content["problem_points"]) in (2, 4) else ""}">{pts}</div></div></section>
<section id="approach" class="dark"><div class="wrap"><p class="kicker">Our approach</p>
<h2 class="reveal">A better way with {esc_text(name)}</h2><p class="sec-lead reveal">{esc_text(content['solution'])}</p>
<div class="fgrid">{feats}</div></div></section>
<section id="pricing"><div class="wrap price-wrap"><p class="kicker">Pricing</p>
<div class="price reveal"><p class="amount">{esc_text(content['pricing']['text'])}</p>
<span class="assume">proposed price - assumption, not yet validated</span></div></div></section>
<section id="signup" style="padding-top:0"><div class="wrap"><div class="signup reveal"><div>
<h2>Be the first to try {esc_text(name)}</h2><p>{esc_text(content['subheadline'])}</p></div>
<form id="f"><label>Email<input name="email" type="email" required placeholder="you@example.com" autocomplete="email"></label>
<label>{esc_text(content['signup_question'])}<textarea name="reason" rows="3" placeholder="Optional - it helps us build the right thing"></textarea></label>
<label class="check"><input type="checkbox" name="would_use" checked> I would use this</label>
<button>{cta}</button><p id="msg"></p></form></div></div></section>
<footer><div class="wrap"><span>© {esc_text(name)}</span><span>Problem statements link to public sources · pricing is a proposal, not a promise.</span></div></footer>
<script>
const io=new IntersectionObserver(es=>es.forEach(e=>{{if(e.isIntersecting){{e.target.classList.add('in');io.unobserve(e.target)}}}}),{{threshold:.12}});
document.querySelectorAll('.reveal').forEach((el,i)=>{{el.style.transitionDelay=(i%3)*80+'ms';io.observe(el)}});
document.getElementById('f').addEventListener('submit',async e=>{{e.preventDefault();const fd=new FormData(e.target),m=document.getElementById('msg');
try{{const r=await fetch('{api_base}/api/generations/{E(gen_id)}/signups',{{method:'POST',headers:{{'Content-Type':'application/json'}},
body:JSON.stringify({{email:fd.get('email'),reason:fd.get('reason')||'',would_use:!!fd.get('would_use')}})}});
m.textContent=r.ok?'Thanks - you are on the list.':'Could not save, please try again.';if(r.ok)e.target.reset();}}
catch(_){{m.textContent='Could not save, please try again.';}}}});
</script>{FRESHNESS_JS}</body></html>"""
