"""Presentation material taken verbatim or calculated directly from report fields."""
from .common import competitor_rows
from .drafts import _chinese


def pitch_support(idea: dict, report: dict) -> dict[str, list[dict]]:
    zh = _chinese(idea)

    def point(text, ref=None, assumption=False):
        return {"text": text[:240], "evidence_ids": [ref] if ref else [], "is_assumption": assumption}

    out = {key: [] for key in ("problem", "solution", "customer", "competition", "founder_fit", "next_steps")}
    pains = [p for p in report.get("pains") or [] if (p.get("fit") or {}).get("cluster_id")]
    # Use the strongest cluster that explicitly matches the idea when one is available.
    pain = next((p for p in pains if p["fit"].get("matches_idea") or
                 p["fit"].get("idea_relation") == "same_problem"), pains[0] if pains else {})
    fit, score = pain.get("fit") or {}, pain.get("score") or {}
    cid = fit.get("cluster_id")
    if cid is not None:
        authors, total = score.get("n_authors"), score.get("total_authors")
        if authors is not None:
            count = f"{authors} / {total}" if total else str(authors)
            platforms = score.get("n_platforms")
            if zh:
                sample = f"报告样本中涉及该痛点的独立反馈者：{count} 人"
                if platforms is not None:
                    sample += f"，涉及 {platforms} 个平台"
            else:
                sample = f"Report sample: {count} independent authors linked to this pain"
                if platforms is not None:
                    sample += f" across {platforms} platforms"
            out["problem"].append(point(sample, cid))
        for entry in (score.get("evidence") or [])[:2]:
            if entry.get("item_id") and entry.get("quote"):
                out["problem"].append(point(f'“{entry["quote"][:205]}”', entry["item_id"]))
                break
        counter = pain.get("counter_evidence") or []
        if counter:
            out["problem"].append(point(counter[0], cid))
        mvp = (fit.get("mvp_proposal") or {}).get("description")
        if mvp and (fit.get("matches_idea") or fit.get("idea_relation") == "same_problem"):
            label = "M4 提出的 MVP 假设：" if zh else "M4 MVP hypothesis: "
            out["solution"].append(point(label + mvp, cid, True))
        payment = score.get("payment_breakdown") or {}
        if payment:
            paid, willing, none = (payment.get(key, 0) for key in ("already_paying", "stated_wtp", "none"))
            label = (f"该痛点样本的付费信号：{paid} 人已付费，{willing} 人表示愿付，{none} 人没有付费信号。"
                     if zh else
                     f"Payment signals in this pain sample: {paid} already paying, {willing} stated willingness, "
                     f"{none} with no payment signal.")
            out["customer"].append(point(label, cid))
        out["competition"].extend(point(summary, ref) for ref, _, summary in list(competitor_rows(pain))[:3])
        hours, available = fit.get("estimated_build_hours"), fit.get("available_hours")
        if hours is not None and available is not None:
            text = (f"M4 工时估计：需投入 {hours} 小时，可投入 {available} 小时。" if zh else
                    f"M4 build estimate: {hours} hours needed versus {available} hours available.")
            out["founder_fit"].append(point(text, cid, True))
        dimensions = ", ".join(f"{name} {data['score']}/4" for name, data in (fit.get("dimensions") or {}).items()
                               if data.get("score") is not None)
        if dimensions:
            label = "M4 匹配度评估：" if zh else "M4 fit assessment: "
            out["founder_fit"].append(point(label + dimensions, cid, True))
        if fit.get("missing"):
            label = "待补能力：" if zh else "Build gaps to address: "
            out["founder_fit"].append(point(label + "; ".join(fit["missing"]), cid))
    out["next_steps"] = [
        point("用同一个真实任务观察目标用户如何操作原型。" if zh else
              "Observe target users trying the prototype on one real task.", assumption=True),
        point("记录完成率和是否愿意再次使用，再决定扩大试点还是改方案。" if zh else
              "Record task completion and willingness to return before deciding whether to expand the pilot.", assumption=True),
    ]
    return out
