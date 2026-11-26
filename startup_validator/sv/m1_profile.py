"""M1 Founder profile: structured extraction + follow-ups when the profile is thin."""
from __future__ import annotations

import json
from typing import Callable

from .db import Database
from .llm import LLM
from .prompts import M1_SYSTEM
from .schemas import ProfileExtraction

OPENING = ("Tell me about yourself as a founder: your interests, concrete skills, "
           "budget (SGD), hours per week you can commit, who you can reach "
           "(network/communities), and where you are based.")


def profile_text(p: dict) -> str:
    """Flat text of the profile; used for embeddings and for verifying M4 citations."""
    parts = [f"Interests: {', '.join(p.get('interests', []))}",
             f"Skills: {', '.join(p.get('skills', []))}",
             f"Budget (SGD): {p.get('budget_sgd')}",
             f"Hours per week: {p.get('hours_per_week')}",
             f"Network: {', '.join(p.get('network', []))}",
             f"Location: {p.get('location')}"]
    return "\n".join(parts)


def missing_questions(p: dict) -> list[str]:
    """Deterministic checks, so thin profiles are always caught even if the LLM misses them."""
    qs = []
    if not p.get("interests"):
        qs.append("Which problem areas or industries interest you most?")
    if not p.get("skills"):
        qs.append("What can you build or do well? Please name specific tools and your level.")
    if p.get("budget_sgd") is None:
        qs.append("How much money (SGD) could you spend on this over the next 3 months?")
    if p.get("hours_per_week") is None:
        qs.append("How many hours per week can you realistically commit?")
    if not p.get("network"):
        qs.append("Which groups or communities could you reach to find first users?")
    return qs


def extract(llm: LLM, transcript: str) -> ProfileExtraction:
    return llm.parse(ProfileExtraction, M1_SYSTEM, f"Transcript:\n{transcript}")


def run_interview(llm: LLM, db: Database, ask: Callable[[str], str] = input,
                  say: Callable[[str], None] = print, max_rounds: int = 3) -> dict:
    transcript = [f"Q: {OPENING}", f"A: {ask(OPENING + '\n> ')}"]
    prof = extract(llm, "\n".join(transcript))
    for _ in range(max_rounds):
        d = prof.model_dump()
        qs = list(dict.fromkeys(missing_questions(d) + prof.follow_up_questions))[:3]
        if not qs:
            break
        for q in qs:
            transcript += [f"Q: {q}", f"A: {ask(q + '\n> ')}"]
        prof = extract(llm, "\n".join(transcript))
    data = prof.model_dump()
    data["transcript"] = transcript
    data["complete"] = not missing_questions(data)
    db.put_json("profile", "id", 1, data)
    say("Profile saved." if data["complete"] else "Profile saved (still has gaps).")
    return data


def load_profile(db: Database) -> dict:
    rows = db.query("SELECT data FROM profile WHERE id=1")
    if not rows:
        raise SystemExit("No founder profile yet. Run: python run.py profile")
    return json.loads(rows[0]["data"])
