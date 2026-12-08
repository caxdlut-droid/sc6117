"""Presentation styles embedded in the standalone M9 and M10 HTML outputs."""

LANDING_CSS = """
body{overflow-wrap:anywhere}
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
.concept{position:relative;isolation:isolate;min-width:0;padding:clamp(18px,4vw,54px);background:var(--tint);border-radius:var(--surface-radius);overflow:hidden}
.concept::before,.concept::after{content:"";position:absolute;z-index:-1;width:320px;aspect-ratio:1;border:1px solid var(--accent);opacity:.26;border-radius:50%;right:-128px;top:-165px}
.concept::after{width:410px;right:-163px;top:-204px}
.concept-window{background:var(--card);min-width:0;border:1px solid var(--line);border-radius:14px;box-shadow:0 18px 42px #15151725}
.concept-header{display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:8px;padding:12px 16px;border-bottom:1px solid var(--line)}
.concept-label{color:var(--muted);font-size:.75rem;font-weight:700}
.concept-body{padding:clamp(14px,2.5vw,24px)}
.concept-body>p{font-weight:650;line-height:1.35;margin-bottom:14px}
.capabilities{display:grid;gap:0;list-style:none;padding:0;margin:0}
.capabilities li{display:grid;grid-template-columns:auto minmax(0,1fr);gap:10px;align-items:start;padding:9px 0;border-top:1px solid var(--line)}
.capabilities .symbol{display:grid;place-items:center;width:24px;height:24px;border-radius:6px;background:var(--tint);color:var(--accent);font-size:.8rem}
.capabilities strong,.capabilities small{display:block}.capabilities small{color:var(--muted)}
body[data-style=operations] .concept::before,body[data-style=operations] .concept::after{border-radius:8%}
body[data-style=field] .concept::before,body[data-style=field] .concept::after{border-radius:0;rotate:27deg}
body[data-style=studio] .hero{grid-template-columns:minmax(0,1fr) minmax(0,.68fr)}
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
@media(max-width:740px){.wrap{width:calc(100% - 32px)}.hero,body[data-style=studio] .hero,.problem,.layout{grid-template-columns:minmax(0,1fr)}.hero{padding:36px 0}.problem,.layout{gap:16px}}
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
