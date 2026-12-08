"""Conservative draft content for missing or unusable model output."""
import re

from .schemas import LandingContent, PitchContent

SLIDE_ORDER = ("problem", "solution", "customer", "competition", "founder_fit", "next_steps")


def _chinese(idea):
    return bool(re.search(r"[\u3400-\u9fff]", str(idea.get("problem", "")) + str(idea.get("solution", ""))))


def landing_draft(idea):
    zh = _chinese(idea)
    name = idea.get("name") or idea.get("title") or ("产品预览" if zh else "Product preview")
    solution = idea.get("solution") or ("方案待验证" if zh else "Solution to be validated")
    problem = idea.get("problem") or ("客户痛点待验证" if zh else "Customer problem to be validated")
    return LandingContent(
        product_name=name, headline=solution,
        subheadline=idea.get("target_customer") or ("目标客户待验证" if zh else "Target customer to be validated"),
        problem_points=[{"text": problem, "evidence_ids": []}],
        solution=solution, features=[],
        pricing={"text": "待验证" if zh else "To be tested", "is_assumption": True},
        cta_text="登记试用意愿" if zh else "Join the waitlist",
        signup_question="你会在什么情况下使用它？" if zh else "When would you use this?",
    ).model_dump()


def pitch_draft(idea):
    zh = _chinese(idea)
    titles = ("问题与证据", "拟议方案", "目标客户与机会", "竞品与差异", "创始人匹配", "下一步验证") if zh else (
        "Problem and evidence", "Proposed solution", "Customer and opportunity",
        "Alternatives and differentiation", "Founder fit", "Next validation step")
    pending = "待验证" if zh else "To be validated"
    text = (
        idea.get("problem") or pending, idea.get("solution") or pending,
        idea.get("target_customer") or pending, pending, pending,
        "访谈目标客户并记录试用意愿。" if zh else "Interview target customers and record their willingness to try it.",
    )
    return PitchContent(
        title=idea.get("name") or idea.get("title") or ("项目路演" if zh else "Startup pitch"),
        slides=[{"key": key, "title": title, "speaker_note": "",
                 "bullets": [{"text": point, "evidence_ids": [], "is_assumption": True}]}
                for key, title, point in zip(SLIDE_ORDER, titles, text)],
    ).model_dump()
