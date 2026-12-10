# Verdict quality against blind team labels

*Draft section for Evaluation.pdf. The numbers come from `blind_labels/score.py`, which writes `blind_labels/scores.json`.*

## Setup

The end-to-end evaluation uses 13 startup ideas: the 10 ideas of the main set and the 3 held-out ideas. There is no ground truth for these ideas; only the smart juicer (Juicero) has a known real-world outcome. We therefore collected reference verdicts from the team.

Five team members (A–E) labelled every idea independently as proceed, pivot or drop, with a confidence and a one-line reason. They used the same verdict definitions as the M11 development labels. The labelling was blind in three ways:

- the ideas were shuffled and given neutral ids (E01–E13);
- annotators saw only the target customer, the problem and the solution;
- annotators saw neither system output nor the evaluation author's expectations, and AI tools were not allowed.

The reference verdict for each idea is the majority of A–E. A 2–2 tie keeps both verdicts. A sixth column (F) was filled by an AI model that had seen the system results. F is reported for comparison only and is excluded from the majority.

The labels were collected after M11 prompt v4 had been written, so v4 was not tuned on them.

We compare three judges, all running gpt-4.1-mini:

- **M11 v3:** the frozen prompt.
- **M11 v4:** the new decision structure.
- **Baseline:** the same model asked directly, without the pipeline's evidence.

Every judge is also compared with two trivial judges: one that always answers drop and one that always answers proceed.

## Table 1. Team votes and verdicts per idea

P / V / D = number of annotators choosing proceed / pivot / drop (out of 5). ✓ = matches the team majority.

| Idea | P / V / D | Team majority | M11 v3 | M11 v4 | Baseline |
|---|---|---|---|---|---|
| freelance_invoices | 0 / 1 / 4 | drop | drop ✓ | proceed | proceed |
| flatmate_bills | 2 / 1 / 2 | proceed = drop (tie) | pivot | proceed ✓ | proceed ✓ |
| cafe_forecast | 2 / 1 / 2 | proceed = drop (tie) | drop ✓ | drop ✓ | proceed ✓ |
| pill_box | 2 / 0 / 3 | drop | drop ✓ | drop ✓ | proceed |
| clinic_noshow | 2 / 2 / 1 | proceed = pivot (tie) | drop | pivot ✓ | proceed ✓ |
| pet_sitter | 3 / 1 / 1 | proceed | drop | drop | proceed ✓ |
| flaky_ci | 3 / 1 / 1 | proceed | drop | proceed ✓ | pivot |
| deposit_disputes | 3 / 1 / 1 | proceed | drop | pivot | proceed ✓ |
| smart_juicer (Juicero) | 0 / 0 / 5 | drop | drop ✓ | drop ✓ | pivot |
| timezone_meetings | 1 / 0 / 4 | drop | drop ✓ | drop ✓ | proceed |
| tuition_admin | 3 / 0 / 2 | proceed | pivot | proceed ✓ | proceed ✓ |
| api_doc_drift | 2 / 0 / 3 | drop | drop ✓ | drop ✓ | pivot |
| surplus_food | 2 / 0 / 3 | drop | drop ✓ | drop ✓ | proceed |

## Table 2. Agreement with the team

| Judge | Matches team majority (of 13) | Matches majority of the other four, mean over A–E | Not drop: ideas the team would pursue (n = 5) | Not drop: ideas the team would drop (n = 6) | Spearman ρ with mean team score | Verdicts |
|---|---|---|---|---|---|---|
| **M11 v4** | **10** | **8.8** | **4 / 5** | **1 / 6** | 0.35 | proceed 4, pivot 2, drop 7 |
| M11 v3 | 7 | 6.6 | 1 / 5 | 0 / 6 | 0.17 | pivot 2, drop 11 |
| Baseline (plain LLM) | 6 | 6.0 | 5 / 5 | 6 / 6 | 0.15 | proceed 10, pivot 3 |
| Always drop | 8 | 7.8 | 0 / 5 | 0 / 6 | – | drop 13 |
| Always proceed | 7 | 7.6 | 5 / 5 | 6 / 6 | – | proceed 13 |
| AI annotator F (not blind) | 8 | 7.8 | 4 / 5 | 2 / 6 | 0.40 | proceed 4, pivot 3, drop 6 |
| A single team member | – | 6.8 | – | – | – | – |

**How to read the columns:**

- *Ideas the team would pursue* are those whose majority is proceed or pivot and not drop: clinic_noshow, pet_sitter, flaky_ci, deposit_disputes and tuition_admin.
- *Ideas the team would drop* are those whose majority is drop: freelance_invoices, pill_box, smart_juicer, timezone_meetings, api_doc_drift and surplus_food.
- The two tied ideas are in neither group.
- A useful judge scores high in the first of these two columns and low in the second.
- The Spearman column uses the scores proceed = 2, pivot = 1, drop = 0 and compares them with the mean of the five annotators' scores.

## Table 3. Agreement with each annotator (matches out of 13)

| Judge | A | B | C | D | E |
|---|---|---|---|---|---|
| M11 v3 | 2 | 5 | 8 | 6 | 8 |
| M11 v4 | 3 | 7 | 5 | 9 | 8 |
| Baseline | 8 | 3 | 4 | 5 | 1 |

Each annotator's own number of drop labels: A 3, B 6, C 9, D 6, E 8.

## Findings

**The team itself disagrees often.**

- Only one idea (smart juicer) was unanimous, and two ideas ended in a 2–2 tie.
- Mean pairwise agreement between annotators is 41%.
- Each annotator matches the majority of the other four on 6.8 of 13 ideas on average.
- The annotators also differ in strictness: they chose drop on 3 to 9 of the 13 ideas.

This sets a low ceiling for any automated judge, and it is the main reason the results below are indicative rather than conclusive.

**M11 v4 is the only judge that beats both trivial judges.**

- v4 matches the team majority on 10 of 13 ideas.
- It is the only judge above always-drop (8) and always-proceed (7).
- Measured the same way as a team member, v4 matches the other four on 8.8 ideas, against 6.8 for a single team member.
- v4 also separates the two groups: it keeps 4 of the 5 ideas the team would pursue, but only 1 of the 6 the team would drop.

**M11 v3 behaves almost like always-drop.**

- v3 chose drop for 11 of 13 ideas and kept only 1 of the 5 ideas the team would pursue.
- Its 7 matches come mainly from the drop-heavy majority, not from discrimination.
- This confirms, with independent labels, the drop bias that motivated v4.

**The plain-LLM baseline behaves like always-proceed.**

- The baseline never chose drop, including for the smart juicer, which all five team members dropped and which failed in reality as Juicero.
- It agrees most with annotator A, the most optimistic labeller, and least with E (1 of 13).

**v4's remaining errors point the same way.**

- v4 said proceed for freelance_invoices, where 4 of 5 team members chose drop because invoicing tools are already crowded and partly free.
- It also said proceed for flatmate_bills, a 2–2 tie, despite free incumbents such as Splitwise.
- Both errors fit the risk we identified for v4: complaints about strong, free incumbents are read as room for a new entrant.
- In the other direction, v4 dropped pet_sitter, which 3 of 5 team members would pursue.

## Limitations

- **Small sample.** With 13 ideas, two ties and low agreement between annotators, none of these differences is statistically significant. One idea more or less changes the ranking between neighbouring judges.
- **Different information.** Annotators judged from the idea text and their own knowledge. The systems judged from evidence collected online, so they are not answering exactly the same question.
- **Not fully independent of the ideas.** v4 was not tuned on these labels, but it was written after seeing M11's errors on these same ideas. A fresh set of ideas would be a cleaner test.
- **Generous to ties.** The leave-one-out score counts every verdict in a tie as a match, which inflates all judges, the trivial ones included.
- **Not re-validated on the development set.** v4 was not run on the blind-labelled M11 development set of founder post-mortems.
