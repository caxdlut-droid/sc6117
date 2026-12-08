"""Shared by M9 and M10: what the model may cite, the report summary it reads, the
citation check, and the HTML pieces both templates use.

A report is the JSON snapshot the validation (M1-M5) produces: idea, profile,
idea_check and pains (each with fit, score.evidence, competitor_scan and
counter_evidence). Citable ids are evidence item ids (a user quote) and pain cluster
ids (pain-level facts: author counts, scores, fit, hours, competitors, prices)."""
from __future__ import annotations

import html
import json
import re


def evidence_index(report: dict) -> dict[str, dict]:
    """Citable ids in the report: every evidence item (quote + link) and every pain cluster
    (for pain-level facts: author counts, scores, fit, hours, competitors and prices)."""
    idx = {}
    for r in (report.get("idea_check") or {}).get("nearest", []):
        idx[r["cluster_id"]] = {"quote": f"{r['canonical_pain']} ({r['n_authors']} authors)",
                                "source_url": "", "platform": "cluster"}
    for p in report.get("pains", []):
        f, sc = p["fit"], p.get("score") or {}
        idx[f["cluster_id"]] = {"quote": f"{f.get('canonical_pain', '')} ({sc.get('n_authors', '?')} authors)",
                                "source_url": "", "platform": "cluster"}
        for e in sc.get("evidence", []):
            idx[e["item_id"]] = {"quote": e["quote"], "source_url": e["source_url"],
                                 "platform": e.get("platform", "")}
    return idx


def report_brief(report: dict, quotes_per_pain: int = 5) -> str:
    """Compact text of the report for the LLM. Evidence quotes carry [item_id] tags; pains
    are named 'cluster C001' (citable for pain-level facts). No other square brackets."""
    idea = report.get("idea") or {}
    prof = report.get("profile") or {}
    ic = report.get("idea_check") or {}
    L = ["IDEA", f"- target customer: {idea.get('target_customer') or 'unknown'}",
         f"- problem: {idea.get('problem') or 'unknown'}", f"- solution: {idea.get('solution') or 'unknown'}",
         "", "FOUNDER PROFILE", prof.get("profile_text", "unknown"), "",
         f"IDEA CHECK: {ic.get('verdict', 'not run')}; matched authors: {ic.get('matched_authors', 0)}"]
    for r in ic.get("nearest", [])[:6]:
        L.append(f"- cluster {r['cluster_id']} ({r['relation']}, {r['n_authors']} authors, "
                 f"flags: {', '.join(r['flags']) or 'none'}): {r['canonical_pain']}")
    for k, p in enumerate(report.get("pains", []), 1):
        f, sc, scan = p["fit"], p.get("score") or {}, p.get("competitor_scan") or {}
        L += ["", f"PAIN #{k}, cluster {f['cluster_id']}: {f.get('canonical_pain', '')}",
              f"- evidence score {f.get('evidence_score')} (rank {f.get('evidence_rank')}), "
              f"{sc.get('n_authors')} authors on {sc.get('n_platforms')} platform(s), "
              f"flags: {', '.join(f.get('flags') or []) or 'none'}",
              f"- payment evidence (authors): {sc.get('payment_breakdown', {})}",
              f"- fit {f.get('fit_score')}; MVP: {(f.get('mvp_proposal') or {}).get('form_factor')} - "
              f"{(f.get('mvp_proposal') or {}).get('description', '')}",
              f"- build hours: estimated {f.get('estimated_build_hours')} vs available {f.get('available_hours')}",
              "- fit scores: " + ", ".join(f"{d} {v['score']}/4" for d, v in (f.get('dimensions') or {}).items()),
              f"- founder is missing: {', '.join(f.get('missing', [])) or 'nothing flagged'}"]
        for e in sc.get("evidence", [])[:quotes_per_pain]:
            L.append(f"  [{e['item_id']}] \"{e['quote'][:220]}\" (payment: {e.get('payment_signal', 'none')})")
        comps = [r for r in (scan.get("matrix") or {}).get("rows", [])]
        if comps:
            L.append("- competitors: " + "; ".join(f"{c['name']} ({c['category']}, price: {c['price']})" for c in comps))
        for g in scan.get("gaps", [])[:4]:
            L.append(f"- unmet need in competitor reviews: {g['gap']} (\"{g['quote'][:120]}\")")
        for c in p.get("counter_evidence", []):
            L.append(f"- counter-evidence: {c}")
    return "\n".join(L)


def clean_points(points: list[dict], idx: dict) -> tuple[list[dict], int]:
    """Drop evidence ids not in the report; return points and how many ids were dropped."""
    dropped = 0
    for p in points:
        ids = [i for i in dict.fromkeys(p.get("evidence_ids", [])) if i in idx]
        dropped += len(p.get("evidence_ids", [])) - len(ids)
        p["evidence_ids"] = ids
    return points, dropped


def confirmed_brief(confirmed: dict, report: dict) -> str:
    return (f"CONFIRMED IDEA (version {confirmed['idea_version']}):\n"
            f"{json.dumps(confirmed['idea'], ensure_ascii=False)}\n\nVALIDATION REPORT:\n{report_brief(report)}")


# ------------------------------------------------------------------ HTML helpers shared by both templates
# Self-contained pages (inline CSS/JS, one optional web font with system fallbacks). Text from the
# model is always escaped; evidence links come only from the report's evidence index.
E = html.escape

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


def report_stats(report: dict) -> list[tuple[str, str]]:
    """Headline numbers that are facts in the report (never generated)."""
    tr, ic = report.get("traceability") or {}, report.get("idea_check") or {}
    plats, comps = set(), set()
    for p in report.get("pains", []):
        plats |= {e.get("platform") for e in (p.get("score") or {}).get("evidence", []) if e.get("platform")}
        comps |= {r["name"] for r in ((p.get("competitor_scan") or {}).get("matrix") or {}).get("rows", [])}
    out = []
    if tr.get("raw_posts"):
        out.append((f"{tr['raw_posts']:,}", "public posts and reviews analysed"))
    if ic.get("matched_authors"):
        out.append((f"{ic['matched_authors']:,}", "people describe this exact problem"))
    if plats:
        out.append((str(len(plats)), "source platforms quoted"))
    if comps:
        out.append((str(len(comps)), "competitors reviewed"))
    return out


def sources_html(ids: list[str], idx: dict, label: str = "Sources") -> str:
    items = []
    for i in ids:
        if i not in idx:
            continue
        e = idx[i]
        if e["source_url"]:
            items.append(f'<li><q>{esc_text(e["quote"][:240])}</q><span class="src-meta">{E(platform_name(e["platform"]))}'
                         f' · <a href="{E(e["source_url"])}" target="_blank" rel="noopener">open source ↗</a>'
                         f'</span></li>')
        else:                            # a pain cluster: name and author count
            items.append(f'<li>{esc_text(e["quote"][:240])}<span class="src-meta">pain cluster {E(i)}</span></li>')
    if not items:
        return ""
    return (f'<details class="src"><summary>{label} · {len(items)}</summary>'
            f'<ul>{"".join(items)}</ul></details>')


def clip(text: str, n: int) -> str:
    text = str(text).strip(QUOTES + " ")
    return text if len(text) <= n else text[:n].rsplit(" ", 1)[0].rstrip(",;:") + "…"


def quotes_for(ids: list[str], idx: dict) -> list[dict]:
    return [idx[i] for i in ids if i in idx and idx[i]["source_url"]]


# ------------------------------------------------------------------ keep an opened preview current
# A preview link stays on the main page after the founder starts a new session or confirms a changed
# idea, so it can point at pages generated for an earlier idea. When the page is served by the app
# (/api/generations/<id>/html, no ?version=), this script asks the app which confirmation the founder's
# current session has. If it differs from the one this page was generated for, it requests the page
# for the current confirmation (POST /api/generations returns the existing one or generates it) and
# opens that instead. If the current session has not confirmed an idea yet, it says so on top of the
# page. Uses only existing endpoints; does nothing when the file is opened from disk.
FRESHNESS_JS = """<script>
(async () => {
  const m = location.pathname.match(/^\\/api\\/generations\\/([^/]+)\\/html$/);
  if (!m || new URLSearchParams(location.search).has('version')) return;
  const call = async (url, opt) => {
    const r = await fetch(url, Object.assign({credentials: 'same-origin', headers: {'Content-Type': 'application/json'}}, opt));
    if (!r.ok) throw new Error(r.status + ' ' + (await r.text()).slice(0, 160));
    return r.json();
  };
  const notice = (msg, cover) => {
    let n = document.getElementById('sv-fresh');
    if (!n) {
      n = document.createElement('div'); n.id = 'sv-fresh'; n.setAttribute('role', 'status');
      n.style.cssText = 'position:fixed;z-index:2147483647;display:grid;place-items:center;pointer-events:none';
      n.innerHTML = '<p style="margin:0;pointer-events:auto;max-width:min(92vw,620px);padding:14px 18px;border-radius:14px;' +
        'background:#111827;color:#fff;font:15px/1.5 system-ui,-apple-system,sans-serif;box-shadow:0 16px 40px rgba(0,0,0,.35)"></p>';
      document.body.append(n);
    }
    n.style.inset = cover ? '0' : '16px 0 auto 0';
    n.style.background = cover ? 'rgba(255,255,255,.82)' : 'transparent';
    n.querySelector('p').textContent = msg;
  };
  let busy = false;
  try {
    const gen = await call('/api/generations/' + m[1]);
    const me = await call('/api/me');
    const sid = localStorage.getItem('sv_session:' + ((me.user && me.user.id) || 'local'));
    if (!sid) return;
    const ses = await call('/api/sessions/' + encodeURIComponent(sid));
    if (ses.confirmed_id === gen.confirmed_id) return;           // this page is for the current idea
    const what = gen.kind === 'pitch' ? 'pitch deck' : 'landing page';
    if (!ses.confirmed_id) {
      notice('This ' + what + ' was made for an earlier idea. Your current session has not confirmed an idea yet: ' +
             'validate it and click "Confirm this idea" on the main page to get a new one.', false);
      return;
    }
    busy = true;
    notice('Your idea has changed - generating the new ' + what + '. This can take a minute.', true);
    const fresh = await call('/api/generations', {method: 'POST',
      body: JSON.stringify({confirmed_id: ses.confirmed_id, kind: gen.kind})});
    location.replace('/api/generations/' + encodeURIComponent(fresh.id) + '/html');
  } catch (e) {
    if (busy) notice('Could not make the page for your current idea (' + e.message + '). ' +
                     'This is the page for an earlier idea.', false);
  }
})();
</script>"""
