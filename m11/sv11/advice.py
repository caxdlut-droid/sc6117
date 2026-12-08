"""M11 advice: M1-M5 report -> converted case -> prompt (frozen v3, or v4 / v5 with
M11_PROMPT=m11_v4 / m11_v5) x N runs -> majority verdict.

Per run, exactly as in the development evaluation (M11_English_v3_evaluated, m11/run.py):
  model call -> G4-G5 validation (verdict, confidence, known evidence ids, pivot fields)
  -> on failure one retry that lists the problems -> G1-G3 confidence gates (verdict never changed).
Across runs (the evaluated verdict was the majority of three calls):
  * invalid runs do not vote;
  * the verdict is the majority; the returned reasons come from the first valid run with it;
  * service rule (not part of the evaluated prompt): if not all valid runs agree, confidence is
    capped at medium; with no majority it is low and the first valid run is returned."""
from __future__ import annotations

import hashlib
import json
from collections import Counter
from datetime import datetime, timezone

from . import convert, prompts, prompts_v4, prompts_v5, rules
from .config import Settings
from .llm import LLM

SYSTEMS = {prompts.PROMPT_VERSION: prompts.M11_V3_SYSTEM, prompts_v4.PROMPT_VERSION: prompts_v4.M11_V4_SYSTEM,
           prompts_v5.PROMPT_VERSION: prompts_v5.M11_V5_SYSTEM}
RETRY_OFFSET = 1000   # cache slot of a validation retry, so it never collides with a first call


class AdviceError(Exception):
    """No valid run, or nothing in the report to judge."""


def system_prompt(version: str) -> str:
    if version not in SYSTEMS:
        raise ValueError(f"unknown M11 prompt version {version!r} (choose {', '.join(SYSTEMS)})")
    return SYSTEMS[version]


def advice_id(report: dict, s: Settings) -> str:
    """Same report + same prompt, converter, model and run count -> same advice."""
    blob = json.dumps([report, s.prompt_version, convert.CONVERTER_VERSION, s.model, s.temperature,
                       s.runs, s.max_pains, s.quotes_per_pain, s.gaps_per_pain], sort_keys=True, ensure_ascii=False)
    return "adv_" + hashlib.sha256(blob.encode()).hexdigest()[:16]


def build_case(report: dict, s: Settings, case_id: str = "report") -> dict:
    case = convert.report_to_case(report, case_id, max_pains=s.max_pains, quotes_per_pain=s.quotes_per_pain,
                                  gaps_per_pain=s.gaps_per_pain)
    if not case["evidence"]:
        raise AdviceError("the report has no pains, quotes or competitors to judge")
    return case


def run_once(llm: LLM, case: dict, run: int, instruction: str = prompts.M11_V3_SYSTEM) -> dict:
    f = rules.features(case)
    user = prompts.render_case(case)
    out, usage = llm.call(instruction, user, prompts.M11_SCHEMA, run=run)
    errs = rules.validate(out, f)
    retried = False
    if errs:  # one retry, telling the model exactly what was wrong (same text as the evaluation)
        retried = True
        fix = user + "\n\nCorrect the following issues and return the full response again:\n- " + "\n- ".join(errs)
        out2, usage2 = llm.call(instruction, fix, prompts.M11_SCHEMA, run=run + RETRY_OFFSET)
        usage = {"prompt_tokens": usage["prompt_tokens"] + usage2["prompt_tokens"],
                 "completion_tokens": usage["completion_tokens"] + usage2["completion_tokens"],
                 "cache_hit": usage["cache_hit"] and usage2["cache_hit"]}
        out, errs = out2, rules.validate(out2, f)
    ok_fields = out.get("verdict") in rules.VERDICTS and out.get("confidence") in rules.CONFIDENCES
    final_conf, gate_notes = rules.apply_gates(out["verdict"], out["confidence"], f) if ok_fields else (None, [])
    return {"run": run, "verdict": out.get("verdict") if ok_fields else None,
            "raw_confidence": out.get("confidence") if ok_fields else None, "confidence": final_conf,
            "valid": not errs, "retried": retried, "errors": errs, "fabricated_ids": rules.fabricated_ids(out, f),
            "gate_notes": gate_notes, "prompt_tokens": usage["prompt_tokens"],
            "completion_tokens": usage["completion_tokens"], "cache_hit": usage["cache_hit"], "output": out}


def aggregate(runs: list[dict]) -> tuple[dict, dict, list[str]]:
    """Return (chosen run, agreement, service notes)."""
    valid = [r for r in runs if r["valid"]]
    if not valid:
        raise AdviceError("no run produced a valid answer: " + "; ".join(e for r in runs for e in r["errors"][:2]))
    votes = Counter(r["verdict"] for r in valid)
    (top, n_top), *rest = votes.most_common()
    has_majority = n_top > len(valid) / 2
    notes = []
    if has_majority:
        chosen = dict(next(r for r in valid if r["verdict"] == top))
        if n_top < len(valid):
            if chosen["confidence"] == "high":
                chosen["confidence"] = "medium"
            notes.append(f"{n_top} of {len(valid)} runs chose {top}; confidence capped at medium because the runs disagree.")
    else:
        chosen = dict(valid[0])
        chosen["confidence"] = "low"
        notes.append(f"No majority across {len(valid)} runs ({dict(votes)}); the first valid run is shown with low confidence.")
    if len(valid) < len(runs):
        notes.append(f"{len(runs) - len(valid)} run(s) were invalid after one retry and did not vote.")
    agreement = {"runs": len(valid), "majority": votes[chosen["verdict"]], "votes": dict(votes),
                 "has_majority": has_majority}
    return chosen, agreement, notes


def advise(llm: LLM, s: Settings, report: dict, report_id: str | None = None) -> dict:
    case = build_case(report, s, report_id or "report")
    instruction = system_prompt(s.prompt_version)
    runs = [run_once(llm, case, r, instruction) for r in range(s.runs)]
    chosen, agreement, notes = aggregate(runs)
    o = chosen["output"]
    return {
        "advice_id": advice_id(report, s), "report_id": report_id,
        "verdict": chosen["verdict"], "confidence": chosen["confidence"], "agreement": agreement,
        "reasons": o.get("reasons") or [], "counter_evidence": o.get("counter_evidence") or [],
        "pivot_target": o.get("pivot_target"), "pivot_evidence_ids": o.get("pivot_evidence_ids") or [],
        "key_gaps": o.get("key_gaps") or [], "next_steps": o.get("next_steps") or [],
        "gate_notes": chosen["gate_notes"], "service_notes": notes,
        "idea": case["idea"], "evidence": case["evidence"],
        "runs": [{k: v for k, v in r.items() if k != "output"} for r in runs],
        "meta": {"prompt_version": s.prompt_version, "converter_version": convert.CONVERTER_VERSION,
                 "model": s.model, "temperature": s.temperature, "runs_requested": s.runs,
                 "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                 "prompt_tokens": sum(r["prompt_tokens"] for r in runs),
                 "completion_tokens": sum(r["completion_tokens"] for r in runs),
                 "features": rules.features(case).as_dict()},
    }
