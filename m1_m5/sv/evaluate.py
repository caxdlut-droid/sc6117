"""Evaluation helpers from workflow section 5 (M2/M3 internal evaluation).

M2: precision / recall / F1 of is_pain_point against a hand-labelled CSV
    (columns: item_id, is_pain_point [0/1]).
M3: Spearman / Kendall correlation between a human ranking and the system ranking
    (CSV columns: cluster_id, human_rank)."""
from __future__ import annotations

import csv
import json

from .db import Database


def _truthy(v) -> bool:
    return str(v).strip().lower() in {"1", "true", "yes", "y"}


def eval_m2(db: Database, labels_csv: str) -> dict:
    with open(labels_csv, newline="", encoding="utf-8") as fh:
        gold = {r["item_id"]: _truthy(r["is_pain_point"]) for r in csv.DictReader(fh)}
    rows = {r["item_id"]: r for r in db.query("SELECT item_id, status, is_pain_point FROM pain_items")}
    tp = fp = fn = tn = 0
    missing = []
    for iid, y in gold.items():
        if iid not in rows:
            missing.append(iid)
            continue
        # The system says "pain point" only if it survived screening and extraction.
        pred = rows[iid]["status"] in {"accepted", "quote_not_in_source"} and bool(rows[iid]["is_pain_point"])
        tp += pred and y
        fp += pred and not y
        fn += (not pred) and y
        tn += (not pred) and not y
    p = tp / (tp + fp) if tp + fp else None
    r = tp / (tp + fn) if tp + fn else None
    f1 = 2 * p * r / (p + r) if p and r else None
    return {"n": tp + fp + fn + tn, "tp": tp, "fp": fp, "fn": fn, "tn": tn,
            "precision": p, "recall": r, "f1": f1, "not_processed": missing}


def eval_m3(db: Database, human_csv: str) -> dict:
    from scipy.stats import kendalltau, spearmanr
    with open(human_csv, newline="", encoding="utf-8") as fh:
        human = {r["cluster_id"]: float(r["human_rank"]) for r in csv.DictReader(fh)}
    system = {r["cluster_id"]: json.loads(r["data"])["rank"]
              for r in db.query("SELECT cluster_id, data FROM scores")}
    common = sorted(set(human) & set(system))
    if len(common) < 3:
        return {"n": len(common), "error": "need at least 3 clusters ranked by both"}
    h = [human[c] for c in common]
    s = [system[c] for c in common]
    rho, p_rho = spearmanr(h, s)
    tau, p_tau = kendalltau(h, s)
    return {"n": len(common), "spearman": round(float(rho), 4), "spearman_p": round(float(p_rho), 4),
            "kendall": round(float(tau), 4), "kendall_p": round(float(p_tau), 4),
            "missing_in_system": sorted(set(human) - set(system))}
