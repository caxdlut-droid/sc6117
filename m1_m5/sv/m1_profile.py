"""M1 Founder Profile.
Workflow: LLM extracts fixed-schema fields -> detect missing or too-vague fields
(e.g. "I can code") -> follow up for 2-3 rounds -> output JSON profile + embedding.
Output: structured profile and a list of what is still missing."""
from __future__ import annotations

import json
import re
from typing import Callable

import numpy as np

from .config import Settings
from .db import Database
from .embed import Embedder
from .llm import LLM
from .prompts import M1_SYSTEM
from .schemas import ProfileExtraction

OPENING = ("Tell me about yourself as a founder: your interests, concrete skills, "
           "budget (SGD) you could spend, hours per week you can commit, who you can "
           "reach (network / communities), and where you are based.")

FIELDS = ("interests", "skills", "budget_sgd", "hours_per_week", "network", "location")

QUESTIONS = {
    "interests": "Which problem areas or industries interest you most?",
    "skills": "What can you build or do well? Name specific tools or languages and your level "
              "(e.g. 'Python, 2 years, built REST APIs').",
    "budget_sgd": "How much money (SGD) could you spend on this over the next 3 months? 0 is a valid answer.",
    "hours_per_week": "How many hours per week can you realistically commit?",
    "network": "Which groups, communities or contacts could you reach to find your first users?",
    "location": "Where are you based (city / country)?",
}

# A skill entry like "coding" or "I can code" tells M4 nothing about what can be built.
_VAGUE_SKILL = re.compile(
    r"^\s*(i\s+(can|know|do)\s+)?(some\s+)?(code|coding|program(ming)?|tech(nical)?|it|computer|"
    r"design|marketing|business|sales|software|stuff)\s*\.?\s*$", re.I)


def is_vague_skill(skill: str) -> bool:
    return bool(_VAGUE_SKILL.match(skill or ""))


def missing_fields(p: dict) -> list[str]:
    """Deterministic checks, so thin profiles are always caught even if the LLM misses them.
    The LLM's own vague_fields are merged in (only known field names are accepted)."""
    miss = []
    if not p.get("interests"):
        miss.append("interests")
    skills = p.get("skills") or []
    if not skills or all(is_vague_skill(x) for x in skills):
        miss.append("skills")
    for f in ("budget_sgd", "hours_per_week", "location"):
        if p.get(f) is None or p.get(f) == "":
            miss.append(f)
    if not p.get("network"):
        miss.append("network")
    for f in p.get("vague_fields") or []:
        f = str(f).strip()
        if f in FIELDS and f not in miss:
            miss.append(f)
    return [f for f in FIELDS if f in miss]


def next_questions(p: dict, limit: int = 3, lang: str = "en") -> list[str]:
    """Rule-based questions for missing fields first, then the LLM's own follow-ups.
    lang 'zh' uses the Chinese templates (sv/i18n.py)."""
    from .i18n import QUESTIONS_ZH
    templates = QUESTIONS_ZH if lang == "zh" else QUESTIONS
    qs = [templates[f] for f in missing_fields(p)]
    if qs:
        qs += [q for q in p.get("follow_up_questions") or [] if q.strip()]
    return list(dict.fromkeys(qs))[:limit]


def profile_text(p: dict) -> str:
    """Flat text of the profile: embedded for M4 and used to verify M4 citations."""
    def fmt(v):
        if v is None or v == []:
            return "unknown"
        return ", ".join(map(str, v)) if isinstance(v, list) else str(v)
    return "\n".join([f"Interests: {fmt(p.get('interests'))}",
                      f"Skills: {fmt(p.get('skills'))}",
                      f"Budget (SGD): {fmt(p.get('budget_sgd'))}",
                      f"Hours per week: {fmt(p.get('hours_per_week'))}",
                      f"Network: {fmt(p.get('network'))}",
                      f"Location: {fmt(p.get('location'))}"])


def extract_profile(llm: LLM, transcript: list[str], lang: str = "en") -> dict:
    from .i18n import LLM_NOTE
    out = llm.json(ProfileExtraction, M1_SYSTEM, "Transcript:\n" + "\n".join(transcript) + LLM_NOTE.get(lang, ""),
                   purpose="m1_profile")
    return out.model_dump()


def interview_step(llm: LLM, transcript: list[str], limit: int = 3, lang: str = "en") -> tuple[dict, list[str]]:
    """One stateless step, convenient for a web API: transcript in -> (profile, questions)."""
    p = extract_profile(llm, transcript, lang)
    return p, next_questions(p, limit, lang)


def save_profile(db: Database, embedder: Embedder, p: dict, transcript: list[str], rounds: int) -> dict:
    data = {k: p.get(k) for k in FIELDS}
    data["missing"] = missing_fields(p)
    data["complete"] = not data["missing"]
    data["follow_up_rounds"] = rounds
    data["transcript"] = transcript
    data["profile_text"] = profile_text(data)
    vec = embedder.embed([data["profile_text"]])[0].astype(np.float32)
    db.execute("INSERT OR REPLACE INTO profile(id, data, embedding) VALUES (1, ?, ?)",
               (json.dumps(data, ensure_ascii=False), vec.tobytes()))
    return data


def run_interview(llm: LLM, embedder: Embedder, db: Database, s: Settings,
                  ask: Callable[[str], str] = input, say: Callable[[str], None] = print,
                  first_answer: str | None = None) -> dict:
    transcript = [f"Q: {OPENING}"]
    transcript.append("A: " + (first_answer if first_answer is not None else ask(OPENING + "\n> ")))
    p, qs = interview_step(llm, transcript, s.max_questions_per_round)
    rounds = 0
    while qs and rounds < s.max_followup_rounds:
        for q in qs:
            transcript += [f"Q: {q}", "A: " + ask(q + "\n> ")]
        rounds += 1
        p, qs = interview_step(llm, transcript, s.max_questions_per_round)
    data = save_profile(db, embedder, p, transcript, rounds)
    say("Profile saved." if data["complete"]
        else f"Profile saved; still missing or vague: {', '.join(data['missing'])}")
    return data


def parse_value(field: str, raw: str):
    """CLI/API edit value -> stored type. '' or 'unknown' clears the field (kept as unknown)."""
    raw = (raw or "").strip()
    if raw.lower() in ("", "unknown", "none", "null"):
        return [] if field in ("interests", "skills", "network") else None
    if field in ("budget_sgd", "hours_per_week"):
        return float(raw)
    if field in ("interests", "skills", "network"):
        return [x.strip() for x in raw.split(";") if x.strip()]
    return raw


def update_profile(db: Database, embedder: Embedder, changes: dict) -> dict:
    """User edits (plan: 'the user can modify the profile'). Unknown field names are rejected;
    the edit is recorded in the transcript so the profile stays auditable."""
    data, _ = load_profile(db)
    bad = [k for k in changes if k not in FIELDS]
    if bad:
        raise ValueError(f"unknown profile field(s): {', '.join(bad)}; valid: {', '.join(FIELDS)}")
    p = {k: data.get(k) for k in FIELDS}
    p.update(changes)
    transcript = list(data.get("transcript") or [])
    transcript += [f"EDIT: {k} = {json.dumps(v, ensure_ascii=False)}" for k, v in changes.items()]
    return save_profile(db, embedder, p, transcript, data.get("follow_up_rounds", 0))


def load_profile(db: Database) -> tuple[dict, np.ndarray]:
    rows = db.query("SELECT data, embedding FROM profile WHERE id=1")
    if not rows:
        raise SystemExit("No founder profile yet. Run: python run.py profile")
    return json.loads(rows[0]["data"]), np.frombuffer(rows[0]["embedding"], dtype=np.float32)
