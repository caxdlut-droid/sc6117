"""Command line entry point: compulsory modules M1-M5 plus optional M9 (landing page)
and M10 (pitch).

Typical run:
  python run.py profile
  python run.py collect --domain "student budgeting" --queries "budgeting app" "track expenses" \
        --subreddits personalfinance singapore --hn --play com.example.app
  python run.py extract --domain "student budgeting"
  python run.py cluster && python run.py score
  python run.py match && python run.py compete && python run.py report
  python run.py landing --top 1 [--baseline]          # M9
  python run.py lp-log C003 --visits 12 --signups 4 --tier "Basic=3" --tier "Pro=1"
  python run.py pitch --top 1                         # M10
"""
from __future__ import annotations

import argparse
import json
import logging

from sv.config import Settings
from sv.db import Database
from sv.llm import LLM


def main() -> None:
    ap = argparse.ArgumentParser(description="Startup Validator (M1-M5, M9, M10)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("profile", help="M1: interactive founder interview")
    c = sub.add_parser("collect", help="M2: pull raw posts")
    c.add_argument("--domain", default="")
    c.add_argument("--queries", nargs="+", required=True)
    c.add_argument("--subreddits", nargs="*", default=[])
    c.add_argument("--hn", action="store_true")
    c.add_argument("--play", nargs="*", default=[], help="Play Store app ids to read 1-3 star reviews from")
    c.add_argument("--per-query", type=int, default=50)
    e = sub.add_parser("extract", help="M2: screen + extract + verify quotes")
    e.add_argument("--domain", default="")
    e.add_argument("--limit", type=int)
    sub.add_parser("cluster", help="M2: cluster accepted pain items")
    sub.add_parser("score", help="M3: annotate signals and compute evidence scores")
    m = sub.add_parser("match", help="M4: fit matching")
    m.add_argument("--require-qualified", action="store_true")
    k = sub.add_parser("compete", help="M5: competitor scan")
    k.add_argument("--top", type=int, default=3)
    sub.add_parser("report", help="write outputs/report.md")
    lp = sub.add_parser("landing", help="M9: generate landing page(s)")
    lp.add_argument("clusters", nargs="*", help="cluster ids (default: top fit results)")
    lp.add_argument("--top", type=int, default=1)
    lp.add_argument("--baseline", action="store_true", help="also write the no-evidence baseline page")
    lg = sub.add_parser("lp-log", help="M9: record landing page visits / sign-ups")
    lg.add_argument("cluster")
    lg.add_argument("--visits", type=int, required=True)
    lg.add_argument("--signups", type=int, required=True)
    lg.add_argument("--tier", action="append", default=[], help='price option counts, e.g. "Basic=3"')
    lg.add_argument("--variant", default="system", choices=["system", "baseline"])
    lg.add_argument("--notes", default="")
    pt = sub.add_parser("pitch", help="M10: one-pager + HTML deck")
    pt.add_argument("clusters", nargs="*", help="cluster ids (default: top fit results)")
    pt.add_argument("--top", type=int, default=1)
    sub.add_parser("stats", help="funnel counts for Evaluation.pdf")
    args = ap.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    s = Settings.from_env()
    db = Database(s.db_path)
    llm = LLM(s, db)

    if args.cmd == "profile":
        from sv.m1_profile import run_interview
        run_interview(llm, db)
    elif args.cmd == "collect":
        from sv import m2_collect as col
        posts = []
        if args.hn:
            posts += col.collect_hn(s, args.queries, args.per_query)
        if args.subreddits:
            posts += col.collect_reddit(s, args.queries, args.subreddits, args.per_query)
        if args.play:
            posts += col.collect_play(s, args.play)
        print(f"fetched {len(posts)}, new rows: {col.save_posts(db, posts)}")
    elif args.cmd == "extract":
        from sv.m2_extract import run_extraction
        print(run_extraction(llm, db, s, args.domain, args.limit))
    elif args.cmd == "cluster":
        from sv.m2_extract import run_clustering
        print("clusters:", run_clustering(llm, db, s))
    elif args.cmd == "score":
        from sv.m3_score import run_annotation, run_scoring
        print("annotated:", run_annotation(llm, db, s))
        for r in run_scoring(db, s)[:10]:
            print(f"#{r['rank']:>2} {r['evidence_score']:>5} authors={r['n_authors']:<3} "
                  f"top5={r['top_k_inclusion']:.0%} flags={r['flags']} | {r['canonical_pain'][:70]}")
    elif args.cmd == "match":
        from sv.m4_fit import run_fit
        for r in run_fit(llm, db, s, args.require_qualified):
            print(f"#{r['rank']} combined={r['combined']} fit={r['fit_score']} | {r['canonical_pain'][:70]}")
    elif args.cmd == "compete":
        from sv.m5_competitors import run_competitors
        for r in run_competitors(llm, db, s, args.top):
            print(f"{r['cluster_id']}: {r['coverage']} direct={r['n_direct']} gaps={len(r['gaps'])}")
    elif args.cmd == "report":
        from sv.report import build_report
        print("wrote", build_report(db))
    elif args.cmd == "landing":
        from sv import m9_landing as m9
        for cid in args.clusters or m9.top_ideas(db, args.top):
            for base in ([False, True] if args.baseline else [False]):
                r = m9.generate(llm, db, s, cid, baseline=base)
                a = r["audit"]
                print(f"{cid} [{r['variant']}] -> {r['path']} | claims={a['claims']} "
                      f"supported={a['supported']} dropped={a['dropped']}")
    elif args.cmd == "lp-log":
        from sv import m9_landing as m9
        tiers = {}
        for t in args.tier:
            k, _, v = t.rpartition("=")
            tiers[k.strip()] = int(v)
        print(json.dumps(m9.log_metrics(db, args.cluster, args.visits, args.signups, tiers,
                                        args.variant, args.notes), indent=2))
    elif args.cmd == "pitch":
        from sv import m10_pitch as m10
        from sv.m9_landing import top_ideas
        for cid in args.clusters or top_ideas(db, args.top):
            r = m10.generate(llm, db, s, cid)
            a = r["audit"]
            print(f"{cid} -> {r['deck']} , {r['onepager']} | claims={a['claims']} "
                  f"supported={a['supported']} dropped={a['dropped']}")
    elif args.cmd == "stats":
        print(json.dumps(db.query(
            "SELECT stage, accepted, quote_verified, excluded_reason, COUNT(*) n FROM pain_items "
            "GROUP BY 1,2,3,4 ORDER BY n DESC"), indent=2))


if __name__ == "__main__":
    main()
