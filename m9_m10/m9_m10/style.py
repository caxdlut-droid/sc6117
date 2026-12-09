"""Pick a shared visual direction from the confirmed idea and its evidence."""
import re


# Stable template choices, based on report features rather than model-provided CSS.

STYLES = {
    "studio": ("Studio", "Editorial, concrete, and approachable", "checklist|handover|condition report|timestamp|portfolio|阅读|清单|交接|留档", "#4238a5", "#e7e1ff", "#fbf9ff"),
    "operations": ("Operations", "Precise, structured, and outcome-led",
                   "workflow|dashboard|automation|compliance|inventory|saas|business|enterprise|forecast|point.of.sale|工作流|企业|管理|备货|预测",
                   "#12554b", "#c6f0df", "#f3fbf7"),
    "community": ("Community", "Warm and plainspoken, with relatable everyday examples",
                  "flatmate|roommate|student|family|campus|community|pet|creator|neighbou?rhood|sitter|telegram|学生|合租|家庭|社区|宠物",
                  "#913816", "#ffdac7", "#fff8f2"),
    "field": ("Field", "Practical and confident, with emphasis on how it works in context",
              "logistics|construction|delivery|warehouse|outdoor|fleet|manufactur|物流|仓库|施工|户外",
              "#224c81", "#d6e7fc", "#f3f8ff"),
}


def choose_style(report: dict, idea: dict | None = None) -> tuple[str, str, str]:
    idea = idea or report.get("idea") or {}
    pains = report.get("pains") or []
    idea_check = report.get("idea_check") or {}
    nearest = idea_check.get("nearest") or []
    matched_ids = {row.get("cluster_id") for row in nearest if row.get("relation") == "same_problem"}
    relevant = [
        pain for pain in pains
        if (pain.get("fit") or {}).get("cluster_id") in matched_ids
        or (pain.get("fit") or {}).get("matches_idea")
        or (pain.get("fit") or {}).get("idea_relation") == "same_problem"
    ]
    # Integrate the highest-ranked relevant cluster rather than letting unrelated
    # evidence or generic competitor categories drown out the selected idea.
    candidates = relevant or [pain for pain in pains
                              if (pain.get("fit") or {}).get("idea_relation") in (None, "related")]
    pain = candidates[0] if candidates else {}
    fit, score = pain.get("fit") or {}, pain.get("score") or {}
    scan = pain.get("competitor_scan") or {}
    mvp = fit.get("mvp_proposal") or {}
    profile = report.get("profile") or {}
    gaps = scan.get("gaps") or []
    competitors = (scan.get("matrix") or {}).get("rows") or []
    sources = [
        ("M4 产品形态", 8, [mvp.get("form_factor"), mvp.get("description")]),
        ("M1 目标用户与方案", 5, [idea.get("target_customer"), idea.get("solution")]),
        ("M2 用户场景", 3, [idea.get("problem"), fit.get("canonical_pain"),
                          *(item.get("quote") for item in (score.get("evidence") or [])[:3])]),
        ("M3 证据相关性", 2, [row.get("canonical_pain") for row in nearest
                            if row.get("relation") == "same_problem"][:3]),
        ("M5 对标与差异", 2, [*(row.get("category") for row in competitors[:4]),
                            *(gap.get("gap") for gap in gaps[:3])]),
        ("M1 创始人背景", 1, [profile.get("profile_text")]),
    ]
    ranking = {}
    for key, (_, _, pattern, *_) in STYLES.items():
        weight = 0
        reasons = []
        for label, priority, parts in sources:
            text = " ".join(str(part or "").lower().replace("_", " ") for part in parts)
            matches = sorted(set(re.findall(pattern, text)))
            if matches:
                # Cap each input's influence, even when it repeats many closely related terms.
                weight += priority * min(len(matches), 2)
                reasons.append(f"{label} · {', '.join(matches[:2])}")
        ranking[key] = (weight, reasons)
    key = max(ranking, key=lambda name: ranking[name][0])
    weight, reasons = ranking[key]
    if weight < 2:
        return "studio", STYLES["studio"][1], "报告未给出明确的产品形态或使用场景"
    return key, STYLES[key][1], " / ".join(reasons[:3])


LANDING_DIRECTIONS = {
    "operations": "Workflow board: describe the inputs, the processing step, and the actionable output when supported.",
    "community": "Service-oriented page: use concrete user situations and describe what happens before or after requesting the service.",
    "studio": "Editorial guide: use a precise headline, evidence-led copy, and a concise description of the artifact or outcome.",
    "field": "Task-oriented page: describe what happens in the real operating context and what an operator can do next.",
}


LANDING_ART_DIRECTION = {
    "operations": ("Segoe UI / Aptos", "Segoe UI, Aptos, Arial, Microsoft YaHei, sans-serif",
                   "Segoe UI, Arial, Microsoft YaHei, sans-serif", "工作现场编辑摄影"),
    "community": ("Trebuchet MS / Verdana", "Trebuchet MS, Verdana, Microsoft YaHei, sans-serif",
                  "Verdana, Microsoft YaHei, sans-serif", "生活场景摄影"),
    "studio": ("Georgia / Cambria", "Georgia, Cambria, Songti SC, SimSun, serif",
               "Cambria, Georgia, Songti SC, SimSun, serif", "静物或空间编辑摄影"),
    "field": ("Arial Narrow / Bahnschrift", "Arial Narrow, Bahnschrift, Arial, Microsoft YaHei, sans-serif",
              "Bahnschrift, Arial, Microsoft YaHei, sans-serif", "现场纪实摄影"),
}

# Background, surface, ink, secondary ink, accent, tint, border, warning, CTA ink.
LANDING_PALETTES = {
    "operations": ("#081917", "#102923", "#effcf8", "#b6d9cf", "#65f1b0", "#163c31", "#366052", "#ffce89", "#09241b"),
    "community": ("#fff8f5", "#ffffff", "#301b29", "#675060", "#8b3157", "#f8d7ce", "#d9aab6", "#914609", "#ffffff"),
    "studio": ("#f4f6ff", "#ffffff", "#18203e", "#4e567b", "#434db4", "#dfe5ff", "#aeb9e4", "#844600", "#ffffff"),
    "field": ("#091724", "#102438", "#f1f8ff", "#bbd1e8", "#75d8ff", "#133753", "#476785", "#ffcf80", "#102438"),
    "developer": ("#101124", "#1b1b34", "#f6f3ff", "#cec8e5", "#c5a8ff", "#322452", "#625287", "#ffcb83", "#21113a"),
}


def landing_palette(report: dict, theme: str) -> str:
    idea = report.get("idea") or {}
    context = " ".join(str(idea.get(key) or "") for key in ("target_customer", "problem", "solution"))
    if re.search(r"\b(?:CI pipelines?|flaky tests?|debugging|continuous integration|developer tools?)\b|持续集成|测试流水线",
                 context, re.IGNORECASE):
        return "developer"
    return theme


def style_css(report: dict, *, landing: bool = False) -> str:
    key, _, _ = choose_style(report)
    _, _, _, accent, tint, bg = STYLES[key]
    typeface = "Georgia, serif" if key in {"community", "studio"} else "system-ui, sans-serif"
    body_type = "system-ui, sans-serif"
    silhouette = {"studio": "34px", "operations": "12px", "community": "42px", "field": "4px"}
    if landing:
        _, typeface, body_type, _ = LANDING_ART_DIRECTION[key]
        palette = landing_palette(report, key)
        bg, card, fg, muted, accent, tint, line, warn, button_ink = LANDING_PALETTES[palette]
        dark = palette in {"operations", "field", "developer"}
        return (f":root{{--accent:{accent};--tint:{tint};--bg:{bg};--fg:{fg};--muted:{muted};--card:{card};"
                f"--line:{line};--warn:{warn};--display:{typeface};--body-type:{body_type};"
                f"--surface-radius:{silhouette[key]};--button-ink:{button_ink};"
                f"color-scheme:{'dark' if dark else 'light'}}}")
    return (f":root{{--accent:{accent};--tint:{tint};--bg:{bg};--fg:#161c21;"
            f"--muted:#45525b;--card:#fff;--line:#b9c3c9;--warn:#844600;"
            f"--display:{typeface};--body-type:{body_type};--surface-radius:{silhouette[key]};--button-ink:#fff}}"
            f"@media(prefers-color-scheme:dark){{:root{{--accent:{tint};--tint:{accent};"
            "--bg:#12171c;--fg:#f2f4f6;--muted:#d2dbe4;--card:#222c35;--line:#596774;"
            "--warn:#ffcf95;--button-ink:#161c21;color-scheme:dark}}")
