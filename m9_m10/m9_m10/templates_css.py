"""Presentation styles embedded in the standalone M9 and M10 HTML outputs."""

LANDING_CSS = """
body{overflow-wrap:anywhere;font-family:var(--body-type)}
.wrap{width:min(1240px,100% - 48px);margin:auto}
.masthead{display:flex;align-items:center;justify-content:space-between;gap:16px;padding:20px 0;border-bottom:1px solid var(--line)}
.brand{display:inline-flex;align-items:center;gap:10px;font-size:17px;font-weight:800;min-width:0}
.mark{display:grid;place-items:center;flex:none;width:32px;height:32px;background:var(--accent);color:var(--button-ink);border-radius:9px}
.masthead>a{font-size:14px;font-weight:700;text-underline-offset:4px;text-align:right}
.hero{display:grid;grid-template-columns:minmax(0,1.12fr) minmax(0,.88fr);align-items:center;gap:clamp(24px,6vw,86px);padding:clamp(42px,7vw,104px) 0}
h1,h2,h3,p{margin:0}h1,h2{font-family:var(--display);letter-spacing:-.043em}h1{text-wrap:balance}
h1{font-size:clamp(2.35rem,5.4vw,5.5rem);line-height:1.01;margin:0 0 20px}
h2{font-size:clamp(1.9rem,3.2vw,3.25rem);line-height:1.07}
.sub{color:var(--muted);font-size:clamp(1rem,1.8vw,1.25rem);max-width:44ch;margin:0 0 24px}
.primary,button{display:inline-block;background:var(--accent);color:var(--button-ink);text-decoration:none;padding:12px 18px;border-radius:8px;font:700 1rem/1.4 system-ui;border:0;cursor:pointer}
.primary:hover,button:hover{filter:brightness(.9)}:focus-visible{outline:3px solid var(--accent);outline-offset:4px}

.capabilities{display:grid;gap:0;list-style:none;padding:0;margin:0}
.capabilities li{display:grid;grid-template-columns:auto minmax(0,1fr);gap:10px;align-items:start;padding:12px 0;border-top:1px solid var(--line)}
.capabilities .symbol{display:grid;place-items:center;width:29px;height:29px;flex:none;border-radius:6px;background:var(--tint);color:var(--accent);font:700 .74rem/1 ui-monospace,monospace}
.capabilities strong,.capabilities small{display:block}.capabilities small{color:var(--muted);line-height:1.4;margin-top:4px}

/* Workflow: a wide process board follows the lead statement. */
.workflow-hero{display:block;padding:clamp(30px,5vw,72px) 0 42px}
.workflow-hero .intro{max-width:1000px}
.workflow-hero h1{text-wrap:pretty}
.workflow{margin-top:clamp(22px,4vw,46px);border:1px solid var(--line);border-radius:14px;background:var(--card);overflow:hidden}
.workflow-title{background:var(--tint);padding:clamp(14px,2.5vw,28px)}
.workflow-title h2{font-size:clamp(1.35rem,2.6vw,2.25rem)}
.workflow .capabilities{grid-template-columns:repeat(auto-fit,minmax(min(100%,200px),1fr))}
.workflow .capabilities li{padding:clamp(14px,2.5vw,28px);border-inline-end:1px solid var(--line)}

/* Service: a centered introduction with a warm service panel. */
.service-hero{display:block;text-align:center;padding:clamp(32px,6vw,82px) 0 42px}
.service-hero .intro{max-width:880px;margin:auto}
.service-hero .sub{margin-inline:auto}
.service-panel{margin:clamp(24px,4vw,44px) auto 0;max-width:1040px;padding:clamp(18px,4vw,40px);text-align:left;
border-radius:var(--surface-radius);background:var(--tint)}
.service-lead{max-width:65ch}
.service-panel h2{font-size:clamp(1.5rem,3vw,2.5rem);margin-bottom:6px}
.service-panel .capabilities{grid-template-columns:repeat(auto-fit,minmax(min(100%,190px),1fr));gap:10px;margin-top:18px}
.service-panel .capabilities li{display:block;background:var(--card);border:0;border-radius:16px;padding:14px}
.service-panel .symbol,.editorial-method .symbol{display:none}
.editorial-method .capabilities li{display:block}

/* Editorial layout for the approach section. */
.editorial-method{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.2fr);gap:clamp(16px,5vw,64px);
border-block:1px solid var(--line);padding:clamp(22px,5vw,54px) 0}
.editorial-method h2,.field-spec h2{margin-bottom:10px}

/* Field: a high-contrast lead and a compact operating checklist. */
.field-hero{background:var(--card);color:var(--fg);margin:20px 0;padding:clamp(20px,5vw,64px);border-radius:4px}
.field-hero .sub{color:var(--muted)}
.field-hero .primary{background:var(--accent);color:var(--button-ink)}
.field-spec{border-left:1px solid var(--line);padding-left:clamp(14px,3vw,32px)}
.field-spec h2{font-size:clamp(1.4rem,2.6vw,2.35rem)}
.field-spec .capabilities{margin-top:14px}
.field-spec .capabilities li{border-color:var(--line)}
.field-spec .capabilities small{color:var(--accent)}
.problem{display:grid;grid-template-columns:minmax(0,.72fr) minmax(0,1.28fr);gap:24px;padding:clamp(28px,5vw,64px) 0;border-block:1px solid var(--line)}
.pts{list-style:none;padding:0;margin:0;font-size:1.08rem}.pts>li{padding:10px 0}.pts>li+li{border-top:1px solid var(--line)}
.tag{white-space:normal}.src{font-size:.8rem;color:var(--muted);margin-top:5px}.src summary{cursor:pointer}
.layout{display:grid;grid-template-columns:minmax(0,.7fr) minmax(0,1.3fr);gap:clamp(24px,6vw,88px);padding:clamp(36px,6vw,78px) 0;align-items:start}
.price{font-size:clamp(1.4rem,2vw,2rem);font-weight:700;margin:12px 0 4px}
#signup{padding:clamp(20px,4vw,36px);border-radius:var(--surface-radius);background:var(--card);border:1px solid var(--line)}
#signup h2{font-size:clamp(1.65rem,2.7vw,2.5rem);margin-bottom:18px}
form{display:grid;gap:12px}form label{font-weight:600;font-size:.92rem}
input,textarea{font:inherit;padding:10px;border-radius:8px;border:1px solid var(--line);background:var(--bg);color:var(--fg)}
textarea,input[type=email]{display:block;width:100%;margin-top:4px}textarea{resize:vertical}
#msg{margin:0;font-size:.9rem}#msg:empty{display:none}

/* Evidence-led landing page shell. */
.landing-nav{position:sticky;top:0;z-index:2;background:var(--bg);border-bottom:1px solid var(--line)}
.landing-nav .masthead{border:0;padding-block:10px}
.landing-nav nav{display:flex;gap:clamp(8px,2vw,22px);font-size:.9rem}
.landing-nav nav a,.evidence-cta{text-decoration:none;color:var(--fg)}
.landing-nav nav a:hover,.evidence-cta:hover{text-decoration:underline}
.landing-nav .primary{color:var(--button-ink);padding:8px 14px;border-radius:999px}
.hero-actions{display:flex;gap:10px;flex-wrap:wrap;align-items:center}
.evidence-cta{display:inline-block;border:1px solid var(--line);border-radius:8px;padding:10px 15px;font-weight:650}
.evidence-hero{padding:clamp(18px,3.5vw,50px);margin-block:clamp(14px,3vw,34px);
background:
radial-gradient(ellipse at top right,var(--tint),transparent 75%),
repeating-linear-gradient(90deg,transparent 0 47px,color-mix(in srgb,var(--line) 22%,transparent) 48px),
var(--card);border:1px solid var(--line);border-radius:var(--surface-radius)}
.evidence-hero :is(.intro,.hero-proof){min-width:0}
.visitor-summary{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,235px),1fr));
gap:clamp(14px,3vw,28px);margin:18px 0;padding:clamp(16px,3vw,28px);
background:color-mix(in srgb,var(--tint) 48%,var(--bg));border-radius:12px}
.visitor-summary>div{min-width:0}
.visitor-summary dt{font-weight:750;color:var(--accent);margin-bottom:5px}
.visitor-summary dd{margin:0;font-size:.94rem}
.problem-response{display:grid;grid-template-columns:minmax(0,1fr);align-items:start;
gap:clamp(18px,4vw,54px);padding:clamp(22px,5vw,56px) 0;border-block:1px solid var(--line)}
.problem-response .pts{display:grid;gap:10px;margin-top:16px;min-width:0}
.problem-response .hero,.problem-response .editorial-method{display:block;margin:0;padding:0;border:0}
.problem-response :is(.workflow,.service-panel){margin:0}
.problem-response .field-spec,.problem-response .editorial-method{padding:clamp(14px,2.5vw,28px);border:1px solid var(--line);border-radius:var(--surface-radius)}
.problem-response .field-hero{background:var(--card)}
.problem-response .editorial-method .capabilities{margin-top:12px}
.problem-response .capabilities{grid-template-columns:minmax(0,1fr)}
.problem-response .workflow .capabilities li{border-inline-end:0}
.pain-card{display:grid;grid-template-columns:minmax(0,1fr);gap:14px}
.pain-card:has(.pain-answer){grid-template-columns:minmax(0,1fr) minmax(0,1fr)}
.pain-card blockquote{margin:8px 0;padding:4px 10px;border-inline-start:2px solid var(--accent);color:var(--muted);font-size:.92rem;white-space:pre-wrap}
.pain-card blockquote:first-child{margin-top:0}
.pain-answer{padding:12px 14px;background:color-mix(in srgb,var(--tint) 55%,var(--card));border-radius:8px}
.pain-answer h3{color:var(--accent);font-size:.9rem;margin-bottom:6px}
.pain-answer p:last-child{margin-bottom:0}
@media(max-width:740px){.pain-card:has(.pain-answer){grid-template-columns:minmax(0,1fr)}}
.pts .pain-card{min-width:0;padding:13px;background:var(--card);border:1px solid var(--line);border-radius:10px}
.pain-card p{margin:0 0 8px}.pain-card .tag{display:inline-block}.pain-card ul{padding-inline-start:1.25em}
.editorial-method,.workflow,.service-panel{border-radius:var(--surface-radius)}
.field-hero .evidence-cta{color:var(--fg)}
.landing-eyebrow{color:var(--accent);font-weight:700;font-size:.8rem;letter-spacing:.06em;margin:0 0 10px}
.field-hero .landing-eyebrow{color:var(--accent)}
.landing-footer{padding:20px 0;color:var(--muted);font-size:.85rem}
[id]{scroll-margin-top:75px}
@media(prefers-reduced-motion:no-preference){html{scroll-behavior:smooth}}
@media(max-width:740px){
.wrap{width:calc(100% - 32px)}
.masthead{gap:10px}.masthead .brand{font-size:.92rem;gap:8px}
.masthead .mark{width:28px;height:28px}
.masthead>a{font-size:.78rem;max-width:36%}
.landing-nav nav{display:none}.visitor-summary,.problem-response{grid-template-columns:minmax(0,1fr)}
.hero,.editorial-method,.problem,.layout,.workflow-title{grid-template-columns:minmax(0,1fr);gap:16px}
.hero{padding-block:30px}
.field-spec{border-inline-start:0;border-top:1px solid var(--line);padding:16px 0 0}
.workflow .capabilities,.service-panel .capabilities{grid-template-columns:minmax(0,1fr)}
.workflow .capabilities li{border-inline-end:0}
}
"""

PITCH_CSS = """
body{background:var(--bg);height:100dvh;overflow:hidden;display:grid;grid-template-rows:minmax(0,1fr) auto}
.slide{display:none;min-height:0;overflow:auto;padding:clamp(15px,3.2vw,44px)}
.slide.on{display:block}
.stage{width:min(100%,1180px);min-height:100%;margin:auto;border:1px solid var(--line);border-radius:clamp(14px,3vw,32px);display:flex;flex-direction:column;overflow:hidden;background:var(--card)}
.stage-head{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;padding:14px clamp(14px,4vw,48px);border-bottom:1px solid var(--line);font-size:.85rem;font-weight:700}
.chapter{color:var(--accent);text-transform:uppercase;letter-spacing:.09em;font-size:.74rem}
.stage-content{flex:1;display:grid;align-content:center;padding:clamp(18px,5.4vw,78px);gap:clamp(12px,2vw,26px);overflow-wrap:anywhere}
h2{max-width:23ch;font:700 clamp(2rem,5.8vw,5rem)/1.04 var(--display);letter-spacing:-.043em;margin:0}
.stage-content.has-support{grid-template-columns:minmax(0,1.05fr) minmax(0,.95fr);align-items:center}
.stage-content.comparison .claims{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,215px),1fr));gap:10px;border:0}
.stage-content.comparison .claims>li{border:1px solid var(--line);border-radius:12px;padding:14px;background:var(--bg)}
.has-support h2{font-size:clamp(1.9rem,4.4vw,4.3rem)}
.takeaway>.src,.takeaway>.tag{display:inline-block;margin-top:10px}
.claims{list-style:none;padding:0;margin:0;border-block:1px solid var(--line)}
.claims>li{padding:13px 0;font-size:clamp(1rem,1.7vw,1.25rem)}.claims>li+li{border-top:1px solid var(--line)}
.slide[data-key=problem] .stage-content,.slide[data-key=customer] .stage-content{background:var(--tint)}
.slide[data-key=solution] .stage-content,.slide[data-key=next_steps] .stage-content{background:var(--accent);color:var(--button-ink)}
.slide[data-key=solution] .stage-content :is(a,.src,.tag),.slide[data-key=next_steps] .stage-content :is(a,.src,.tag){color:inherit;border-color:currentColor}
.slide[data-key=next_steps] .claims{list-style:decimal;padding-left:1.5em}
.src{font-size:.85rem;color:var(--muted)}.src summary{cursor:pointer}.src li{margin-top:5px}
.note{display:none;color:var(--muted);padding:10px clamp(14px,4vw,48px);margin:0;border-top:1px solid var(--line)}
body.notes .note{display:block}.tag{white-space:normal}
nav{grid-row:2;display:flex;justify-content:center;align-items:center;flex-wrap:wrap;gap:6px;padding:9px;border-top:1px solid var(--line);background:var(--card)}
nav button{font:inherit;padding:5px clamp(6px,1.3vw,14px);border-radius:7px;border:1px solid var(--line);background:var(--bg);color:var(--fg);cursor:pointer}
nav button:disabled{opacity:.5;cursor:default}#status{min-width:3em;text-align:center}
:focus-visible{outline:3px solid currentColor;outline-offset:3px}
@media(max-width:680px){.stage-content.has-support{grid-template-columns:minmax(0,1fr)}.stage-head{overflow-wrap:anywhere}.stage-content{align-content:start;padding-block:28px}}
"""
