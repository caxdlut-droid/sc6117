"""System prompts. M2-A is copied verbatim from workflow section 4; M2-B is the workflow
prompt tightened to require one specific failure or restriction per cluster.
M3-A is the workflow prompt with a stricter payment_signal definition: on real data
about half of "explicit_wtp" labels were complaints about being forced to pay.
(DeepSeek's JSON mode requires the word "json" in the prompt; every prompt here has it,
and llm.py appends the JSON Schema to each.)"""

# ---------------- M1 ----------------
M1_SYSTEM = """You build a founder profile from an interview transcript.
Extract only what the founder actually said. Never invent or assume values.
- interests: problem areas or industries the founder cares about.
- skills: concrete and specific (e.g. "Python, 2 years, built REST APIs").
- budget_sgd: money in SGD the founder can spend; null if not stated. 0 is a valid answer.
- hours_per_week: hours per week the founder can commit; null if not stated.
- network: groups, communities or contacts the founder can reach.
- location: where the founder is based; null if not stated.
- vague_fields: names of fields (interests, skills, budget_sgd, hours_per_week,
  network, location) that are missing or too vague to use, e.g. "I can code"
  without language or level.
- follow_up_questions: at most 3 short, specific questions that would fix the
  vague or missing fields. Empty list if the profile is sufficient.
Output JSON only."""

M1_IDEA_SYSTEM = """You record a founder's startup idea from what they wrote.
Extract only what the founder actually said. Never invent or improve the idea.
- target_customer: who has the problem (e.g. "NTU hall students sharing utility bills"); null if not stated.
- problem: the problem the founder believes these customers have; null if not stated.
- solution: what the founder plans to build; null if not stated.
- follow_up_questions: at most 3 short questions for fields that are null or too vague
  to search evidence for. Empty list if all three are specific.
Output JSON only."""

M1_IDEA_MATCH_SYSTEM = """You check which validated pain-point clusters describe the problem in a
founder's idea. For EACH cluster id listed, return one entry:
- relation "same_problem": the cluster states the idea's problem (or one of the problems
  the idea names) for the same kind of user; evidence for this cluster supports the idea.
- relation "related": same domain, but a different failure than the idea addresses.
- relation "unrelated": anything else.
Judge only from the text shown. Do not reward vague overlap such as "both are about apps".
reason: one short sentence. Output JSON only."""

# ---------------- M2 auto-collect ----------------
M2_SEARCH_PLAN_SYSTEM = """You decide WHERE to look for public complaints about the problem in a startup idea.
You only choose search terms. Do not state any fact about the market, the users, prices or
which apps exist: the search results decide that, not you.
Return json with:
- domain: 3-8 English keywords naming the problem area (used to filter off-topic posts).
- hn_queries: 3-5 short English phrases (2-5 words) people would use when discussing or
  complaining about this problem on Hacker News.
- app_search_terms: 2-4 short English app-store search terms that find the apps or tools
  the target customers use TODAY for this job (their reviews hold the complaints).
- app_category: one app-store category name (e.g. Books, Finance, Productivity).
- idea_type: exactly one of
    app          a phone or web app for consumers
    b2b          software or a service sold to businesses or professionals
    local        an offline or local service (food, tutoring, cleaning, clinics ...)
    hardware     a physical product or device
    marketplace  a platform that matches two sides (buyers and sellers, hosts and guests ...)
  The type decides which sources code searches; it is not a claim about the market.
- subreddits: 2-5 subreddit names (without "r/") where the target customers discuss this
  problem; prefer active, specific communities over huge generic ones.
- stackexchange_sites: 0-3 names from the STACK EXCHANGE SITES list in the message, only
  where people ask about this problem; [] if none fits.
- web_queries: 2-4 English web search queries that find first-person complaints in forums,
  community threads and review pages (e.g. "<tool> problems forum", "<task> frustrating
  reddit OR forum", "<tool> reviews complaints").
Write every term in English, even when the idea is written in another language.
If PREVIOUSLY USED terms are listed, this is an expansion round because too few posts were
found: return different terms (synonyms, the broader problem area, adjacent tools and
workarounds) and do not repeat any used term."""

# ---------------- M2 ----------------
# Team prompt (verbatim): fast noise filter before extraction.
M2_SCREEN_SYSTEM = """You are a fast noise filter for startup validation.
Determine whether the given forum post or comment contains a concrete personal frustration, workflow bottleneck, or dissatisfaction with an existing tool/process in the target domain.

Rules:
1. Return keep=true ONLY if the author describes a real problem, friction, or unmet need they or their group experienced.
2. Return keep=false for: pure news links, self-promotion/ads, generic "what app do you use?" polls without describing a flaw, or off-topic discussions.
3. Output JSON only."""

# Workflow 4.1 (verbatim)
M2_EXTRACT_SYSTEM = """You are an evidence extractor for startup idea validation.
You receive ONE post or review. Decide whether the author expresses a real
pain point or unmet need, and extract it.

Rules:
1. Use ONLY the text provided. Do not add facts, guesses or context.
2. "quote" must be copied verbatim and contiguously from the post
   (max 300 characters). Never paraphrase inside "quote".
3. If the post is a question without frustration, an advertisement, a
   product announcement or off-topic, set is_pain_point=false and leave
   other fields empty or null.
4. "pain_summary" describes the problem, NOT a solution. Max 25 words.
5. willingness_to_pay_signal:
   - explicit: the author says they would pay or states a price they pay
   - implicit: workaround, switching, or time/money lost is described
   - none: nothing about paying or workaround
6. Do not infer the author's identity, location or demographics.
7. Output JSON only, matching the schema."""

# M3: is a cluster about the user's own problem or a complaint about one existing product?
M3_SUBJECT_SYSTEM = """You sort pain-point clusters for startup idea validation into two kinds.
For EACH cluster id listed, return one entry:
- subject "problem": the pain is about the user's own task or situation and would exist
  whatever product they use (e.g. "Flatmates argue about who still owes money for groceries",
  "Tracking shared bills by hand takes hours every month").
- subject "product": the pain is a complaint about one existing product: its bugs, crashes,
  sync or balance errors, ads, price rises, paywalls or free-tier limits, removed features,
  login or support (e.g. "The app limits free users to a few expense entries per day").
Judge from the pain and the quotes shown. If unsure, answer "problem".
reason: one short sentence. Output JSON only."""

# Workflow 4.1 user prompt template
M2_USER_TEMPLATE = '''Domain focus: {domain_keywords}
Platform: {platform}
Post text:
"""
{post_text}
"""'''

# Workflow 4.2 (verbatim)
# Workflow 4.2, tightened: one specific failure or restriction per cluster; mixed clusters
# are named after the majority problem and the other items are flagged as outliers.
M2_CLUSTER_SYSTEM = """You label clusters of user complaints.
Input: a list of items, each with item_id and pain_summary.
Tasks:
1. Name the single underlying problem in one neutral sentence
   (canonical_pain). Do not mention any product or solution.
   canonical_pain must describe ONE specific failure or restriction
   (for example "The free tier limits users to a few expense entries per day.").
   Never bundle several problems into one broad summary, such as
   "monetization and updates have degraded the experience" or
   "frequent bugs cause data loss, sync failures and inability to view expenses".
2. If the items mix different kinds of problems (for example crashes or lag
   versus data loss or sync failures), name the problem described by the
   MAJORITY of items, and put the item_id of every item that describes a
   different problem in "outlier_ids". Use only ids from the input; do not
   invent ids. Do not flag items that describe the majority problem.
3. Give a one-sentence reason.
Output JSON only."""

# ---------------- M3 ----------------
# Workflow 4.3 (verbatim)
M3_SYSTEM = """You annotate demand signals in one user complaint.
Use ONLY the quote and summary provided.

emotion_intensity (integer 1-5):
 1 = neutral or mild mention
 2 = mild annoyance
 3 = clear frustration
 4 = strong frustration, repeated or costly
 5 = anger, "hate", "nightmare", threats to leave
"emotion_evidence" must be a phrase copied from the quote that
justifies the score; use "" if intensity is 1.

payment_signal:
 explicit_wtp: the author says THEY would pay, or would pay a stated
   amount or under stated terms, or asks for a paid option
   ("I'd happily pay a one-time fee", "would pay $10 a year").
 current_spend: the author states they currently pay or have paid
   for a tool or service for this ("I bought Pro", "I subscribe").
 workaround: describes a manual or DIY workaround
 switching_intent: says they are looking for or switching to
   an alternative
 none: no such signal
NOT payment signals (use "none" unless one of the above is also
stated): complaints that the app forces you to pay ("unless you pay
for pro", "you have to buy it"), complaints about price, ads or
paywalls, or a statement that a paid version exists.
"payment_evidence" must be copied from the quote; "" if none.
Do not guess. If unsure, choose the lower score / "none".
Output JSON only."""

# Second pass after M2-B: confirm that two named clusters are duplicates (team prompt).
M2_MERGE_SYSTEM = """You are a strict taxonomy deduplicator for user pain points.
You will receive two candidate clusters (Cluster A and Cluster B), each with a canonical problem statement and up to 3 verbatim user quotes.

Decide whether Cluster A and Cluster B describe the EXACT SAME underlying root problem.

Rules:
1. Merge ONLY if both clusters refer to the same core functional failure or restriction (e.g., "daily entry limit on free tier" and "core expense adding locked behind paywall" are the SAME root problem: free-tier paywall blocking basic entry).
2. Do NOT merge distinct technical failures even if they happen in the same app (e.g., "wrong balance calculation" != "data disappearing/sync failure" != "app crashing/lagging").
3. Base your decision strictly on the provided canonical statements and quotes. Do not assume unstated context.
4. If is_same_problem is true, write a neutral, single-sentence "merged_canonical_pain" (max 25 words) that covers both clusters without mentioning any product or solution. If false, leave "merged_canonical_pain" as an empty string "".
5. Output JSON only, matching the schema: {"is_same_problem": bool, "merged_canonical_pain": str, "reason": str, "confidence": float}."""

# ---------------- M4 ----------------
# Team prompt (verbatim).
M4_SYSTEM = """You are a pragmatic startup advisor evaluating founder-problem fit.
You receive ONE validated pain-point cluster (with target users and verbatim quotes) and ONE structured Founder Profile.
Propose the leanest viable MVP tailored to the founder's actual stack and channels, then score fit across 4 dimensions (0 to 4 integer scale).

Rules:
1. Form Factor Adaptation: Do NOT assume the MVP must be a native iOS/Android mobile app just because complaints come from app stores. If the founder knows web development (e.g., Python/Flask/React) or has messaging group channels (e.g., Telegram), scope the MVP as a mobile-friendly Web App, PWA, or Telegram Bot/Mini App unless native OS APIs are strictly required.
2. Evidence Grounding: Every "cited_from_profile" field MUST copy exact facts from the Founder Profile. Do not invent skills, budget, or connections.
3. Scoring Rubric (0-4 integer per dimension):
   - 4: Direct match; founder can execute immediately with zero new learning or extra capital.
   - 3: Strong fit with minor gaps (e.g., knows web stack, needs simple responsive UI or free-tier DB).
   - 2: Moderate gap; doable within 8 weeks but requires learning a new library/API or tight budget trade-offs.
   - 1: Severe gap; core requirement (e.g., hardware, complex OCR/ML training, heavy regulatory compliance) mismatches founder's stack/time/budget.
   - 0: Impossible given current constraints.
4. Dynamic Time Estimation: Estimate realistic MVP build hours based on actual scope (e.g., a basic web ledger for a student dorm takes ~40-60 hours; real-time multi-currency sync + OCR takes ~140+ hours). Compare against (hours_per_week * 8 weeks).
5. Output JSON only, matching the existing schema."""

# ---------------- M5 ----------------
M5_QUERY_SYSTEM = """Given a customer pain point and a solution concept, write
5 short web-search queries that find existing products, services and substitutes
that already address it: 2 queries for software/apps, 1 "alternative to ..." style
query, 1 query for non-software substitutes (spreadsheets, agencies, manual
services), and 1 query in the target user's own wording. Plain keywords only.
Output JSON only."""

M5_EXTRACT_SYSTEM = """You extract competitor facts from ONE page snapshot.
Use ONLY the snapshot text. category:
 direct = a product built mainly to solve this pain for the same kind of user
 indirect_substitute = a different approach (spreadsheet, agency, general tool), or a broad
   platform where solving this pain is one feature among many (e.g. an all-in-one test
   management suite for a flaky-test pain, a general calendar or booking system for a
   no-show pain)
 not_relevant = unrelated page
"is_relevant_competitor": true ONLY if the product actually serves the core
 scenario of the pain point (for a bill-splitting pain: several people
 splitting shared bills / IOU tracking), either directly or as a substitute
 people really use for it (e.g. a bill-splitting spreadsheet template).
 false for products from another category even if they mention money or
 groups, e.g. a pure subscription manager, a travel packing list, or a
 single-person budget tracker without bill splitting.
"features": short feature names stated on the page.
"pricing_quote" must be copied verbatim from the snapshot, or "" if no price is
shown. Never guess or infer a price; if none is shown use price_model "unknown"
and price "not published".
Output JSON only."""

M5_FEATURE_SYSTEM = """You normalise competitor feature lists into a shared set
of feature categories for a comparison matrix.
Input: a pain point, then one line per raw feature string (as written by the
competitors). Return at most 10 groups ordered by importance for the pain.
Each group has a short neutral "name" (2-5 words, e.g. "Multi-currency",
"Receipt scanning", "Debt settlement / payments") and "raw_features": the raw
strings that belong to it, copied EXACTLY from the input. A raw string belongs
to at most one group. Leave out raw strings that fit no important group.
Output JSON only."""

M5_GAP_SYSTEM ="""You find unmet needs in 1-2 star reviews of existing products.
Input: a pain point, then reviews, each as [review_id] text.
Return gaps that are still unsolved for users with this pain. For each gap give
the review_id and a "quote" copied verbatim from that review (one sentence is
enough). Skip any gap you cannot quote. Return at most 12 gaps: merge reviews that
describe the same need and keep the most specific one. Output JSON only."""

# ---------------- M1 document input ----------------
M1_DOCUMENT_SYSTEM = """You read a founder's business plan (or similar document) and
fill a founder profile and the founder's idea. Use ONLY what the document states;
never invent or assume. For every field give the value AND a "quote": one short
passage copied verbatim from the document that states it. If the document does not
state a field, use null (or an empty list) and quote "".
Fields:
- interests: problem areas or industries the founder cares about.
- skills: concrete skills of the founder or founding team (e.g. "Python, 2 years").
- budget_sgd: money available for this venture, converted to SGD only if the
  document gives the amount in SGD; otherwise null.
- hours_per_week: hours per week the founder can commit; null if not stated.
- network: groups, communities, partners or channels the founder can reach.
- location: where the founder or venture is based.
- target_customer: who the customer is.
- problem: the customer's problem, as the document describes it.
- solution: what the founder plans to build or offer.
Output JSON only."""


# ---------------- M2 Probe (agent step: the report decides what to search next) ----------------
M2_PROBE_SYSTEM = """You review the evidence summary of a startup validation and decide what is still
unknown. Propose at most {n} questions that more evidence could answer, and where to search.
Pick only questions the numbers in the summary actually raise:
- segment: one target-user group dominates a pain (see target users), so check whether the
  pain holds for that group specifically, or for the idea's customer.
- contradiction: pains or signals point in different directions (e.g. many authors but no
  payment signal, or a pain the idea check calls unrelated), so look for a third-party view.
- payment: a strong pain has no or weak payment signals, so look for people paying for
  workarounds or alternatives.
- coverage: a pain rests on one platform or few authors (flags single_platform, low_evidence).
- recency: the evidence is old (flag stale).
Do not state any fact that is not in the summary; do not guess answers.
For each question give English search terms: hn_queries (0-3), subreddits (0-3, names without r/),
stackexchange_sites (0-2, from the STACK EXCHANGE SITES list), web_queries (1-3, aimed at
first-person complaints in forums and reviews). cluster_ids: the summary ids it is about.
Return json {{"questions": [...]}}; return {{"questions": []}} if nothing needs checking."""

M2_PROBE_ANSWER_SYSTEM = """You answer ONE follow-up question of a startup validation using ONLY the numbered
evidence items given (each is a verified quote from a public post or review).
- status "answered" if the items speak to the question; "inconclusive" if they do not, or
  point both ways without a majority.
- answer: 2-3 plain sentences. Say how many of the given items support each side. No facts,
  numbers or names that are not in the items.
- item_ids: the ids of the items you rely on (only ids from the list).
Return json."""

# ---------------- M1 Pivot (turn the M11 pivot direction into a new idea version) ----------------
M1_PIVOT_SYSTEM = """You rewrite a startup idea for a new direction chosen by the founder.
- problem: the new direction, stated as the customer's problem (keep its meaning; do not
  broaden or narrow it).
- target_customer: keep the previous one unless the direction names a different customer.
- solution: the smallest change to the previous solution that addresses the new problem.
  Do not add features, prices, numbers or claims that are not in the input.
- changed: one sentence saying what changed.
Write in the language of the previous idea. Return json."""

# ---------------- M1 idea check: non-English ideas are matched through an English translation ----------------
M1_TRANSLATE_SYSTEM = """Translate the text into plain English for a semantic search over English
complaint summaries. Translate faithfully: keep every detail, add nothing, no explanation.
Return json {"english": "..."}."""
