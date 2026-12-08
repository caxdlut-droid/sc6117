"""Command-line entry point for M1-M5 (DeepSeek).

  uv run python run.py profile                       # M1 interview; --set budget_sgd=300 edits it
  uv run python run.py idea --text "NTU hall students ... I want to build ..."
  uv run python run.py collect --domain "student budgeting" --queries "budgeting app" "split bills" \
        --hn --subreddits personalfinance singapore --play com.example.app --apple 123456789
  uv run python run.py import --file data/g2_sample.csv            # manual / offline samples
  uv run python run.py extract --domain "student budgeting"
  uv run python run.py cluster
  uv run python run.py score
  uv run python run.py match
  uv run python run.py compete --top 3
  uv run python run.py report
"""
from __future__ import annotations

import argparse
import json
import logging

from sv.config import Settings
from sv.db import Database
from sv.embed import Embedder
from sv.llm import LLM


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description="Startup Validator M1-M5 (DeepSeek)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("profile", help="M1: founder interview with follow-up questions")
    p.add_argument("--text", help="first answer (skip the opening prompt)")
    p.add_argument("--set", nargs="+", metavar="FIELD=VALUE",
                   help="edit the saved profile, e.g. budget_sgd=300 skills='Python, 2 years; React' "
                        "(lists use ';'; 'unknown' clears a field)")
    p.add_argument("--show", action="store_true", help="print the saved profile")

    d = sub.add_parser("idea", help="M1: record or change the founder's idea (new version each change)")
    d.add_argument("--text", default="", help="free text; the LLM extracts only what is said")
    d.add_argument("--customer", default="", help="target customer")
    d.add_argument("--problem", default="")
    d.add_argument("--solution", default="")
    d.add_argument("--list", action="store_true", help="show all idea versions")
    dc = sub.add_parser("document", help="M1: read a business plan (PDF/DOCX/TXT/MD) into profile and idea")
    dc.add_argument("--file", required=True)
    sub.add_parser("idea-check", help="M1/M3: does the collected evidence cover the idea's problem?")

    c = sub.add_parser("collect", help="M2: pull raw posts from public sources")
    c.add_argument("--queries", nargs="+", default=[], help="domain keywords / search queries")
    c.add_argument("--hn", action="store_true", help="Hacker News (Algolia API)")
    c.add_argument("--subreddits", nargs="*", default=[], help="Reddit (needs API credentials)")
    c.add_argument("--play", nargs="*", default=[], help="Google Play app ids (1-3 star reviews)")
    c.add_argument("--apple", nargs="*", default=[], help="Apple App Store numeric app ids (1-3 star reviews)")
    c.add_argument("--producthunt", nargs="*", default=[], help="Product Hunt topics (needs token)")
    c.add_argument("--per-query", type=int, default=50)
    c.add_argument("--domain", default="", help="unused here; kept for symmetry with extract")

    i = sub.add_parser("import", help="M2: import manual samples or offline datasets")
    i.add_argument("--file", required=True)
    i.add_argument("--format", choices=["generic", "amazon", "yelp"], default="generic")
    i.add_argument("--platform", default="", help="platform name for generic files, e.g. g2, trustpilot")
    i.add_argument("--limit", type=int)
    i.add_argument("--max-rating", type=int, default=3, help="skip rows rated above this (-1 keeps all)")

    e = sub.add_parser("extract", help="M2: screen + extract + quote check")
    e.add_argument("--domain", default="")
    e.add_argument("--limit", type=int)
    e.add_argument("--redo", action="store_true", help="reprocess all posts (after a prompt change)")

    sub.add_parser("cluster", help="M2: cluster accepted pain items and name clusters")
    sub.add_parser("score", help="M3: annotate signals, compute evidence scores, sensitivity")

    m = sub.add_parser("match", help="M4: founder fit")
    m.add_argument("--only-qualified", action="store_true", help="skip clusters flagged low_evidence")

    k = sub.add_parser("compete", help="M5: competitor scan for the selected ideas")
    k.add_argument("--top", type=int, default=3)

    a = sub.add_parser("validate", help="run extract -> cluster -> score -> idea-check -> match -> compete -> report")
    a.add_argument("--domain", default="")
    a.add_argument("--top", type=int, default=3)
    a.add_argument("--auto-collect", action="store_true",
                   help="fetch Hacker News / Google Play / App Store posts first when the database does not cover the idea")

    r = sub.add_parser("report", help="write outputs/report.md")
    r.add_argument("--json", action="store_true", help="also write outputs/report.json")
    sub.add_parser("stats", help="funnel, traceability and token usage")

    t = sub.add_parser("trend", help="M3 auxiliary: Google Trends for a short keyword (optional group)")
    t.add_argument("--keyword", required=True)
    t.add_argument("--geo", default="SG")

    v2 = sub.add_parser("eval-m2", help="P/R/F1 of is_pain_point against labels CSV (item_id,is_pain_point)")
    v2.add_argument("--labels", required=True)
    lc = sub.add_parser("live-check", help="one real request per data source / model (run locally, not offline)")
    lc.add_argument("--full", action="store_true", help="also validate a sample idea end to end (uses tokens)")
    v3 = sub.add_parser("eval-m3", help="Spearman/Kendall vs human ranking CSV (cluster_id,human_rank)")
    v3.add_argument("--ranking", required=True)
    ev = sub.add_parser("eval", help="whole-system evaluation vs a plain-LLM baseline (eval/ideas.json)")
    ev.add_argument("--ideas", default="eval/ideas.json")
    ev.add_argument("--out", default="outputs/eval/latest", help="run folder; a finished idea is skipped (resume)")
    ev.add_argument("--only", nargs="*", help="idea ids to run")
    ev.add_argument("--no-baseline", action="store_true")
    ev.add_argument("--summary-only", action="store_true", help="rebuild summary/failures/labels from saved runs")
    ev.add_argument("--recheck", action="store_true", help="check all quote / price links again (no model calls)")
    ev.add_argument("--m11-only", action="store_true",
                    help="run only M11 again on the saved reports (before/after an M11 change)")
    return ap


def main() -> None:
    args = build_parser().parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    for noisy in ("httpx", "httpx2", "openai", "primp", "huggingface_hub"):   # one line per HTTP call is noise
        logging.getLogger(noisy).setLevel(logging.WARNING)
    s = Settings.from_env()
    db = Database(s.db_path)
    llm, emb = LLM(s, db), Embedder(s, db)
    show = lambda x: print(json.dumps(x, indent=2, ensure_ascii=False))  # noqa: E731

    if args.cmd == "live-check":
        from sv.live_check import main as live_check
        raise SystemExit(live_check(s, full=args.full))
    if args.cmd == "eval":
        from pathlib import Path
        from sv.eval_run import label_scores, rerun_m11, run_eval
        if args.m11_only:
            print(rerun_m11(args.ideas, args.out))
            return
        res = run_eval(s, args.ideas, args.out, only=args.only, baseline=not args.no_baseline,
                       summary_only=args.summary_only, recheck=args.recheck)
        print(Path(args.out, "summary.md").read_text(encoding="utf-8") if res["rows"] else "no finished ideas yet")
        print(f"{len(res['failures'])} failure candidates -> {args.out}/failures.md")
        labels = label_scores(Path(args.out))
        if labels:
            print("human relevance labels (precision of listed pains):", labels)
        return
    if args.cmd == "profile":
        from sv.m1_profile import FIELDS, load_profile, parse_value, run_interview, update_profile
        if args.show:
            show({k: v for k, v in load_profile(db)[0].items() if k != "transcript"})
        elif args.set:
            changes = {}
            for kv in args.set:
                k, _, v = kv.partition("=")
                if k not in FIELDS:
                    raise SystemExit(f"unknown field {k!r}; valid: {', '.join(FIELDS)}")
                changes[k] = parse_value(k, v)
            show({k: v for k, v in update_profile(db, emb, changes).items() if k != "transcript"})
        else:
            show(run_interview(llm, emb, db, s, first_answer=args.text))
    elif args.cmd == "idea":
        from sv.m1_idea import list_ideas
        from sv.pipeline import set_idea
        if args.list:
            show(list_ideas(db))
        else:
            show(set_idea(db, llm, text=args.text, target_customer=args.customer,
                          problem=args.problem, solution=args.solution))
    elif args.cmd == "document":
        from pathlib import Path
        from sv.pipeline import apply_document
        f = Path(args.file)
        show(apply_document(llm, emb, db, f.name, f.read_bytes()))
    elif args.cmd == "idea-check":
        from sv.m1_idea import idea_check
        show(idea_check(emb, db, s, llm))
    elif args.cmd == "validate":
        from sv.pipeline import validate
        show(validate(llm, emb, db, s, args.domain, args.top, auto_collect=args.auto_collect))
    elif args.cmd == "collect":
        from sv import m2_collect as col
        jobs = []
        if args.hn:
            jobs.append(("hackernews", ", ".join(args.queries), lambda: col.collect_hn(s, args.queries, args.per_query)))
        if args.subreddits:
            jobs.append(("reddit", ", ".join(args.subreddits),
                         lambda: col.collect_reddit(s, args.queries, args.subreddits, args.per_query)))
        if args.play:
            jobs.append(("googleplay", ", ".join(args.play), lambda: col.collect_play(s, args.play)))
        if args.apple:
            jobs.append(("appstore", ", ".join(args.apple), lambda: col.collect_apple(s, args.apple)))
        if args.producthunt:
            jobs.append(("producthunt", ", ".join(args.producthunt),
                         lambda: col.collect_producthunt(s, args.producthunt)))
        posts = []
        for source, target, job in jobs:
            col.FAILURES.clear()
            try:
                got = job()
                err = "; ".join(f"{f['target']}: {f['error']}" for f in col.FAILURES)
            except Exception as e:  # noqa: BLE001  (missing credentials, network ...)
                got, err = [], str(e)
            col.record_run(db, source, target, len(got), err)
            print(f"{source}: {len(got)} posts" + (f"  [failed: {err[:200]}]" if err else ""))
            posts += got
        print(f"fetched {len(posts)}, new rows: {col.save_posts(db, posts)}")
    elif args.cmd == "import":
        from sv import m2_collect as col
        posts = col.import_file(s, args.file, args.format, args.platform, args.limit,
                                None if args.max_rating < 0 else args.max_rating)
        print(f"read {len(posts)}, new rows: {col.save_posts(db, posts)}")
    elif args.cmd == "extract":
        from sv.m2_extract import run_extraction
        show(run_extraction(llm, db, s, args.domain, args.limit, redo=args.redo))
    elif args.cmd == "cluster":
        from sv.m2_cluster import run_clustering
        show(run_clustering(llm, emb, db, s))
    elif args.cmd == "score":
        from sv.m3_score import classify_subjects, load_scores, run_annotation, run_scoring
        show(run_annotation(llm, db, s))
        run_scoring(db, s)
        show(classify_subjects(llm, db))
        for r in load_scores(db)[:10]:
            print(f"#{r['rank']:>2} {r['evidence_score']:>6} authors={r['n_authors']:<3} {r.get('subject', '-'):<7} "
                  f"top5-stable={r['top_k_stability']:.0%} flags={r['flags']} | {r['canonical_pain'][:70]}")
    elif args.cmd == "match":
        from sv.m4_fit import run_fit
        for r in run_fit(llm, emb, db, s, args.only_qualified):
            mark = "*" if r["selected"] else " "
            print(f"{mark}#{r['rank']} combined={r['combined']} evidence={r['evidence_score']} "
                  f"fit={r['fit_score']} | {r['canonical_pain'][:70]}")
    elif args.cmd == "compete":
        from sv.m5_competitors import run_competitors
        for r in run_competitors(llm, db, s, args.top):
            print(f"{r['cluster_id']}: {r['coverage']} direct={r['n_direct']} "
                  f"substitutes={r['n_substitutes']} gaps={len(r['gaps'])}")
    elif args.cmd == "report":
        from sv.report import build_report
        print("wrote", build_report(db))
        if args.json:
            from pathlib import Path
            from sv.pipeline import report_json
            Path("outputs/report.json").write_text(json.dumps(report_json(db), indent=2, ensure_ascii=False),
                                                   encoding="utf-8")
            print("wrote outputs/report.json")
    elif args.cmd == "stats":
        from sv.report import traceability
        show(traceability(db))
        show(db.query("SELECT purpose, COUNT(*) calls, SUM(cache_hit) cache_hits, SUM(1-ok) failed, "
                      "SUM(prompt_tokens) prompt_tokens, SUM(completion_tokens) completion_tokens "
                      "FROM llm_usage GROUP BY purpose ORDER BY purpose"))
    elif args.cmd == "trend":
        from sv.m3_score import trend_check
        show(trend_check(args.keyword, args.geo))
    elif args.cmd == "eval-m2":
        from sv.evaluate import eval_m2
        show(eval_m2(db, args.labels))
    elif args.cmd == "eval-m3":
        from sv.evaluate import eval_m3
        show(eval_m3(db, args.ranking))


if __name__ == "__main__":
    main()
