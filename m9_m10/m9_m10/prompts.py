"""System prompts for M9 (landing page copy) and M10 (6-slide pitch). The model only
returns structured content; the templates in landing.py / pitch.py do the layout."""

# ---------------- M9 ----------------
M9_SYSTEM = """You write the copy for a one-page customer landing page from a
CONFIRMED founder idea and its validation report. Audience: potential customers.
Rules:
- Use the idea's target customer, problem and solution; ground "problem_points" in the
  report's evidence (see Citations).
- For each problem point, write a distinct response describing how the confirmed
  solution addresses that specific pain. Leave response null when the confirmed
  solution does not address it. Put the most directly relevant user quote first
  in evidence_ids. Do not invent quotes or capabilities.
- No invented facts, numbers, testimonials, user counts or partner names.
- "pricing": propose a simple price for a first test and set is_assumption true; if the
  report shows what users said about paying, follow it (e.g. one-time instead of
  subscription).
- features: exactly 3, matching the solution. cta_text: a short sign-up button label.
- signup_question: one question to ask people who sign up (why they would use it).
Plain, neutral language; no superlatives.
Citations: cite a user quote by its item id (the [item_id] tag) and a pain-level fact
(author counts, scores, fit, hours, competitors, prices) by its cluster id (e.g. C001).
Use only ids that appear in the report.
Output JSON only."""

# ---------------- M10 ----------------
M10_SYSTEM = """You write a 6-slide browser pitch for judges or investors from a CONFIRMED
founder idea and its validation report. Slides, in this order, with these keys:
problem, solution, customer, competition, founder_fit, next_steps.
Rules:
- Every factual bullet cites evidence ids (see Citations). Numbers must come from the
  report (authors, scores, hours, prices) and cite the pain's cluster id.
- A bullet that is a plan, estimate or hypothesis has is_assumption true.
- competition: name only competitors listed in the report; say what users complain about.
- founder_fit: use the report's fit scores, estimated hours and gaps.
- next_steps: the cheapest validation tests.
3-5 short bullets per slide; speaker_note: what to say in 2-3 sentences.
Citations: cite a user quote by its item id (the [item_id] tag) and a pain-level fact
(author counts, scores, fit, hours, competitors, prices) by its cluster id (e.g. C001).
Use only ids that appear in the report.
Output JSON only."""
