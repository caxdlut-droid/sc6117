"""M10 browser pitch deck: confirmed idea + validation report -> 6 structured sections ->
a 3-slide investor deck with charts (prev / next, full screen, speaker notes, sources per bullet).

The model writes the six sections (headlines, bullets, notes). The renderer lays them out on three
slides and draws every chart from the report's own numbers, never from model text:
  1 problem & demand  - authors per pain, evidence funnel, two user quotes
  2 competition       - M5 feature x price matrix, our edge, gaps from 1-2 star reviews
  3 why us & the ask  - M4 fit scores, build vs available hours, payment signals, next steps

Checks in code: slides in a fixed order; cited ids must exist in the report (others are
removed); a number without a citation is marked as an assumption."""
from __future__ import annotations

import re

import html

from .common import E, clean_points, confirmed_brief, evidence_index, safe_source_url, sources_html
from .drafts import SLIDE_ORDER, pitch_draft
from .pitch_support import pitch_support
from .prompts import M10_SYSTEM
from .schemas import PitchContent

PLATFORMS = {"googleplay": "Google Play", "appstore": "App Store", "apple": "App Store", "hn": "Hacker News",
              "reddit": "Reddit", "producthunt": "Product Hunt", "g2": "G2", "trustpilot": "Trustpilot",
              "amazon": "Amazon", "yelp": "Yelp", "cluster": "Pain cluster"}
FONT_LINKS = ('<link rel="preconnect" href="https://fonts.googleapis.com">'
         '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
         '<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap" '
         'rel="stylesheet">')
SANS = "Inter,ui-sans-serif,system-ui,-apple-system,'Segoe UI',Roboto,'PingFang SC','Microsoft YaHei',sans-serif"
NUMBER = re.compile(r"(?<![\w#])(\d+(?:[.,]\d+)*%?)")
QUOTES = "\"“”'‘’"


def esc_text(text: str) -> str:
    """Escape body text (no attribute context, so quotes stay readable)."""
    return html.escape(str(text), quote=False)


def highlight_numbers(text: str) -> str:
    return NUMBER.sub(r'<b class="n">\1</b>', esc_text(text))


def platform_name(p: str) -> str:
    return PLATFORMS.get(p, p.replace("_", " ").title() if p else "Source")


def clip(text: str, n: int) -> str:
    text = str(text).strip(QUOTES + " ")
    return text if len(text) <= n else text[:n].rsplit(" ", 1)[0].rstrip(",;:") + "…"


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


# ------------------------------------------------------------------ data the charts read (report facts only)
PAY_KEYS = (("already_paying", "Already pay"), ("stated_wtp", "Say they would pay"),
            ("indirect", "Work around / switch apps"), ("none", "No payment signal"))
PAY_COLORS = ("#0e3d7e", "#2370cd", "#6aabf1", "#d5dae3")      # ordinal blue, strong -> weak; none = neutral
_CUT = re.compile(r",|;|\s(?:so|because|making|which|while|forcing)\s")


def short_pain(text: str, n: int = 54) -> str:
    """A bar label: the first clause of a pain sentence, clipped."""
    return clip(_CUT.split(str(text), maxsplit=1)[0], n)


def main_pain(report: dict) -> dict:
    pains = report.get("pains") or []
    return next((p for p in pains if (p.get("fit") or {}).get("matches_idea")), pains[0] if pains else {})


def pain_bars(report: dict, k: int = 6) -> list[tuple[str, int, bool, str]]:
    """(label, authors, states the idea's problem, full text) for the largest pains."""
    rows = {r["cluster_id"]: (r.get("canonical_pain", ""), int(r.get("n_authors") or 0), r.get("relation") == "same_problem")
            for r in ((report.get("idea_check") or {}).get("nearest") or []) if r.get("cluster_id")}
    for p in report.get("pains") or []:
        f, sc = p.get("fit") or {}, p.get("score") or {}
        if f.get("cluster_id") and f["cluster_id"] not in rows and sc.get("n_authors"):
            rows[f["cluster_id"]] = (f.get("canonical_pain", ""), int(sc["n_authors"]), bool(f.get("matches_idea")))
    seen, top = set(), []
    for r in sorted(rows.values(), key=lambda r: -r[1]):
        if r[0].strip().lower() not in seen:
            seen.add(r[0].strip().lower())
            top.append(r)
    top = top[:k]
    return [(short_pain(t), n, same, t) for t, n, same in top if n > 0]


def funnel(report: dict, pain: dict) -> list[tuple[int, str]]:
    tr, sc = report.get("traceability") or {}, pain.get("score") or {}
    steps = [(tr.get("raw_posts"), "public posts & reviews collected"),
             ((tr.get("status") or {}).get("accepted"), "passed the relevance check"),
             (sc.get("total_authors"), "independent authors"),
             (sc.get("n_authors"), "describe this pain")]
    return [(int(v), t) for v, t in steps if v]


def short_quotes(pain: dict, k: int = 2) -> list[dict]:
    ev = [e for e in ((pain.get("score") or {}).get("evidence") or []) if safe_source_url(e.get("source_url") or "") and len(e.get("quote") or "") >= 20]
    return sorted(ev, key=lambda e: (len(e["quote"]) > 110, -int(e.get("emotion_intensity") or 0), len(e["quote"])))[:k]


# ------------------------------------------------------------------ HTML pieces
def _slide(content: dict, key: str) -> dict:
    return next((s for s in content.get("slides", []) if s["key"] == key), {"title": "", "bullets": [], "speaker_note": ""})


def _points(bullets: list[dict], idx: dict, k: int, n: int = 150) -> str:
    out = []
    for j, b in enumerate(bullets[:k], 1):
        tag = ' <span class="tag">assumption</span>' if b.get("is_assumption") else ""
        out.append(f'<li><b class="i">{j}</b><div><span title="{E(b["text"])}">{highlight_numbers(clip(b["text"], n))}</span>'
                   f'{tag}{sources_html(b.get("evidence_ids", []), idx)}</div></li>')
    return f'<ol class="pts">{"".join(out)}</ol>' if out else ""


def _bars(rows) -> str:
    if not rows:
        return '<p class="empty">No pain clusters in this report.</p>'
    mx = max(n for _, n, _, _ in rows)
    return '<div class="bars">' + "".join(
        f'<div class="br{" hi" if hit else ""}" title="{E(full)}: {n} independent authors"><span class="bl">{esc_text(label)}</span>'
        f'<span class="bt"><i style="width:{max(n / mx * 100, 1.2):.1f}%"></i><b>{n:,}</b></span></div>'
        for label, n, hit, full in rows) + "</div>"


def _funnel(steps) -> str:
    if not steps:
        return ""
    cells = '<i class="ar">→</i>'.join(f'<div class="{"hi" if j == len(steps) - 1 else ""}"><b>{v:,}</b><span>{E(t)}</span></div>'
                                      for j, (v, t) in enumerate(steps))
    return f'<h3 class="mt">How strong is the evidence</h3><div class="fun">{cells}</div>'


def _quote(e: dict) -> str:
    return (f'<blockquote>“{esc_text(clip(e["quote"], 110))}”<cite>{E(platform_name(e.get("platform", "")))} · '
            f'<a href="{E(e["source_url"])}" target="_blank" rel="noopener">source ↗</a></cite></blockquote>')


def _matrix(scan: dict) -> str:
    m = (scan or {}).get("matrix") or {}
    rows, cols = m.get("rows") or [], (m.get("feature_columns") or [])[:6]
    if not rows:
        return '<p class="empty">No competitor scan in this report yet.</p>'
    rows = rows[:4]
    head = "".join(f'<th title="{E(r.get("category", ""))}">{esc_text(clip(r["name"], 16))}</th>' for r in rows)
    price = "".join(f'<td class="pr" title="{E(r.get("price", ""))}">{esc_text(clip(r.get("price", "?"), 30))}</td>' for r in rows)
    body = "".join(f'<tr><th>{esc_text(clip(c, 34))}</th>' + "".join(
        '<td><span class="ck">✓</span></td>' if (r.get("features") or {}).get(c) else '<td><span class="no">✕</span></td>'
        for r in rows) + "</tr>" for c in cols)
    return (f'<table class="mx"><thead><tr><th></th>{head}</tr></thead><tbody><tr><th>Price</th>{price}</tr>{body}</tbody></table>'
            f'<p class="note">✓ listed on the store or pricing page · ✕ not listed · source: M5 competitor scan.</p>')


def _gaps(scan: dict, k: int = 3) -> str:
    gaps = (scan or {}).get("gaps") or []
    if not gaps:
        return '<p class="empty">No 1-2 star review gaps found.</p>'
    return '<ul class="gaps">' + "".join(
        f'<li><b>{esc_text(clip(g.get("gap", ""), 90))}</b>'
        f'<span>“{esc_text(clip(g.get("quote", ""), 80))}”{" · " + esc_text(g["competitor"]) if g.get("competitor") else ""}'
        + (f' · <a href="{E(g["source_url"])}" target="_blank" rel="noopener">source ↗</a>' if safe_source_url(g.get("source_url") or "") else "")
        + "</span></li>" for g in gaps[:k]) + "</ul>"


def _fit(fit: dict) -> str:
    dims = fit.get("dimensions") or {}
    if not dims:
        return '<p class="empty">No founder-fit scores in this report.</p>'
    return "".join(f'<div class="fit" title="{E(d)}: {v.get("score")}/4 - {E(v.get("reasoning", ""))}"><span>{E(d.title())}</span>'
                   f'<div class="pips">{"".join(f"<i class={chr(34)}on{chr(34)}></i>" if j < int(v.get("score") or 0) else "<i></i>" for j in range(4))}</div>'
                   f'<b>{v.get("score")}/4</b></div>' for d, v in dims.items())


def _hours(fit: dict) -> str:
    est, avail = fit.get("estimated_build_hours"), fit.get("available_hours")
    if est is None:
        return ""
    if avail is None:
        return f'<h3 class="mt">Build time</h3><p class="lead">MVP estimate: <b>{est:g} h</b> (available time unknown)</p>'
    mx = max(est, avail, 1) * 1.3
    over = est > avail
    return (f'<h3 class="mt">Build hours vs hours available</h3><div class="hrs" title="Estimated {est:g} h vs available {avail:g} h">'
            f'<div class="track" style="width:{avail / mx * 100:.1f}%"></div>'
            f'<div class="est{" over" if over else ""}" style="width:{est / mx * 100:.1f}%"></div>'
            f'<div class="cap" style="left:{avail / mx * 100:.1f}%"></div></div>'
            f'<div class="hl"><span>0 h</span><span style="left:{est / mx * 100:.1f}%">MVP {est:g} h</span>'
            f'<span style="left:{avail / mx * 100:.1f}%">{avail:g} h available</span></div>')


def _payment(pain: dict) -> str:
    pb = (pain.get("score") or {}).get("payment_breakdown") or {}
    tot = sum(int(pb.get(k) or 0) for k, _ in PAY_KEYS)
    if not tot:
        return '<p class="empty">No payment signals in this report.</p>'
    segs = "".join(f'<i style="flex:{int(pb.get(k) or 0)};background:{c}" title="{t}: {int(pb.get(k) or 0)} of {tot} authors"></i>'
                   for (k, t), c in zip(PAY_KEYS, PAY_COLORS) if pb.get(k))
    legend = "".join(f'<li><i style="background:{c}"></i>{t} <b>{int(pb.get(k) or 0):,}</b></li>'
                     for (k, t), c in zip(PAY_KEYS, PAY_COLORS))
    intent = sum(int(pb.get(k) or 0) for k in ("already_paying", "stated_wtp", "indirect"))
    return (f'<div class="stack">{segs}</div><ul class="legend">{legend}</ul>'
            f'<p class="call">{intent:,} of {tot:,} show paying or switching intent; {int(pb.get("none") or 0):,} show none.</p>')


def _top(n: int, label: str, brand: str) -> str:
    return (f'<div class="top"><span class="k">{n:02d} · {E(label)}</span><span class="b">{esc_text(brand)}</span></div>')


_PITCH_CSS = """
*{box-sizing:border-box}html,body{height:100%;margin:0}
body{background:#e9ecf2;color:#0f1424;font:16px/1.45 FONT;overflow:hidden;-webkit-font-smoothing:antialiased}
#viewport{position:fixed;inset:0 0 56px 0}
#stage{width:1280px;height:720px;position:absolute;top:50%;left:50%;background:#fff;border-radius:16px;overflow:hidden;transform-origin:center;
box-shadow:0 30px 80px -30px rgba(15,20,36,.35)}
:fullscreen #viewport{inset:0}:fullscreen #stage{border-radius:0;box-shadow:none}:fullscreen .bar{opacity:0}:fullscreen .bar:hover{opacity:1}
.page{position:absolute;inset:0;padding:44px 64px 36px;display:flex;flex-direction:column;opacity:0;visibility:hidden;
transition:opacity .35s ease,visibility .35s}.page.on{opacity:1;visibility:visible}
.top{display:flex;align-items:center;gap:12px;font-size:13px;color:#6b7285;margin-bottom:8px}
.top .k{font-weight:700;letter-spacing:.12em;text-transform:uppercase;color:#257de0}.top .b{margin-left:auto;font-weight:700;color:#0f1424}
h2{font-size:36px;line-height:1.1;letter-spacing:-.03em;margin:0 0 6px;font-weight:800;max-width:1100px}
.sub{color:#3d4459;font-size:17px;margin:0 0 18px;max-width:1080px}
.grid{display:grid;gap:22px;flex:1;min-height:0}.col{display:flex;flex-direction:column;gap:18px;min-height:0}
.card{border:1px solid #e7e9ef;border-radius:16px;padding:18px 22px;background:#fff;min-height:0;overflow:auto;position:relative}
.card h3{margin:0 0 12px;font-size:12.5px;letter-spacing:.08em;text-transform:uppercase;color:#6b7285;font-weight:700}
.card h3.mt{margin-top:20px}
.hero{font-size:104px;line-height:.9;font-weight:800;letter-spacing:-.05em;color:#257de0}
.hero-l{font-size:19px;font-weight:600;margin:10px 0 12px;line-height:1.3}
.chips{display:flex;gap:8px;flex-wrap:wrap}.chips span{font-size:13px;border:1px solid #e7e9ef;border-radius:999px;padding:4px 10px;color:#3d4459}
blockquote{font-size:14.5px;color:#3d4459;border-left:3px solid #257de0;padding:3px 0 3px 12px;margin:14px 0 0;font-style:italic}
blockquote cite{display:block;font-style:normal;color:#6b7285;font-size:12px;margin-top:3px}
a{color:#1757ac}
.bars{display:grid;gap:10px}.br{display:grid;grid-template-columns:300px 1fr;gap:14px;align-items:center}
.bl{font-size:14px;color:#3d4459;text-align:right;line-height:1.25}.br.hi .bl{color:#0f1424;font-weight:700}
.bt{display:flex;align-items:center;gap:8px}.bt i{height:26px;border-radius:0 4px 4px 0;background:#c9ced8;display:block}
.br.hi .bt i{background:#257de0}.bt b{font-size:14px;font-weight:600;color:#3d4459}.br.hi .bt b{color:#0f1424;font-weight:800}
.fun{display:flex;gap:8px}.fun div{flex:1;background:#f6f8fc;border-radius:12px;padding:10px 14px}
.fun div.hi{background:#257de0;color:#fff}.fun div.hi span{color:#dbe9fb}.fun b{display:block;font-size:24px;letter-spacing:-.02em}
.fun span{font-size:12.5px;color:#6b7285;line-height:1.3;display:block}.fun .ar{align-self:center;color:#b8c0cc;font-style:normal}
table.mx{border-collapse:separate;border-spacing:0;width:100%;font-size:14px}
.mx th,.mx td{padding:8px 10px;border-bottom:1px solid #eef0f4;text-align:center}
.mx tbody th{text-align:left;font-weight:500;color:#3d4459}.mx thead th{font-size:13.5px;color:#0f1424;font-weight:700}
.mx td.pr{font-size:12px;color:#3d4459;line-height:1.3}
.ck{color:#0f1424;font-weight:800}.no{color:#c9ced8}
.pts{list-style:none;margin:0;padding:0;display:grid;gap:10px}.pts li{display:flex;gap:10px;font-size:15px;align-items:flex-start}
.pts b.i{flex:none;width:24px;height:24px;border-radius:7px;background:#257de0;color:#fff;display:grid;place-items:center;font-size:12.5px}
b.n{color:#1757ac;font-weight:800}
.gaps{list-style:none;margin:0;padding:0;display:grid;gap:12px}.gaps li{border-left:3px solid #f18a59;padding-left:12px}
.gaps b{display:block;font-size:14.5px;line-height:1.35}.gaps span{display:block;font-size:12.5px;color:#6b7285;margin-top:3px;font-style:italic}
.fit{display:grid;grid-template-columns:84px 1fr 40px;align-items:center;gap:10px;margin:7px 0;font-size:15px}
.pips{display:grid;grid-template-columns:repeat(4,1fr);gap:4px}.pips i{height:14px;border-radius:4px;background:#e7e9ef}
.pips i.on{background:#257de0}.fit b{text-align:right}
.hrs{position:relative;height:30px}.hrs .track{position:absolute;top:6px;height:18px;border-radius:4px;background:#e3ebf7}
.hrs .est{position:absolute;top:10px;height:10px;border-radius:0 4px 4px 0;background:#257de0}.hrs .est.over{background:#dc3c3d}
.hrs .cap{position:absolute;top:0;width:3px;height:30px;border-radius:2px;background:#0f1424;margin-left:-1px}
.hl{position:relative;height:18px;font-size:12px;color:#6b7285}.hl span{position:absolute;transform:translateX(-50%);white-space:nowrap}
.hl span:first-child{transform:none}.hl span:last-child{transform:none;margin-left:6px}
.stack{display:flex;gap:2px;height:30px}.stack i{border-radius:4px;min-width:3px}
.legend{list-style:none;padding:0;margin:12px 0 0;display:grid;grid-template-columns:1fr 1fr;gap:6px 16px;font-size:13.5px;color:#3d4459}
.legend i{display:inline-block;width:10px;height:10px;border-radius:3px;margin-right:6px}.legend b{color:#0f1424}
.call{font-size:15px;color:#3d4459;border-left:3px solid #fbb315;padding-left:12px;margin:14px 0 0}
.lead{font-size:15px;margin:0}
.ask{background:#0f1424;color:#fff;border:0;flex:1}.ask h3{color:#9aa3b8}
.ask .row{display:flex;align-items:center;gap:12px;margin-bottom:12px}.ask .big{font-size:30px;font-weight:800;letter-spacing:-.02em}
.ask .pts{grid-template-columns:1fr 1fr;gap:10px 24px}.ask .pts li{font-size:14px;color:#c9cfdc}
.ask .pts b.i{background:#fff;color:#0f1424}.ask b.n{color:#9dc8f7}.ask a{color:#9dc8f7}
.tag{display:inline-block;font-size:10.5px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:#b45309;
border:1px dashed #f0b45a;border-radius:999px;padding:1px 7px;margin-left:4px;vertical-align:1px}.ask .tag{color:#fcd38a;border-color:#a7782c}
.note{font-size:12px;color:#6b7285;margin:10px 0 0}.empty{color:#6b7285;font-size:14px}
details.src{display:inline-block;font-size:12px;color:#6b7285;margin-left:6px}
details.src summary{cursor:pointer;list-style:none;font-weight:600;display:inline}details.src summary::-webkit-details-marker{display:none}
details.src summary:before{content:"↗ "}
details.src ul{position:absolute;z-index:5;left:16px;right:16px;list-style:none;margin:6px 0 0;padding:12px;display:grid;gap:8px;
background:#fff;color:#3d4459;border:1px solid #e7e9ef;border-radius:12px;box-shadow:0 20px 40px -10px rgba(15,20,36,.3);
max-height:240px;overflow:auto;font-size:12.5px}
details.src q{font-style:italic}.src-meta{display:block;font-size:11.5px;color:#6b7285;margin-top:3px}
.spk{position:absolute;left:64px;right:64px;bottom:14px;font-size:14px;color:#fff;background:rgba(15,20,36,.94);border-radius:12px;
padding:12px 16px;display:none;z-index:6}body.notes .spk{display:block}.spk b{color:#9dc8f7}
.bar{position:fixed;left:0;right:0;bottom:0;height:56px;display:flex;align-items:center;gap:10px;padding:0 20px;background:#fff;
border-top:1px solid #e7e9ef;transition:opacity .3s}
.bar button{font:600 14px/1 FONT;padding:9px 14px;border-radius:10px;border:1px solid #e7e9ef;background:#fff;color:#0f1424;cursor:pointer}
.bar button:hover{background:#f6f8fc}.bar button.on{border-color:#257de0;color:#1757ac}
.count{font:600 14px/1 FONT;color:#6b7285;min-width:56px;text-align:center;font-variant-numeric:tabular-nums}
.progress{flex:1;height:4px;border-radius:4px;background:#eef0f4;overflow:hidden}
.progress i{display:block;height:100%;width:0;background:#257de0;transition:width .3s}.hint{color:#6b7285;font-size:12.5px}
@media (prefers-reduced-motion:reduce){.page{transition:none}}
@media(max-width:960px){
 #viewport{inset:0 0 56px 0}
 #stage{inset:0;width:auto;height:auto;border-radius:0;transform:none!important}
 .page{display:none;padding:18px clamp(14px,4vw,34px);overflow:auto}
 .page.on{display:block}.page h2{font-size:clamp(24px,5vw,36px);overflow-wrap:anywhere}
 .page .grid{grid-template-columns:minmax(0,1fr)!important;margin-bottom:14px}
 .card{overflow-wrap:anywhere;padding:14px}
 .br{grid-template-columns:minmax(0,1fr);gap:3px}.bl{text-align:left}.bt{min-width:0}.bt i{max-width:calc(100% - 52px)}
 .fun{flex-wrap:wrap}.fun div{flex:1 1 110px}.fun .ar{display:none}
 .mx{table-layout:fixed}.mx th,.mx td{padding:5px;overflow-wrap:anywhere}
 .bar{gap:4px;padding:0 6px}.bar button{padding:7px 5px}.bar .hint{display:none}.count{min-width:38px}
 .spk{position:static;margin-top:12px}details.src ul{position:static}
 .ask .pts{grid-template-columns:minmax(0,1fr)}
}
@media print{body{overflow:visible;background:#fff}.bar{display:none}#viewport{position:static;display:block}
#stage{position:static;width:1280px;transform:none!important;height:auto;box-shadow:none;border-radius:0}
.page{display:flex;position:relative;opacity:1;visibility:visible;height:720px;page-break-after:always}}
""".replace("FONT", SANS)


def render_pitch(content: dict, report: dict) -> str:
    idx = evidence_index(report)
    title = content["title"]
    brand = re.split(r"\s[—–-]\s|:\s", title, maxsplit=1)[0]
    pain = main_pain(report)
    fit, sc, scan = pain.get("fit") or {}, pain.get("score") or {}, pain.get("competitor_scan") or {}
    s = {k: _slide(content, k) for k in SLIDE_ORDER}

    def notes(*keys):
        txt = " ".join(s[k]["speaker_note"] for k in keys if s[k]["speaker_note"])
        return f'<p class="spk"><b>Speaker notes</b> · {esc_text(txt)}</p>' if txt else ""

    # 1 problem & demand
    n = sc.get("n_authors")
    audience = (report.get("idea") or {}).get("target_customer")
    chips = [str(audience)] if audience else []
    if fit.get("evidence_rank"):
        chips.append(f"#{fit['evidence_rank']} by evidence")
    if sc.get("n_platforms"):
        chips.append(f"{sc['n_platforms']} platform(s)")
    if sc.get("total_authors") and n:
        chips.append(f"{n / sc['total_authors']:.1%} of {sc['total_authors']:,} authors")
    hero = (f'<div class="hero">{n:,}</div><p class="hero-l">people describe this pain: '
            f'{esc_text(short_pain(fit.get("canonical_pain", ""), 70))}</p>' if n else
            f'<p class="hero-l">{esc_text((report.get("idea") or {}).get("problem", ""))}</p>')
    sub = s["solution"]["title"] or (report.get("idea") or {}).get("solution", "")
    p1 = (f'<section class="slide page on" data-key="problem">{_top(1, "Problem & demand", brand)}'
          f'<h2>{esc_text(clip(s["problem"]["title"] or "The problem", 90))}</h2>'
          f'<p class="sub">{"Our answer: " + esc_text(clip(sub, 150)) if sub else ""}</p>'
          f'<div class="grid" style="grid-template-columns:330px minmax(0,1fr)">'
          f'<div class="card">{hero}<div class="chips">{"".join(f"<span>{E(c)}</span>" for c in chips)}</div>'
          f'{"".join(_quote(e) for e in short_quotes(pain))}</div>'
          f'<div class="card"><h3>Top pains · independent authors</h3>{_bars(pain_bars(report))}'
          f'{_funnel(funnel(report, pain))}<p class="note">Blue = states the idea\'s problem. '
          f'Source: M2/M3 evidence collected from public posts and app reviews.</p></div></div>'
          f'{notes("problem", "solution", "customer")}</section>')
    # 2 competition & edge
    p2 = (f'<section class="slide page" data-key="competition">{_top(2, "Competition & our edge", brand)}'
          f'<h2>{esc_text(clip(s["competition"]["title"] or "Competition", 110))}</h2>'
          f'<div class="grid" style="grid-template-columns:minmax(0,1.25fr) minmax(0,1fr);margin-top:12px">'
          f'<div class="card"><h3>What incumbents offer · price & features</h3>{_matrix(scan)}</div>'
          f'<div class="card"><h3>Our edge</h3>{_points(s["competition"]["bullets"], idx, 2, 120)}'
          f'<h3 class="mt">Where they fall short · 1-2★ reviews</h3>{_gaps(scan)}</div></div>'
          f'{notes("competition")}</section>')
    # 3 why us, traction & ask
    p3 = (f'<section class="slide page" data-key="founder_fit">{_top(3, "Why us, plan & ask", brand)}'
          f'<h2>{esc_text(clip(s["founder_fit"]["title"] or "Why us", 90))}</h2>'
          f'<div class="grid" style="grid-template-columns:minmax(0,1fr) minmax(0,1fr);margin-top:12px">'
          f'<div class="card"><h3>Founder fit · M4</h3>{_fit(fit)}{_hours(fit)}'
          f'<h3 class="mt">Why us</h3>{_points(s["founder_fit"]["bullets"], idx, 2, 120)}</div>'
          f'<div class="col"><div class="card"><h3>Willingness to pay{f" · {n:,} authors" if n else ""}</h3>{_payment(pain)}</div>'
          f'<div class="card ask"><h3>The ask & next steps</h3><div class="row"><div class="big">Pre-seed: S$ ___</div>'
          f'<span class="tag">founder to set</span></div>{_points(s["next_steps"]["bullets"], idx, 4, 90)}</div></div></div>'
          f'{notes("founder_fit", "next_steps")}</section>')
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{E(title)}</title>{FONT_LINKS}
<style>{_PITCH_CSS}</style></head><body>
<div id="viewport"><div id="stage">{p1}{p2}{p3}</div></div>
<div class="bar"><button id="prev" title="Previous (←)">← Prev</button><span class="count" id="count"></span>
<button id="next" title="Next (→)">Next →</button><div class="progress"><i id="prog"></i></div>
<span class="hint">← → to navigate</span><button id="notes" title="Speaker notes (N)">Notes</button>
<button id="fs" title="Full screen (F)">Full screen</button></div>
<script>
const P=[...document.querySelectorAll('.page')],stage=document.getElementById('stage');let i=0;
const [prev,next,notes,fs,count,prog]=['prev','next','notes','fs','count','prog'].map(id=>document.getElementById(id));
const fit=()=>{{const v=document.getElementById('viewport').getBoundingClientRect();
stage.style.transform=matchMedia('(max-width: 960px)').matches ? '' :
'translate(-50%,-50%) scale('+Math.min(v.width/1280,v.height/720)*.96+')';}};
const go=n=>{{n=Math.max(0,Math.min(P.length-1,n));P.forEach((p,k)=>p.classList.toggle('on',k===n));
i=n;count.textContent=(i+1)+' / '+P.length;prog.style.width=(i/(P.length-1)*100)+'%';history.replaceState(null,'','#'+(i+1));
document.querySelectorAll('details.src[open]').forEach(d=>d.open=false);
P[i].scrollTop=0;prev.disabled=i===0;next.disabled=i===P.length-1;}};
prev.onclick=()=>go(i-1);next.onclick=()=>go(i+1);
notes.onclick=()=>notes.classList.toggle('on',document.body.classList.toggle('notes'));
fs.disabled=!document.fullscreenEnabled;
fs.onclick=async()=>{{try{{if(document.fullscreenElement)await document.exitFullscreen();
else await document.documentElement.requestFullscreen();}}catch{{fs.textContent='Full screen unavailable';}}}};
addEventListener('keydown',e=>{{if(e.target.closest('summary,a,button,input,textarea') && e.key===' ')return;
if(['ArrowRight','PageDown',' '].includes(e.key)){{e.preventDefault();go(i+1)}}
if(['ArrowLeft','PageUp'].includes(e.key)){{e.preventDefault();go(i-1)}}
if(e.key==='Home')go(0);if(e.key==='End')go(P.length-1);if(e.key==='f')fs.onclick();if(e.key==='n')notes.onclick();}});
addEventListener('hashchange',()=>go((parseInt(location.hash.slice(1))||1)-1));
addEventListener('resize',fit);addEventListener('fullscreenchange',()=>setTimeout(fit,50));
fit();go((parseInt(location.hash.slice(1))||1)-1);
</script></body></html>"""
