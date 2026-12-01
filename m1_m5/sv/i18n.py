"""Language of follow-up questions: they follow the language of the founder's latest
input (an uploaded business plan or a chat message). Supported: English, Chinese."""
from __future__ import annotations

import re

_CJK = re.compile(r"[㐀-䶿一-鿿]")
_WORD = re.compile(r"[A-Za-z]+")

QUESTIONS_ZH = {
    "interests": "你最关注哪些领域或行业的问题？",
    "skills": "你能做什么、擅长什么？请写出具体的工具或编程语言以及熟练程度（例如“Python 两年，做过 REST API”）。",
    "budget_sgd": "接下来 3 个月你能为这件事投入多少钱（新元）？0 也可以。",
    "hours_per_week": "你每周实际能投入多少小时？",
    "network": "你能通过哪些群体、社区或人脉找到第一批用户？",
    "location": "你在哪里（城市 / 国家）？",
}
IDEA_QUESTIONS = {
    "en": {"target_customer": "Who exactly is the target customer?",
           "problem": "What problem do they have today, and how do they deal with it now?",
           "solution": "What would you build or offer to solve it?"},
    "zh": {"target_customer": "你的目标客户具体是谁？",
           "problem": "他们现在遇到什么问题？目前是怎么应对的？",
           "solution": "你打算做什么产品或服务来解决这个问题？"},
}
IDEA_PROMPT = {
    "en": ("Now describe your idea: who is the target customer, what problem do they have, "
           "and what would you build to solve it?"),
    "zh": "现在请描述你的想法：目标客户是谁？他们有什么问题？你打算做什么来解决？",
}
# Added to the LLM input so its own follow-up questions use the same language.
LLM_NOTE = {"en": "", "zh": "\n\nWrite follow_up_questions in Simplified Chinese."}


def detect_lang(text: str) -> str | None:
    """'zh' when Chinese characters clearly dominate (English tool names inside Chinese text
    are fine), 'en' when Latin words do, None when the text has neither (e.g. '300')."""
    cjk, words = len(_CJK.findall(text or "")), len(_WORD.findall(text or ""))
    if cjk >= 2 and cjk >= 2 * words:
        return "zh"
    if words:
        return "en"
    return "zh" if cjk else None
