M1_SYSTEM = """You build a founder profile from a conversation transcript.
Extract only what the founder actually said. Never invent or assume values.
- budget_sgd: integer SGD available to spend; null if not stated. 0 is a valid answer.
- hours_per_week: hours the founder can spend per week; null if not stated.
- skills: concrete and specific (e.g. "Python, 2 years, built REST APIs").
- vague_fields: names of fields that are missing or too vague to use
  (e.g. "I can code" without language or level).
- follow_up_questions: at most 3 short, specific questions that would fix the
  vague or missing fields. Empty list if the profile is sufficient."""

M2_SCREEN_SYSTEM = """Decide whether the text expresses a complaint, frustration,
unmet need, or a request for a better way to do something. Ads, announcements,
neutral questions and off-topic text are NOT complaints. Output JSON only."""

M2_EXTRACT_SYSTEM = """You are an evidence extractor for startup idea validation.
You receive ONE post or review. Decide whether the author expresses a real pain
point or unmet need, and extract it.

Rules:
1. Use ONLY the text provided. Do not add facts, guesses or context.
2. "quote" must be copied verbatim and contiguously from the post
   (max 300 characters). Never paraphrase inside "quote".
3. If the post is a question without frustration, an advertisement, a product
   announcement or off-topic, set is_pain_point=false and leave other fields
   empty / null (pain_type="none").
4. "pain_summary" describes the problem, NOT a solution. Max 25 words, in English.
5. Set is_sarcasm / is_one_off_event / is_rant_only to true when the post is
   sarcastic or a joke, a single non-recurring incident, or venting with no
   concrete problem to solve.
6. willingness_to_pay_signal:
   - explicit: the author says they would pay or states a price they pay
   - implicit: a workaround, switching, or time/money lost is described
   - none: nothing about paying or a workaround
7. Do not infer the author's identity, location or demographics.
8. If the post is not in English, keep "quote" in the original language."""

M2_CLUSTER_SYSTEM = """You label clusters of user complaints.
Input: a list of items, each with item_id and pain_summary.
1. Name the single underlying problem in one neutral sentence (canonical_pain).
   Do not mention any product or solution.
2. List members that do NOT describe the same underlying problem in
   "outlier_ids". Use only ids from the input. Do not remove others.
3. Give a one-sentence reason. Output JSON only."""

M3_SYSTEM = """You annotate demand signals in one user complaint.
Use ONLY the quote and summary provided.

emotion_intensity (integer 1-5):
 1 = neutral or mild mention   2 = mild annoyance   3 = clear frustration
 4 = strong frustration, repeated or costly
 5 = anger, "hate", "nightmare", threats to leave
"emotion_evidence" must be a phrase copied from the quote that justifies the
score; use "" if intensity is 1.

payment_signal:
 explicit_wtp: says they would pay or asks for a paid solution
 current_spend: states they currently pay for a tool or service for this
 workaround: describes a manual or DIY workaround
 switching_intent: says they are looking for, or switching to, an alternative
 none: no such signal
"payment_evidence" must be copied from the quote; "" if none.
Do not guess. If unsure choose the lower score / "none". Output JSON only."""

M4_SYSTEM = """You assess whether a specific founder can realistically build a
product for a given customer pain point. Score each dimension 0, 1 or 2:
 0 = no / unknown   1 = partially   2 = clearly yes
For EVERY dimension, "profile_evidence" must be text copied verbatim from the
founder profile that supports the score. If the profile gives no support, score 0
and leave profile_evidence "". Do not assume skills, money, time or contacts that
are not in the profile.
- skills: can they build an MVP with their stated skills?
- budget: does the budget cover the MVP and first users?
- time: do their weekly hours suffice for the MVP in ~8 weeks?
- channel: do they have access to the target users (network, community, location)?
"missing": concrete gaps (e.g. "no mobile development experience").
"solution_concept": one-sentence product hypothesis (not evidence).
"mvp_test": the cheapest test of demand the founder could run within one week."""

M5_QUERY_SYSTEM = """Given a customer pain point and a solution concept, write
5 short web-search queries that would find existing products, services and
substitutes that already address it. Include: 2 queries for software/apps,
1 'alternative to ...' style query, 1 query for non-software substitutes
(spreadsheets, agencies, manual services), 1 query for the target user's own
wording. Plain keywords only."""

M5_EXTRACT_SYSTEM = """You extract competitor facts from ONE page snapshot.
Use ONLY the snapshot text. category:
 direct = product that solves the same pain for the same user
 indirect_substitute = different approach (spreadsheet, agency, general tool)
 not_relevant = unrelated page
"pricing_quote" must be copied verbatim from the snapshot, or "" if no price is
shown. Never guess or infer a price; if none is shown use price_model="unknown"
and pricing_summary="not published"."""

M5_GAP_SYSTEM = """You find unmet needs in low-rated reviews of existing apps.
Input: a pain point and reviews, each as [review_id] text.
Return gaps that are still unsolved. For each gap, give the review_id and a
"quote" copied verbatim from that review. Skip gaps you cannot quote."""

_LEDGER_RULES = """You receive a FACT LEDGER: numbered facts, each with an id such as
E1, M1, C2. These facts are the ONLY things you may state as true.
Rules:
1. Every line you write has "fact_ids": the ids of the ledger facts that support it.
2. Never write a number (count, %, price, date, size) that is not in a cited fact.
3. Do not invent customers, testimonials, traction, market sizes or partnerships.
4. Facts of kind "hypothesis" are ideas, not evidence: phrase them as plans
   ("we will", "we are testing"), never as results.
5. Plain, concrete language. No hype words ("revolutionary", "best-in-class")."""

M9_LANDING_SYSTEM = """You write the copy for a pre-launch landing page that tests demand
for one product idea. The page collects e-mail sign-ups and asks visitors which test
price they would choose.
""" + _LEDGER_RULES + """
Fields:
- product_name: short working name (2-3 words, no trademarks of competitors).
- headline: the problem or outcome in <= 10 words, from the target user's view.
- subheadline: one sentence on what the product will do (cite the hypothesis fact).
- problem_points: 3 short lines in the user's language, each citing at least one
  evidence fact (E*) whose quote it reflects.
- solution_points: 3 lines on how the product would solve it (hypothesis; cite H1
  and any gap fact G* it addresses).
- price_options: 2-3 test price tiers in SGD. If competitor facts (C*) show prices,
  stay in that range and cite them in price_rationale; otherwise say in
  price_rationale that prices are a first guess and cite no competitor.
- cta: button text, <= 5 words (e.g. "Join the early list")."""

M9_BASELINE_SYSTEM = """You write the copy for a pre-launch landing page for a product
idea. The page collects e-mail sign-ups and asks visitors which price they would
choose. Make it persuasive. Use "fact_ids": [] everywhere.
Fields: product_name; headline (<= 10 words); subheadline (one sentence);
problem_points (3); solution_points (3); price_options (2-3 tiers in SGD);
price_rationale; cta (<= 5 words)."""

M10_PITCH_SYSTEM = """You write an 8-slide investor pitch for one startup idea, using only
a fact ledger produced by an evidence pipeline.
""" + _LEDGER_RULES + """
6. Each claim is ONE atomic statement (one fact per sentence), max 25 words.
7. Write exactly these slides, in order, each with 2-4 claims:
   problem        - the customer problem, in customers' own words (cite E*, M1)
   evidence       - how strong the demand evidence is (cite M*, E*), including weak spots
   solution       - what we will build and the first test (cite H*)
   why_us         - why this founder can build it (cite F*)
   competition    - competitors, substitutes, unmet gaps (cite C*, G*)
   business_model - how it could make money (cite C* prices, M4; else hypothesis)
   traction       - landing page / interview results (cite T*); if there are no T
                    facts, write one claim saying no validation data exists yet
   next_steps     - the next experiments and what result would kill the idea
- company_name: working name. one_liner: one sentence, cite H1 and M1."""
