"""Startup Validator UI.  Run:  streamlit run app.py
Design rule: evidence first. Every claim is one click from its source; rejected and
unsupported items are shown openly instead of being hidden."""
from __future__ import annotations

import html
import json
import re

import pandas as pd
import streamlit as st

from sv import ui_data
from sv.config import Settings
from sv.db import Database
from sv.llm import LLM
from sv.m1_profile import OPENING, extract, load_profile, missing_questions, profile_text

st.set_page_config(page_title="Startup Validator", page_icon="🔎", layout="wide")

FLAG_STYLE = {"low_evidence": ":orange[low evidence]", "single_platform": ":orange[single platform]",
              "no_payment_signal": ":red[no payment signal]", "stale": ":orange[stale]"}
COVERAGE_STYLE = {
    "competitors_found": ":green[competitors found]",
    "substitutes_only": ":orange[substitutes only]",
    "insufficient_coverage": ":red[search coverage insufficient]",
    "none_found_after_adequate_search": ":orange[none found after adequate search (not proof of an open market)]",
}


def esc(text) -> str:
    """Scraped text is untrusted: escape HTML and flatten newlines before rendering."""
    return html.escape(re.sub(r"\s+", " ", str(text or "")))


def url(u) -> str:
    """Make a scraped URL safe inside a markdown link."""
    u = str(u or "")
    return u.replace("(", "%28").replace(")", "%29").replace(" ", "%20") if u.startswith(("http://", "https://")) else ""


@st.cache_resource
def ctx():
    s = Settings.from_env()
    db = Database(s.db_path)
    return s, db, LLM(s, db)


def flags_md(flags: list[str]) -> str:
    return " · ".join(FLAG_STYLE.get(f, f) for f in flags) if flags else ":green[no flags]"


def empty_state(msg: str, step: str):
    st.info(f"{msg}  \nGo to **Pipeline** and run: *{step}*.")


def run_step(label: str, fn):
    """Run a long step with a spinner and readable errors."""
    s, _, _ = ctx()
    if not s.has_key:
        st.error(f"{s.key_hint} is not set. Add it to .env and restart the app.")
        return None
    try:
        with st.spinner(f"{label} ... (LLM calls can take a few minutes)"):
            result = fn()
        st.success(f"{label}: done")
        return result
    except SystemExit as e:  # raised by modules with a friendly message
        st.warning(str(e))
    except Exception as e:
        st.error(f"{label} failed: {e}")
    return None


# ───────────────────────── Pipeline ─────────────────────────
def page_pipeline():
    s, db, llm = ctx()
    st.title("Pipeline")
    f = ui_data.funnel(db)
    cols = st.columns(5)
    for col, (k, label) in zip(cols, [("raw_posts", "Raw posts"), ("passed_prefilter", "Passed prefilter"),
                                      ("extracted_pain", "Pain extracted"), ("quote_verified", "Quote verified"),
                                      ("accepted", "Accepted")]):
        col.metric(label, f[k])
    cols = st.columns(4)
    for col, (k, label) in zip(cols, [("clusters", "Clusters"), ("scored", "Scored"),
                                      ("fit_results", "Fit assessed"), ("competitor_scans", "Competitor scans")]):
        col.metric(label, f[k])
    if f["extracted_pain"] and f["quote_verified"] < f["extracted_pain"]:
        st.caption(f"{f['extracted_pain'] - f['quote_verified']} extracted items were dropped because the "
                   "quote was not found in the source text.")
    st.divider()

    with st.expander("1 · Collect posts (M2)", expanded=f["raw_posts"] == 0):
        with st.form("collect"):
            queries = st.text_area("Search queries (one per line)", "budgeting app\ntrack expenses").splitlines()
            subs = st.text_input("Subreddits (space separated, needs Reddit credentials)", "")
            play = st.text_input("Play Store app ids (space separated, reads 1–3★ reviews)", "")
            hn = st.checkbox("Hacker News", value=True)
            per_query = st.slider("Posts per query", 10, 100, 50, 10)
            go = st.form_submit_button("Collect")
        if go:
            from sv import m2_collect as col

            def _collect():
                posts = []
                qs = [q.strip() for q in queries if q.strip()]
                if hn:
                    posts += col.collect_hn(s, qs, per_query)
                if subs.split():
                    posts += col.collect_reddit(s, qs, subs.split(), per_query)
                if play.split():
                    posts += col.collect_play(s, play.split())
                return len(posts), col.save_posts(db, posts)

            res = run_step("Collect", _collect)
            if res:
                st.write(f"Fetched {res[0]} posts, {res[1]} new.")

    with st.expander("2 · Extract, verify quotes and cluster (M2)"):
        domain = st.text_input("Domain focus", key="domain", placeholder="e.g. student budgeting")
        limit = st.number_input("Limit (0 = all new posts)", 0, 5000, 0, step=50)
        c1, c2 = st.columns(2)
        if c1.button("Extract pain points"):
            from sv.m2_extract import run_extraction
            res = run_step("Extraction", lambda: run_extraction(llm, db, s, domain, int(limit) or None))
            if res:
                st.json(res)
        if c2.button("Cluster"):
            from sv.m2_extract import run_clustering
            res = run_step("Clustering", lambda: run_clustering(llm, db, s))
            if res is not None:
                st.write(f"{res} clusters")

    with st.expander("3 · Score evidence (M3)"):
        if st.button("Annotate and score"):
            from sv.m3_score import run_annotation, run_scoring
            res = run_step("Scoring", lambda: (run_annotation(llm, db, s), len(run_scoring(db, s))))
            if res:
                st.write(f"Annotated {res[0]} items, scored {res[1]} clusters")

    with st.expander("4 · Match to founder (M4)"):
        strict = st.checkbox("Only clusters that qualify (enough authors, 2+ platforms, payment signal)")
        if st.button("Run fit matching"):
            from sv.m4_fit import run_fit
            res = run_step("Fit matching", lambda: run_fit(llm, db, s, strict))
            if res is not None:
                st.write(f"{len(res)} ideas assessed")

    with st.expander("5 · Competitor scan (M5)"):
        top = st.slider("Top ideas to scan", 1, 5, 3)
        st.caption("Fetches public pages politely (robots.txt, 1 request/second). Takes a few minutes per idea.")
        if st.button("Scan competitors"):
            from sv.m5_competitors import run_competitors
            res = run_step("Competitor scan", lambda: run_competitors(llm, db, s, top))
            if res is not None:
                st.write(f"{len(res)} ideas scanned")


# ───────────────────────── M1 Founder profile ─────────────────────────
def _reset_interview():
    for k in ("tx", "pending", "round", "prof"):
        st.session_state.pop(k, None)


def page_profile():
    s, db, llm = ctx()
    st.title("Founder profile")
    saved = db.query("SELECT data FROM profile WHERE id=1")
    if saved and "pending" not in st.session_state:
        p = json.loads(saved[0]["data"])
        c1, c2, c3 = st.columns(3)
        c1.metric("Budget (SGD)", p.get("budget_sgd") if p.get("budget_sgd") is not None else "unknown")
        c2.metric("Hours / week", p.get("hours_per_week") if p.get("hours_per_week") is not None else "unknown")
        c3.metric("Location", p.get("location") or "unknown")
        st.markdown("**Interests:** " + (", ".join(p["interests"]) or "—"))
        st.markdown("**Skills:** " + (", ".join(p["skills"]) or "—"))
        st.markdown("**Network:** " + (", ".join(p["network"]) or "—"))
        gaps = missing_questions(p)
        if gaps:
            st.warning("Profile gaps (these lower fit scores):\n\n" + "\n".join(f"- {g}" for g in gaps))
        else:
            st.success("Profile is complete.")
        if st.button("Redo interview"):
            _reset_interview()
            st.session_state.pending, st.session_state.tx, st.session_state.round = [OPENING], [], 0
            st.rerun()
        return

    if "pending" not in st.session_state:
        st.session_state.pending, st.session_state.tx, st.session_state.round = [OPENING], [], 0
    pending, rnd = st.session_state.pending, st.session_state.round
    st.caption(f"Round {rnd + 1} of 4. The more specific your answers, the better the fit scores.")
    with st.form(f"interview_{rnd}"):
        answers = [st.text_area(q, key=f"ans_{rnd}_{i}", height=100) for i, q in enumerate(pending)]
        submitted = st.form_submit_button("Submit")
    if not submitted:
        return
    if not all(a.strip() for a in answers):
        st.warning("Please answer every question (write 'none' if it does not apply).")
        return
    for q, a in zip(pending, answers):
        st.session_state.tx += [f"Q: {q}", f"A: {a}"]

    def _extract():
        return extract(llm, "\n".join(st.session_state.tx))

    prof = run_step("Reading your answers", _extract)
    if prof is None:
        return
    d = prof.model_dump()
    qs = list(dict.fromkeys(missing_questions(d) + prof.follow_up_questions))[:3]
    if qs and rnd < 3:
        st.session_state.pending, st.session_state.round = qs, rnd + 1
        st.rerun()
    d["transcript"] = st.session_state.tx
    d["complete"] = not missing_questions(d)
    db.put_json("profile", "id", 1, d)
    _reset_interview()
    st.rerun()


# ───────────────────────── M2 Pain-point explorer ─────────────────────────
def page_pains():
    _, db, _ = ctx()
    st.title("Pain-point explorer")
    show_rejected = st.toggle("Show rejected items (quote not found, sarcasm, one-off, rant)", value=False)
    rows = ui_data.pain_rows(db, include_rejected=show_rejected)
    if not rows:
        return empty_state("No pain points yet.", "Collect → Extract → Cluster")
    df = pd.DataFrame(rows)
    f1, f2, f3 = st.columns(3)
    plats = f1.multiselect("Platform", sorted(df["platform"].unique()))
    types = f2.multiselect("Pain type", sorted(df["pain_type"].unique()))
    text = f3.text_input("Search quote or summary")
    if plats:
        df = df[df["platform"].isin(plats)]
    if types:
        df = df[df["pain_type"].isin(types)]
    if text:
        mask = df["quote"].str.contains(text, case=False, na=False) | df["summary"].str.contains(text, case=False, na=False)
        df = df[mask]
    st.caption(f"{len(df)} items")

    view = st.radio("View", ["Clusters", "All items"], horizontal=True)
    if view == "All items":
        st.dataframe(df[["status", "platform", "date", "summary", "quote", "wtp", "verify", "cluster_id", "source_url"]],
                     hide_index=True, width="stretch",
                     column_config={"source_url": st.column_config.LinkColumn("Source", display_text="open"),
                                    "quote": st.column_config.TextColumn("Quote (verbatim)", width="large"),
                                    "summary": st.column_config.TextColumn("Pain", width="medium")})
        return
    grouped = df[df["cluster_id"] != ""].groupby(["cluster_id", "canonical_pain"])
    for (cid, pain), g in sorted(grouped, key=lambda kv: -len(kv[1])):
        with st.expander(f"{cid} · {pain}  ({len(g)} items, {g['platform'].nunique()} platform(s))"):
            for _, r in g.iterrows():
                st.markdown(f"> {esc(r['quote'])}  \n"
                            f"<sub>{esc(r['platform'])} · {esc(r['date'])} · payment signal: {esc(r['wtp'])} · "
                            f"quote check: {esc(r['verify'])} · [source]({url(r['source_url'])})</sub>",
                            unsafe_allow_html=True)
    loose = df[df["cluster_id"] == ""]
    if len(loose):
        with st.expander(f"Not in any cluster ({len(loose)})"):
            st.dataframe(loose[["status", "platform", "summary", "quote", "source_url"]], hide_index=True,
                         column_config={"source_url": st.column_config.LinkColumn("Source", display_text="open")})


# ───────────────────────── M3 Evidence ranking ─────────────────────────
def page_ranking():
    s, db, _ = ctx()
    st.title("Evidence ranking")
    rows = ui_data.score_rows(db)
    if not rows:
        return empty_state("Nothing scored yet.", "Annotate and score")
    st.caption("Score = frequency, emotion, recency and payment signal. Weights are adjustable assumptions, "
               "so check the 'stays in top 5' column: it shows how stable each rank is when weights change.")
    df = pd.DataFrame([{
        "rank": r["rank"], "cluster": r["cluster_id"], "pain": r["canonical_pain"],
        "score": r["evidence_score"], "authors": r["n_authors"], "platforms": r["n_platforms"],
        "stays in top 5": round(100 * r.get("top_k_inclusion", 0)), "qualifies": r["qualifies"],
        "flags": ", ".join(r["flags"])} for r in rows])
    st.dataframe(df, hide_index=True, width="stretch", column_config={
        "score": st.column_config.ProgressColumn("Evidence score", min_value=0, max_value=100, format="%.0f"),
        "stays in top 5": st.column_config.ProgressColumn("Stays in top 5 (%)", min_value=0, max_value=100, format="%d"),
        "pain": st.column_config.TextColumn("Pain", width="large")})

    pick = st.selectbox("Inspect a cluster", [r["cluster_id"] for r in rows],
                        format_func=lambda c: f"{c} · " + next(r["canonical_pain"] for r in rows if r["cluster_id"] == c)[:80])
    r = next(x for x in rows if x["cluster_id"] == pick)
    left, right = st.columns([1, 2])
    with left:
        st.markdown(flags_md(r["flags"]))
        comp = pd.DataFrame({"component": list(r["components"]), "value (0–1)": list(r["components"].values())}).set_index("component")
        st.bar_chart(comp)
        st.caption("Weights: " + ", ".join(f"{k} {v}" for k, v in r["weights"].items()))
    with right:
        st.markdown(f"**Evidence** ({r['n_authors']} independent authors, {r['n_items']} items)")
        for e in r["evidence"][:10]:
            st.markdown(f"> {esc(e['quote'])}  \n<sub>{esc(e['platform'])} · emotion {e['emotion_intensity']}/5 · "
                        f"payment: {esc(e['payment_signal'])} · [source]({url(e['source_url'])})</sub>", unsafe_allow_html=True)


# ───────────────────────── M4 + M5 Idea cards ─────────────────────────
def page_ideas():
    s, db, _ = ctx()
    st.title("Idea cards")
    cards = ui_data.idea_cards(db)
    if not cards:
        return empty_state("No fit results yet.", "Run fit matching")
    st.caption("Each card combines evidence (M3), founder fit (M4) and the competitor scan (M5). "
               "The kill / pivot decision (M11) is not built yet, so no verdict is shown.")
    for c in cards:
        sd = c.get("score_detail", {})
        with st.container(border=True):
            st.subheader(f"#{c['rank']} · {c['canonical_pain']}")
            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Combined", c["combined"])
            m2.metric("Evidence (0–100)", c["evidence_score"])
            m3.metric("Fit (0–1)", c["fit_score"])
            m4.metric("Authors / platforms", f"{sd.get('n_authors', '?')} / {sd.get('n_platforms', '?')}")
            st.markdown("Evidence flags: " + flags_md(c["flags"]))

            t1, t2, t3, t4 = st.tabs(["Founder fit", "Competitors", "Gaps", "Evidence"])
            with t1:
                st.markdown(f"**Solution concept (hypothesis, not evidence):** {c['solution_concept']}")
                st.markdown(f"**Cheapest demand test (1 week):** {c['mvp_test']}")
                dims = pd.DataFrame([{"dimension": k, "score (0–2)": v["score"], "cited from your profile": v["profile_evidence"] or "—",
                                      "reason": v["reason"]} for k, v in c["dimensions"].items()])
                st.dataframe(dims, hide_index=True, width="stretch")
                if c["missing"]:
                    st.markdown("**What you are missing:**\n" + "\n".join(f"- {m}" for m in c["missing"]))
                for note in c.get("citation_downgrades", []):
                    st.caption(f":orange[Adjusted] {note}")
            with t2:
                scan = c.get("scan")
                if not scan:
                    st.info("No competitor scan yet. Run it from the Pipeline page.")
                else:
                    st.markdown("Coverage: " + COVERAGE_STYLE.get(scan["coverage"], scan["coverage"]) +
                                f"  ·  queries: {len(scan['queries'])}  ·  sources: {', '.join(scan['sources']) or '—'}")
                    if c["competitors"]:
                        cdf = pd.DataFrame([{"name": x["name"], "type": x["category"], "target user": x["target_user"],
                                             "price model": x["price_model"], "pricing": x["pricing_summary"],
                                             "source": x["source_url"]} for x in c["competitors"]])
                        st.dataframe(cdf, hide_index=True, width="stretch",
                                     column_config={"source": st.column_config.LinkColumn("Source", display_text="open")})
            with t3:
                gaps = (c.get("scan") or {}).get("gaps", [])
                if not gaps:
                    st.caption("No verified gaps (a gap is only listed if its review quote is found in the source).")
                for g in gaps:
                    st.markdown(f"**{esc(g['gap'])}**  \n> {esc(g['quote'])}  \n<sub>{esc(g['app'])} · [source]({url(g['source_url'])})</sub>",
                                unsafe_allow_html=True)
            with t4:
                for e in sd.get("evidence", [])[:8]:
                    st.markdown(f"> {esc(e['quote'])}  \n<sub>{esc(e['platform'])} · payment: {esc(e['payment_signal'])} · "
                                f"[source]({url(e['source_url'])})</sub>", unsafe_allow_html=True)
    from sv.report import build_report
    path = build_report(db)
    with open(path, encoding="utf-8") as fh:
        st.download_button("Download report.md", fh.read(), file_name="report.md", mime="text/markdown")


# ───────────────────────── M9 Landing page / M10 Pitch ─────────────────────────
def page_launch():
    s, db, llm = ctx()
    st.title("Landing page (M9) & pitch (M10)")
    cards = ui_data.idea_cards(db)
    if not cards:
        empty_state("No fit results yet.", "4 · Match to founder (M4)")
        return
    label = {c["cluster_id"]: f"#{c.get('rank', '?')} {c['canonical_pain'][:80]}" for c in cards}
    cid = st.selectbox("Idea", list(label), format_func=label.get)
    st.caption("Generated copy may only state facts from this idea's ledger (M3-M9 results). "
               "Lines citing missing facts or containing numbers not in a cited fact are dropped.")

    st.subheader("M9 · Landing page")
    c1, c2 = st.columns(2)
    if c1.button("Generate landing page"):
        from sv.m9_landing import generate
        run_step("Landing page", lambda: generate(llm, db, s, cid))
    if c2.button("Generate no-evidence baseline page"):
        from sv.m9_landing import generate
        run_step("Baseline page", lambda: generate(llm, db, s, cid, baseline=True))
    for r in ui_data.landing_rows(db, cid):
        a = r["audit"]
        with st.container(border=True):
            st.markdown(f"**{esc(r['product_name'])}** · variant `{r['variant']}` · `{r['path']}`")
            st.caption(f"claims {a['claims']} · supported {a['supported']} · dropped {a['dropped']}")
            try:
                with open(r["path"], encoding="utf-8") as fh:
                    st.download_button("Download index.html", fh.read(), file_name="index.html",
                                       mime="text/html", key=f"lp-{cid}-{r['variant']}")
            except OSError:
                st.warning("HTML file missing; regenerate it.")
    with st.form("lp-log"):
        st.markdown("**Record results** (from Netlify / Formspree / your own count)")
        f1, f2, f3 = st.columns(3)
        visits = f1.number_input("Visits", 0, step=1)
        signups = f2.number_input("Sign-ups", 0, step=1)
        variant = f3.selectbox("Variant", ["system", "baseline"])
        tiers = st.text_input("Price option counts", placeholder="Basic=3, Pro=1")
        if st.form_submit_button("Save"):
            from sv.m9_landing import log_metrics
            try:
                t = {k.strip(): int(v) for k, _, v in (x.rpartition("=") for x in tiers.split(",") if "=" in x)}
                st.write(log_metrics(db, cid, int(visits), int(signups), t, variant))
            except (SystemExit, ValueError) as e:
                st.error(str(e) or "Invalid input")

    st.subheader("M10 · Pitch")
    if st.button("Generate one-pager + deck"):
        from sv.m10_pitch import generate as pitch
        run_step("Pitch", lambda: pitch(llm, db, s, cid))
    p = db.get_json("pitches", "cluster_id", cid)
    if p:
        a = p["audit"]
        st.caption(f"claims {a['claims']} · supported {a['supported']} · no fact {a['no_fact']} · "
                   f"unsupported number {a['unsupported_number']} · dropped {a['dropped']}")
        for key, mime in (("onepager", "text/markdown"), ("deck", "text/html")):
            try:
                with open(p[key], encoding="utf-8") as fh:
                    body = fh.read()
                st.download_button(f"Download {key}", body, file_name=p[key].rsplit("/", 1)[-1],
                                   mime=mime, key=f"{key}-{cid}")
                if key == "onepager":
                    with st.expander("Preview one-pager"):
                        st.markdown(body)
            except OSError:
                st.warning(f"{key} file missing; regenerate it.")


# ───────────────────────── Evaluation ─────────────────────────
def page_eval():
    _, db, _ = ctx()
    st.title("Evaluation dashboard")
    m = ui_data.eval_metrics(db)
    st.subheader("Evidence traceability")
    c1, c2, c3, c4 = st.columns(4)
    rate = m["quote_verified_rate"]
    c1.metric("Quote found in source", f"{rate:.0%}" if rate is not None else "n/a")
    c2.metric("Extracted pain items", m["extracted_pain"])
    c3.metric("Dropped: quote not found", m["extracted_pain"] - m["quote_verified"])
    c4.metric("Fuzzy matches", m["verify_methods"].get("fuzzy", 0))
    if m["exclusion_reasons"]:
        st.bar_chart(pd.Series(m["exclusion_reasons"], name="items"))
    st.subheader("Guardrails that fired")
    g1, g2, g3, g4 = st.columns(4)
    g1.metric("M3 scores downgraded (unverifiable evidence)", f"{m['annotations_downgraded']} / {m['annotations']}")
    g2.metric("M4 scores reset (no citation)", m["fit_citation_downgrades"])
    g3.metric("M5 prices unverified", m["prices_unverified"])
    g4.metric("M5 verified gaps", m["verified_gaps"])
    st.subheader("Clustering")
    k1, k2, k3 = st.columns(3)
    k1.metric("Clusters", m["clusters"])
    k2.metric("Singleton clusters", m["singleton_clusters"])
    k3.metric("Outliers removed by LLM", m["outliers_removed"])
    if m["coverage"]:
        st.subheader("Competitor-scan coverage")
        st.write({k: v for k, v in m["coverage"].items()})
    st.divider()
    st.caption("Not yet measured here (to add): system vs ChatGPT fit ratings, blind ratings, kill-check "
               "rejection / false-kill rate, sampled 'does the source support the claim' check.")


PAGES = {"Pipeline": page_pipeline, "Founder profile": page_profile, "Pain-point explorer": page_pains,
         "Evidence ranking": page_ranking, "Idea cards": page_ideas, "Landing & pitch": page_launch,
         "Evaluation": page_eval}

with st.sidebar:
    st.markdown("### 🔎 Startup Validator")
    choice = st.radio("Go to", list(PAGES), label_visibility="collapsed")
    s, db, _ = ctx()
    if not s.has_key:
        st.warning(f"{s.key_hint} missing: viewing stored data only.")
    st.caption(f"Database: `{s.db_path}` · LLM: `{s.provider}` / `{s.model_main}`")
PAGES[choice]()
