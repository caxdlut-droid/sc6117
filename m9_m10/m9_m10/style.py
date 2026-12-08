"""Pick a shared visual direction from the confirmed idea and its evidence."""
import re


# Stable template choices, based on report features rather than model-provided CSS.

STYLES = {
    "studio": ("Studio", "Editorial, concrete, and approachable", "", "#4238a5", "#e7e1ff", "#fbf9ff"),
    "operations": ("Operations", "Precise, structured, and outcome-led",
                   "workflow|dashboard|automation|compliance|inventory|saas|business|enterprise|工作流|企业|管理",
                   "#12554b", "#c6f0df", "#f3fbf7"),
    "community": ("Community", "Warm and plainspoken, with relatable everyday examples",
                  "flatmate|roommate|student|family|campus|community|pet|creator|学生|合租|家庭|社区|宠物",
                  "#913816", "#ffdac7", "#fff8f2"),
    "field": ("Field", "Practical and confident, with emphasis on how it works in context",
              "logistics|construction|delivery|warehouse|outdoor|fleet|manufactur|物流|仓库|施工|户外",
              "#224c81", "#d6e7fc", "#f3f8ff"),
}


def choose_style(report: dict, idea: dict | None = None) -> tuple[str, str, str]:
    idea = idea or report.get("idea") or {}
    profile = report.get("profile") or {}
    idea_text = " ".join(str(idea.get(key) or "") for key in ("target_customer", "problem", "solution"))
    pains = report.get("pains") or []
    evidence = []
    for pain in pains:
        fit = pain.get("fit") or {}
        score = pain.get("score") or {}
        scan = pain.get("competitor_scan") or {}
        evidence.extend((fit.get("canonical_pain"), (fit.get("mvp_proposal") or {}).get("form_factor")))
        evidence.extend(item.get("quote") for item in (score.get("evidence") or [])[:3])
        evidence.extend(row.get("category") for row in ((scan.get("matrix") or {}).get("rows") or [])[:5])
    report_text = " ".join(str(item) for item in evidence if item)
    profile_text = str(profile.get("profile_text") or "")
    signals = {}
    for key, (_, _, pattern, *_) in STYLES.items():
        if pattern:
            primary = set(re.findall(pattern, idea_text.lower()))
            supporting = set(re.findall(pattern, report_text.lower())) - primary
            founder = set(re.findall(pattern, profile_text.lower())) - primary - supporting
            signals[key] = (len(primary) * 5 + len(supporting) * 2 + bool(founder),
                            sorted(primary | supporting))
    key = max(signals, key=lambda name: signals[name][0])
    score, matched = signals[key]
    if score < 2:
        return "studio", STYLES["studio"][1], "General product brief"
    return key, STYLES[key][1], ", ".join(matched[:5])


def style_css(report: dict) -> str:
    key, _, _ = choose_style(report)
    _, _, _, accent, tint, bg = STYLES[key]
    typeface = "Georgia, serif" if key in {"community", "studio"} else "system-ui, sans-serif"
    silhouette = {"studio": "34px", "operations": "12px", "community": "42px", "field": "4px"}
    return (f":root{{--accent:{accent};--tint:{tint};--bg:{bg};--fg:#161c21;"
            f"--muted:#45525b;--card:#fff;--line:#b9c3c9;--warn:#844600;"
            f"--display:{typeface};--surface-radius:{silhouette[key]};--button-ink:#fff}}"
            f"@media(prefers-color-scheme:dark){{:root{{--accent:{tint};--tint:{accent};"
            "--bg:#12171c;--fg:#f2f4f6;--muted:#d2dbe4;--card:#222c35;--line:#596774;"
            "--warn:#ffcf95;--button-ink:#161c21;color-scheme:dark}}")
