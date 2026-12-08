"""Scores M11 v3, M11 v4 and the plain-LLM baseline against the team's blind labels.
Run from the repository root: python3 blind_labels/score.py  (needs openpyxl)."""
import json
from collections import Counter
from itertools import combinations
from pathlib import Path

import openpyxl

HERE = Path(__file__).resolve().parent
ZH = {"建议推进": "proceed", "建议转向": "pivot", "建议放弃": "drop"}
SCORE = {"drop": 0, "pivot": 1, "proceed": 2}
key = json.loads((HERE / "key_不要给标注人看.json").read_text("utf-8"))
wb = openpyxl.load_workbook(HERE / "评估想法盲标表_合并.xlsx", data_only=True)
HUMANS = ["A", "B", "C", "D", "E"]
labels = {a: {} for a in HUMANS + ["F"]}
for a in HUMANS + ["F"]:
    ws = wb[f"标注人 {a}" if a != "F" else "标注人 F（AI）"]
    for r in ws.iter_rows(min_row=2, values_only=True):
        if r[0]:
            labels[a][key[r[0]]] = ZH[r[4]]

# system outputs (eval v2 + holdout, converter 1.4; v4 = --m11-only on the same saved reports)
V3 = {"freelance_invoices": "drop", "flatmate_bills": "pivot", "cafe_forecast": "drop", "pill_box": "drop",
      "clinic_noshow": "drop", "pet_sitter": "drop", "flaky_ci": "drop", "deposit_disputes": "drop",
      "smart_juicer": "drop", "timezone_meetings": "drop", "tuition_admin": "pivot", "api_doc_drift": "drop",
      "surplus_food": "drop"}
V4 = {"freelance_invoices": "proceed", "flatmate_bills": "proceed", "cafe_forecast": "drop", "pill_box": "drop",
      "clinic_noshow": "pivot", "pet_sitter": "drop", "flaky_ci": "proceed", "deposit_disputes": "pivot",
      "smart_juicer": "drop", "timezone_meetings": "drop", "tuition_admin": "proceed", "api_doc_drift": "drop",
      "surplus_food": "drop"}
BASE = {"freelance_invoices": "proceed", "flatmate_bills": "proceed", "cafe_forecast": "proceed",
        "pill_box": "proceed", "clinic_noshow": "proceed", "pet_sitter": "proceed", "flaky_ci": "pivot",
        "deposit_disputes": "proceed", "smart_juicer": "pivot", "timezone_meetings": "proceed",
        "tuition_admin": "proceed", "api_doc_drift": "pivot", "surplus_food": "proceed"}
SYSTEMS = {"M11 v3": V3, "M11 v4": V4, "Baseline (plain LLM)": BASE}
ideas = list(V3)


def votes(i, who=HUMANS):
    return Counter(labels[a][i] for a in who)


def majority(i, who=HUMANS):
    c = votes(i, who)
    top = max(c.values())
    return {v for v, n in c.items() if n == top}          # a tie gives several


def plausible(i):
    return {v for v, n in votes(i).items() if n >= 2}      # chosen by at least 2 of 5


def spearman(x, y):
    def rank(v):
        order = sorted(range(len(v)), key=lambda k: v[k])
        r = [0.0] * len(v)
        i = 0
        while i < len(v):
            j = i
            while j + 1 < len(v) and v[order[j + 1]] == v[order[i]]:
                j += 1
            for k in range(i, j + 1):
                r[order[k]] = (i + j) / 2 + 1
            i = j + 1
        return r
    rx, ry = rank(x), rank(y)
    mx, my = sum(rx) / len(rx), sum(ry) / len(ry)
    cov = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    vx = sum((a - mx) ** 2 for a in rx) ** .5
    vy = sum((b - my) ** 2 for b in ry) ** .5
    return cov / (vx * vy) if vx and vy else float("nan")


mean_score = [sum(SCORE[labels[a][i]] for a in HUMANS) / 5 for i in ideas]
res = {"per_idea": [], "systems": {}, "humans": {}}
for i in ideas:
    res["per_idea"].append({"idea": i, "votes": dict(votes(i)), "majority": sorted(majority(i)),
                            "plausible": sorted(plausible(i)), "mean_score": round(sum(SCORE[labels[a][i]] for a in HUMANS) / 5, 2),
                            "AI_F": labels["F"][i], "v3": V3[i], "v4": V4[i], "baseline": BASE[i]})

worth = [i for i in ideas if majority(i) & {"proceed", "pivot"} and "drop" not in majority(i)]
not_worth = [i for i in ideas if "drop" in majority(i) and not majority(i) & {"proceed", "pivot"}]


def stats(pred, exclude=None):
    pool = [a for a in HUMANS if a != exclude]
    maj = lambda i: majority(i, pool)  # noqa: E731
    return {
        "majority_match": sum(pred[i] in maj(i) for i in ideas),
        "plausible": sum(pred[i] in plausible(i) for i in ideas),
        "per_annotator": {a: sum(pred[i] == labels[a][i] for i in ideas) for a in HUMANS},
        "spearman_vs_mean": round(spearman([SCORE[pred[i]] for i in ideas], mean_score), 2),
        "not_drop_worth": (sum(pred[i] != "drop" for i in worth), len(worth)),
        "not_drop_not_worth": (sum(pred[i] != "drop" for i in not_worth), len(not_worth)),
        "dist": dict(Counter(pred.values())),
    }


for name, pred in list(SYSTEMS.items()) + [("AI annotator F", labels["F"])]:
    res["systems"][name] = stats(pred)
# each human against the majority of the other four (the human reference level)
for a in HUMANS:
    others = [b for b in HUMANS if b != a]
    res["humans"][a] = {"match_others_majority": sum(labels[a][i] in majority(i, others) for i in ideas),
                        "dist": dict(Counter(labels[a].values()))}
pairs = [sum(labels[a][i] == labels[b][i] for i in ideas) / len(ideas) for a, b in combinations(HUMANS, 2)]
res["pairwise_human_agreement"] = round(sum(pairs) / len(pairs), 2)
res["unanimous"] = sum(len(votes(i)) == 1 for i in ideas)
res["worth"], res["not_worth"] = worth, not_worth
print(json.dumps(res, indent=1, ensure_ascii=False))
(HERE / "scores.json").write_text(json.dumps(res, indent=1, ensure_ascii=False), "utf-8")


# references: trivial judges, and every judge scored the way humans are (against the other four's majority)
def loo(pred):
    """Mean over the five annotators of matches with the majority of the other four (ties count)."""
    return round(sum(sum(pred[i] in majority(i, [b for b in HUMANS if b != a]) for i in ideas)
                     for a in HUMANS) / 5, 1)


refs = {"always drop": {i: "drop" for i in ideas}, "always proceed": {i: "proceed" for i in ideas},
        "always pivot": {i: "pivot" for i in ideas}}
extra = {}
for name, pred in list(SYSTEMS.items()) + [("AI annotator F", labels["F"])] + list(refs.items()):
    extra[name] = {"majority_match": sum(pred[i] in majority(i) for i in ideas), "loo_vs_four": loo(pred)}
extra["humans (each vs other four)"] = {"loo_vs_four": round(sum(res["humans"][a]["match_others_majority"]
                                                                  for a in HUMANS) / 5, 1)}
print(json.dumps(extra, indent=1, ensure_ascii=False))
res["references"] = extra
(HERE / "scores.json").write_text(json.dumps(res, indent=1, ensure_ascii=False), "utf-8")
