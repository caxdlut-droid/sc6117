# Startup Validator report (M1-M5)

Generated 2026-12-01 08:29 UTC for idea version 1.

## Idea (M1)

- Target customer: Students in NTU halls who share rent, utilities and groceries
- Problem: Splitting shared bills is tedious, and popular apps lock basic features like adding expenses behind a subscription
- Solution: A free Telegram Mini App where a hall group logs shared expenses and sees who owes whom

**Evidence check: `supported`.** Collected evidence covers this problem (at least one cluster stating it has no low_evidence flag).

4 cluster(s) state the idea's problem, 208 independent author(s) in total (judged by llm among 25 candidates).

| cluster | relation | evidence score (rank) | authors | flags | pain | why |
|---|---|---|---|---|---|---|
| C001 | same_problem | 77.87 (#1) | 186 | - | The free tier caps the number of expense entries users can add, making basic tracking unusable. | Free tier capping expense entries matches the idea's complaint that basic features are locked. |
| C010 | same_problem | 54.82 (#5) | 19 | - | Basic expense entry is gated by forced waits and excessive ads unless users pay for the pro version. | Basic expense entry gated by waits/ads unless paying matches the idea's paywall complaint. |
| C054 | same_problem | 50.33 (#10) | 2 | low_evidence, single_platform | The paywall requires every group member to pay before they can participate in splitting expenses. | Requiring every group member to pay to participate matches the idea's paywall problem for shared groups. |
| C125 | same_problem | 39.14 (#38) | 1 | low_evidence, single_platform, no_payment_signal | Previously free basic expense-splitting features are now paywalled, with delays and daily limits making the app unusable. | Free basic splitting features now paywalled matches the idea's stated problem for shared-bill users. |
| C004 | related | 68.25 (#2) | 37 | - | The app miscalculates expense splits and settlement balances, showing incorrect amounts owed or attributing debts to the wrong people. | Miscalculated splits is a different failure than subscription lock-in. |
| C008 | related | 66.48 (#3) | 32 | low_evidence, single_platform | Users cannot export their expense data to Excel/PDF/CSV, whether because the feature is missing after payment or was removed. | Missing export feature is a different failure than paywalled basic features. |
| C002 | related | 62.31 (#4) | 70 | low_evidence, single_platform | Saved expense records fail to persist, disappearing or becoming inaccessible after being added. | Records failing to persist is a different failure than subscription lock-in. |
| C003 | related | 54.32 (#6) | 21 | stale | The redesigned interface is more complicated and less intuitive than the previous version, making simple tasks harder to complete. | Complicated redesign is a different failure than paywalled features. |

## Founder profile (M1)

```
Interests: personal finance, shared living costs
Skills: Python, 2 years, built Flask web apps, basic React
Budget (SGD): 500.0
Hours per week: 10.0
Network: NTU hall Telegram groups (~300 students), NTU Fintech Club
Location: Singapore
```
Missing or vague: nothing

## Evidence funnel and traceability

- Raw posts: 1177; status counts: {'duplicate': 4, 'accepted': 1008, 'screened_out': 158, 'not_pain_point': 6, 'quote_not_in_source': 1}
- Pain claims with a quote: 1009; unsupported (quote not in source, dropped): 1 (0.1%)
- M3 annotations downgraded (evidence phrase not in quote): 4
- M4 fit scores reset (no citation in profile): 0
- M5 prices not verifiable: 0; not published: 0
- Duplicate posts skipped (same text): 4
- Outputs that failed the schema twice (manual review): 0

Weight sensitivity (each weight +/-0.1): top-5 unchanged in 5/8 variants, mean Jaccard 0.875.

## #1 The free tier caps the number of expense entries users can add, making basic tracking unusable. (matches your idea)

- Combined **73.0** = evidence **77.87** x fit **0.938** (evidence rank 1, top-5 stability 100%)
- Frequency: 186 of 900 authors in the sample (20.7%); items 191; platforms 3; flags: none
- Payment evidence (authors): already paying 1, say they would pay 12, indirect (workaround / switching) 28, no payment evidence 145
- Scores: frequency 1.00, emotion 0.53, recency 0.48, payment 1.00

**Founder fit (M4)**

- Leanest MVP (hypothesis, not evidence): `telegram_mini_app` - A no-paywall shared-expense ledger for NTU hall groups: create a group, log expenses (amount, payer, split), auto-compute who owes whom, and settle up. Free unlimited entries, one-time 'pro' unlock for CSV export and multi-currency. Built as a Telegram Mini App (React frontend + Flask API) so it plu (native needed: None — Telegram Mini App covers auth, group distribution, and notifications without native OS APIs.)
- Build time: estimated 70 h vs available 80 h (hours/week x 8)

| dimension | score | cited from profile | reasoning |
|---|---|---|---|
| skills | 4/4 | Python, 2 years, built Flask web apps, basic React | Flask backend + basic React frontend map directly onto a Telegram Mini App stack; only Telegram WebApp SDK glue is new but lightweight. |
| budget | 4/4 | Budget (SGD): 500.0 | Free-tier hosting (Render/Fly), free Telegram Bot API, and SQLite/Postgres free tier fit well under SGD 500; no paid infra needed for MVP. |
| time | 3/4 | Hours per week: 10.0; Available build time: 80 hours | ~70h estimate fits within the 80h window, but leaves little slack for Telegram SDK debugging and settlement edge cases. |
| channel | 4/4 | Network: NTU hall Telegram groups (~300 students), NTU Fintech Club | Direct access to ~300 students already in Telegram groups is an ideal zero-cost launch channel for a Telegram Mini App. |

Missing: No prior Telegram Bot/Mini App experience cited, No payment integration experience for one-time unlock, No designer for responsive Mini App UI, No clear plan for data privacy/compliance for shared financial data

**Evidence (M2/M3)**

- [play_211ca61a-9388-4fce-b8ca-2814302fff5a] "would've paid for pro, but blocking number entries behind a paywall is gross and sleazy" (googleplay, 2025-12-15, emotion 4/5, payment: explicit_wtp) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=211ca61a-9388-4fce-b8ca-2814302fff5a)
- [play_38973e49-4bcf-4634-b8e4-40f8fe00c0e6] "I already paid for previous "legacy" app and I am not happy with this business model, when you scam your former users." (googleplay, 2018-10-29, emotion 4/5, payment: current_spend) [source](https://play.google.com/store/apps/details?id=cz.destil.settleup&reviewId=38973e49-4bcf-4634-b8e4-40f8fe00c0e6)
- [play_cbbf29eb-ee54-4701-bfe8-4b82dd65c9ea] "limits of 3-4 a day is a disaster. I wouldn't even mind paying if it had better OCR capabilities for receipts." (googleplay, 2026-04-08, emotion 4/5, payment: explicit_wtp) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=cbbf29eb-ee54-4701-bfe8-4b82dd65c9ea)
- [apple_10899505696] "but now with the daily limit it’s basically unusable. i’d pay if it was a one-time fee, but asking me to subscribe on an app that’s supposed to help me keep track of a portion of my expenses is just dumb irony." (appstore, 2024-02-03, emotion 3/5, payment: explicit_wtp) [source](https://apps.apple.com/sg/app/id458023433?see-all=reviews)
- [apple_11238717460] "Functions are not bad, but pricing doesn’t match. A one off payment is more reasonable as opposed to such a high ongoing fee." (appstore, 2024-05-06, emotion 3/5, payment: explicit_wtp) [source](https://apps.apple.com/sg/app/id458023433?see-all=reviews)
- [play_171b0f6b-5248-4070-8737-81a0de5241db] "This is a nifty app and I want to like it, but it endlessly nags to to subscribe to it. I'd happily pay a small one-time fee, but a monthly subscription for what you can easily replicate in a spreadsheet in 30 seconds?" (googleplay, 2026-10-09, emotion 3/5, payment: explicit_wtp) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=171b0f6b-5248-4070-8737-81a0de5241db)
- [play_570a1bf0-f66a-41d9-b6fa-fd03c4cea969] "please give me an option to pay once for a lifetime and be done with it. I don't use the app so often to pay a recurring subscription fee." (googleplay, 2026-01-13, emotion 3/5, payment: explicit_wtp) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=570a1bf0-f66a-41d9-b6fa-fd03c4cea969)
- [play_5c37f811-165a-4992-9bf1-ef1030c7c959] "4 expenses per day? Common. I'd be ok with a one time payment. But never a subscription." (googleplay, 2026-08-18, emotion 3/5, payment: explicit_wtp) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=5c37f811-165a-4992-9bf1-ef1030c7c959)

**Competitor scan (M5)**: coverage `competitors_found`, direct 4, substitutes 0, sources appstore, googleplay

| competitor | type | price | Splitting methods | Debt settlement / payments | Offline access | Expense entry and tracking | Multi-currency | Groups and sharing | Export and backup | Receipt scanning and photos | Unlimited entries / no caps | Multiple payers | source |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Splitwise | direct | Free; in-app purchases $1.48 - $119.99 per item | x | x | x | x | x | x | x | x |  | x | [link](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile) |
| tricount | direct | 0 SGD | x | x | x | x | x |  |  | x | x |  | [link](https://play.google.com/store/apps/details?id=com.tribab.tricount.android) |
| Splid | direct | Free; in-app purchases $4.49 per item | x | x | x |  | x | x | x |  |  |  | [link](https://play.google.com/store/apps/details?id=splid.teamturtle.com.splid) |
| Settle Up – Group Expenses | direct | Free; in-app purchases $1.21 - $209.98 per item | x | x | x | x |  | x | x | x | x | x | [link](https://play.google.com/store/apps/details?id=cz.destil.settleup) |

Differentiation gaps (from 1-2 star competitor reviews):
- No way to add more than a few expenses per day on the free tier, blocking normal trip tracking. (Splitwise): "now you can't add more than 4 expenses a day without paying" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=6438bde3-d353-459e-a435-2554e36beddc)
- Free tier daily cap makes the app unusable for vacations or month-end splitting. (Splitwise): "There is a daily expense cap of 4. that is crazy. what is this app even for??? you can't use it for vacations with friends with that limit." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=4cf1f1df-7364-4db7-87f2-6c43ce60a59a)
- Core function of adding expenses is paywalled, so the free version cannot do its main job. (Splitwise): "YOU CANNOT PAYWALL BASIC FUNCTIONALITY SUCH AS ADDING EXPENSES!!" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=bfb20b3e-ed5e-4b10-80f9-68a74340603e)
- Unskippable 10-second ad before each expense entry adds friction to basic tracking. (Splitwise): "Now can't even add a single expense without an unskiplable 10s Pro ad." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=7bb9221e-3c3b-40e5-90f2-c2d3b755a5d0)
- Daily entry limit is too low for real trips, forcing users back to pen and paper. (Splitwise): "I am on a trip and I can only put in 3 transactions???? I might as well calculate on a pen and paper" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=22d79a90-9ec8-4f61-88ad-fba912254c60)
- No middle-ground pricing tier between free and pro for occasional/vacation users. (Splitwise): "have multiple pricing tier, like lite, basic, everyday user and pro for example." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=8095aa38-a967-49d5-a14b-417f45303c9a)
- Users want an ad-supported free tier with unlimited expense entry instead of hard caps. (Splitwise): "I'm fully fine with ad supported free tier, but basic functionality like adding expenses should not be limited" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=7bc02a6c-997e-45b5-83c2-21a1094055b0)
- No one-time payment option; only subscription, which users reject for simple tracking. (Splitwise): "I'd be ok with a one time payment. But never a subscription." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=5c37f811-165a-4992-9bf1-ef1030c7c959)
- Free tier limit is so low the app is useless even for a single trip. (Splitwise): "El app funciona bien, pero limita los gastos del viaje. Lo cual la hace inútil en su versión gratuita." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=3369a0f6-b966-43bd-bd5e-fbf4b2a5920f)
- Free version blocks adding expenses entirely after a few entries, making it unusable. (Splitwise): "you can only add 4 transaction per day until app completely blocks you. its a paid app. not a free one." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=7f22c05b-0f67-4deb-a1db-da612c626bba)

Searched: expense splitting app unlimited free entries, shared expense tracker group no paywall, alternative to Splitwise free unlimited expenses, shared expense spreadsheet template hall group, NTU hall expense tracker who owes whom app (appstore, googleplay). Gaps are complaints about competitors, still to be validated with target users.

**Counter-evidence and gaps**

- 145 of 186 authors give no payment signal at all.
- 4 direct competitor(s) already serve this pain: Splitwise, tricount, Splid, Settle Up – Group Expenses.
- No web search results were read; only app stores were checked for competitors.

## #2 Users cannot export their expense data to Excel/PDF/CSV, whether because the feature is missing after payment or was removed.

- Combined **66.48** = evidence **66.48** x fit **1.0** (evidence rank 3, top-5 stability 100%)
- Frequency: 32 of 900 authors in the sample (3.6%); items 32; platforms 1; flags: low_evidence, single_platform
- Payment evidence (authors): already paying 14, say they would pay 0, indirect (workaround / switching) 3, no payment evidence 15
- Scores: frequency 0.76, emotion 0.43, recency 0.40, payment 1.00

**Founder fit (M4)**

- Leanest MVP (hypothesis, not evidence): `web_app` - A mobile-friendly web app for NTU hall students to track shared living expenses and export to CSV/Excel. Users create groups, add expenses, and split costs. One-click export generates a CSV file (Excel-compatible) with all transactions. Built with Flask backend and React frontend, deployed on free-t (native needed: No native OS APIs required; web app suffices for expense tracking and export.)
- Build time: estimated 60 h vs available 80 h (hours/week x 8)

| dimension | score | cited from profile | reasoning |
|---|---|---|---|
| skills | 4/4 | Python, 2 years, built Flask web apps, basic React | Founder has direct experience with Flask and React, exactly the stack needed for this web app. No new learning required. |
| budget | 4/4 | Budget (SGD): 500.0 | MVP can be built with free-tier services (e.g., Heroku free dyno, SQLite) and minimal costs for domain (optional). Budget is more than sufficient. |
| time | 4/4 | Hours per week: 10.0, Available build time: 80 hours | Estimated 60 hours is within the 80-hour available time. Founder can complete within 8 weeks at 10 hours/week. |
| channel | 4/4 | Network: NTU hall Telegram groups (~300 students), NTU Fintech Club | Direct access to target users (NTU hall students) via Telegram groups. Can promote and get feedback easily. |

Missing: No explicit mention of UI/UX design skills, but basic React knowledge may suffice, No mention of database experience, but Flask with SQLite is straightforward

**Evidence (M2/M3)**

- [play_06390b95-cf83-4c27-9b2a-0683804f6f80] "I cannot upload receipts & when I try.. . I get a pop-up stating I need to upgrade to Premium. When I click upgrade to Premium a pop-up states you are already subscribed to Premium. My credit card was charged and I have no access to Piad Premium features." (googleplay, 2022-04-23, emotion 4/5, payment: current_spend) [source](https://play.google.com/store/apps/details?id=cz.destil.settleup&reviewId=06390b95-cf83-4c27-9b2a-0683804f6f80)
- [play_514dcbd6-8ba3-4774-81db-bf9cf03e96ad] "I paid Rs.49 for splid plus to get excel report, but nothing happened after making the payment. Looks like fraud" (googleplay, 2024-03-24, emotion 4/5, payment: current_spend) [source](https://play.google.com/store/apps/details?id=splid.teamturtle.com.splid&reviewId=514dcbd6-8ba3-4774-81db-bf9cf03e96ad)
- [play_1165e659-58df-4253-9078-ee2b38be2300] "I have been using this app for awhile, and decided to purchase it to download Excel files. I don't see any way of actually doing that and developer does not respond to emails." (googleplay, 2025-11-18, emotion 3/5, payment: current_spend) [source](https://play.google.com/store/apps/details?id=splid.teamturtle.com.splid&reviewId=1165e659-58df-4253-9078-ee2b38be2300)
- [play_1e8ef788-3653-4b29-a755-c3b06b0282da] "I paid the fee to get the export to Excel feature, but after the payment, there is no option in the app to export the expenses to Excel." (googleplay, 2026-11-18, emotion 3/5, payment: current_spend) [source](https://play.google.com/store/apps/details?id=splid.teamturtle.com.splid&reviewId=1e8ef788-3653-4b29-a755-c3b06b0282da)
- [play_2c0296ad-3df5-4ba7-952e-3c4f59ef459a] "I upgraded and it didn't work and kept pushing me to purchase premium when I tried to access charts etc" (googleplay, 2026-06-13, emotion 3/5, payment: current_spend) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=2c0296ad-3df5-4ba7-952e-3c4f59ef459a)
- [play_30f5e28f-d5fd-4b2f-8885-31b5e049f03c] "Even after taking the pro subscription it doesn't show option to export to excel and other features" (googleplay, 2025-08-17, emotion 3/5, payment: current_spend) [source](https://play.google.com/store/apps/details?id=splid.teamturtle.com.splid&reviewId=30f5e28f-d5fd-4b2f-8885-31b5e049f03c)
- [play_46a1e1f9-af5b-4c28-ae31-4a09944a7b79] "paid for the upgrade (unlimited groups)...and...nothing. No change no unlimited groups. Emailed Nico / support...no response yet." (googleplay, 2023-09-20, emotion 3/5, payment: current_spend) [source](https://play.google.com/store/apps/details?id=splid.teamturtle.com.splid&reviewId=46a1e1f9-af5b-4c28-ae31-4a09944a7b79)
- [play_593d8320-11f9-40fc-a4a8-aeaebf9f5617] "But I purchased Splid pro to export my expression but there's no button to do that. Please check and help. I've emailed suport but have recieved no responses in 7 days." (googleplay, 2025-03-09, emotion 3/5, payment: current_spend) [source](https://play.google.com/store/apps/details?id=splid.teamturtle.com.splid&reviewId=593d8320-11f9-40fc-a4a8-aeaebf9f5617)

**Competitor scan (M5)**: coverage `insufficient_coverage`, direct 3, substitutes 0, sources googleplay

| competitor | type | price | Multi-currency | Debt settlement | Expense categorization | Edit/change history | Export to CSV | Export to spreadsheet | Export to PDF/Excel | JSON backups | Spending charts | Full history search | source |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Splitwise | direct | Free; in-app purchases $1.48 - $119.99 per item | x | x | x | x | x |  |  | x | x | x | [link](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile) |
| Kittysplit: Bills & cost split | direct | Free basic events; in-app purchases $4.49 per item | x | x | x | x |  | x |  |  |  |  | [link](https://play.google.com/store/apps/details?id=com.kittysplit) |
| Splid | direct | Free; in-app purchases $4.49 per item | x | x |  |  |  |  | x |  |  |  | [link](https://play.google.com/store/apps/details?id=splid.teamturtle.com.splid) |

Filtered out as not serving this pain's core scenario: Daily Expenses 4 ([source](https://play.google.com/store/apps/details?id=com.encodemx.gastosdiarios4))

Differentiation gaps (from 1-2 star competitor reviews):
- none verified

Searched: expense splitting app export CSV Excel, shared expenses tracker mobile web export spreadsheet, alternative to Splitwise export expenses CSV, track shared household expenses spreadsheet template, NTU hall students split expenses app export Excel (googleplay). Gaps are complaints about competitors, still to be validated with target users.

**Counter-evidence and gaps**

- Low evidence: 32 author(s) on 1 platform(s) (needs >= 5 authors on >= 2 platforms).
- All evidence comes from one platform; it may reflect that platform's audience only.
- 3 direct competitor(s) already serve this pain: Splitwise, Kittysplit: Bills & cost split, Splid.
- Competitor search coverage was insufficient (too few queries or sources); competitors may be missing.
- No web search results were read; only app stores were checked for competitors.

## #3 The app miscalculates expense splits and settlement balances, showing incorrect amounts owed or attributing debts to the wrong people.

- Combined **63.98** = evidence **68.25** x fit **0.938** (evidence rank 2, top-5 stability 100%)
- Frequency: 37 of 900 authors in the sample (4.1%); items 38; platforms 2; flags: none
- Payment evidence (authors): already paying 1, say they would pay 0, indirect (workaround / switching) 3, no payment evidence 33
- Scores: frequency 0.79, emotion 0.51, recency 0.55, payment 0.83

**Founder fit (M4)**

- Leanest MVP (hypothesis, not evidence): `telegram_mini_app` - A Telegram Mini App (web-based, Python/Flask backend + React frontend) for NTU hall students to log shared expenses and see a transparent, auditable settlement ledger. Every balance shows the underlying transactions so users can verify correctness manually — directly addressing the 'wrong results /  (native needed: None — expense logging and balance display are pure CRUD + arithmetic, fully doable in a Telegram Mini App / web view.)
- Build time: estimated 70 h vs available 80 h (hours/week x 8)

| dimension | score | cited from profile | reasoning |
|---|---|---|---|
| skills | 4/4 | Python, 2 years, built Flask web apps, basic React | Flask backend + basic React frontend maps directly to a Telegram Mini App. No new stack required; only Telegram WebApp SDK glue, which is lightweight JS. |
| budget | 4/4 | Budget (SGD): 500.0 | Free-tier hosting (Render/Fly) + free Postgres/SQLite + Telegram Bot API cost ~SGD 0-20. Well within SGD 500. |
| time | 3/4 | Hours per week: 10.0; Available build time: 80 hours | ~70h scope fits the 80h window but leaves little buffer for Telegram SDK quirks and testing; tight but feasible if scope stays lean. |
| channel | 4/4 | Network: NTU hall Telegram groups (~300 students), NTU Fintech Club | Telegram Mini App distributes natively inside the exact hall Telegram groups the founder already has access to; zero acquisition friction. |

Missing: No explicit mention of database/hosting experience (minor, free-tier), No prior Telegram Bot/Mini App SDK experience cited, No design/UI skills cited beyond basic React, No stated user-testing or support process for verifying split correctness

**Evidence (M2/M3)**

- [play_97750bed-d03f-49e8-9a23-b87aea165a7d] "I bought the plus version of it and it is giving me wrong results" (googleplay, 2023-12-27, emotion 3/5, payment: current_spend) [source](https://play.google.com/store/apps/details?id=splid.teamturtle.com.splid&reviewId=97750bed-d03f-49e8-9a23-b87aea165a7d)
- [play_69e96732-c7bc-4fb6-953b-890affe19415] "After an unknown point it becomes *100% UNRELIABLE* and makes up that you owe when you don't. I had to create a new tricount to show the correct balance because errors kept piling up." (googleplay, 2026-10-18, emotion 4/5, payment: workaround) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=69e96732-c7bc-4fb6-953b-890affe19415)
- [apple_13811882071] "After calculating manually, I found the total that this app displayed is wrong!" (appstore, 2026-03-03, emotion 3/5, payment: workaround) [source](https://apps.apple.com/sg/app/id458023433?see-all=reviews)
- [apple_14045133426] "Not accurate, do manual count after u key in." (appstore, 2026-05-09, emotion 2/5, payment: workaround) [source](https://apps.apple.com/sg/app/id349866256?see-all=reviews)
- [play_d05508ff-ac37-46db-a360-58d0dcaf55ff] "Bhai nhihayti ghatiya app 25000 ki trip mai 12000 ka ghapla aara hai" (googleplay, 2024-07-25, emotion 5/5, payment: none) [source](https://play.google.com/store/apps/details?id=splid.teamturtle.com.splid&reviewId=d05508ff-ac37-46db-a360-58d0dcaf55ff)
- [play_e093b439-abdc-4f4b-b8e0-c7dbe8202cf1] "app shows the payable amt for each person but doesn't show whom the person is liable.again we need to calculate manually..what is use of app then?!so I hated it..going to uninstall now." (googleplay, 2022-05-06, emotion 5/5, payment: none) [source](https://play.google.com/store/apps/details?id=splid.teamturtle.com.splid&reviewId=e093b439-abdc-4f4b-b8e0-c7dbe8202cf1)
- [play_126d293f-0149-48c1-b9a0-953c8a817998] "when adding everyone’s balances, the total doesn’t equal zero. For an expense-splitting app, that’s a serious issue. I contacted support and only got an AI-generated reply. No real follow-up, no solution. Hard to trust the app when the numbers don’t add up." (googleplay, 2026-09-08, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=126d293f-0149-48c1-b9a0-953c8a817998)
- [play_3e6a5994-7c01-40f1-b31f-d2ab43dccc86] "The user interface and design is trash, and does not do a good job of showing who owes who what. It attempts to, but it is not clear" (googleplay, 2022-02-10, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=cz.destil.settleup&reviewId=3e6a5994-7c01-40f1-b31f-d2ab43dccc86)

**Competitor scan (M5)**: coverage `competitors_found`, direct 4, substitutes 0, sources appstore, googleplay

| competitor | type | price | Flexible expense splitting | Debt simplification / settlement | Multi-currency support | Groups and friendships | Offline and sync | Export and reporting | Multiple payers | Balance tracking | Integrated payments | Expense and IOU tracking | source |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Splitwise | direct | Free; in-app purchases $1.48 - $119.99 per item | x | x | x | x | x | x | x | x | x |  | [link](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile) |
| Settle Up – Group Expenses | direct | Free; in-app purchases $1.21 - $209.98 per item | x | x | x | x | x | x | x |  |  | x | [link](https://play.google.com/store/apps/details?id=cz.destil.settleup) |
| Splid – Split group bills | direct | Free; in-app purchases $4.49 per item | x | x | x | x | x | x |  | x |  |  | [link](https://play.google.com/store/apps/details?id=splid.teamturtle.com.splid) |
| Splitwise | direct | Free | x | x | x | x | x | x | x | x | x |  | [link](https://apps.apple.com/sg/app/splitwise/id458023433?uo=4) |

Differentiation gaps (from 1-2 star competitor reviews):
- Group expense splits are calculated incorrectly, showing wrong amounts owed to members. (Splitwise): "Recently its calculating the group splits correctly. showing the wrong amount that is owed." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=884c1084-95b5-4381-9cb5-ce4fcaabe0b8)
- Settlement balances become unreliable over time, with calculation errors appearing after continued use. (Splitwise): "1 month it was running smoothly after that we are facing lots of issues regarding calculation 🥲..." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=1628cdd8-4b1e-48f3-97b1-919a66e63f11)
- Currency handling and smart bifurcation of shared costs produce confusing, incorrect daily debit/credit entries instead of a simple even split. (Splitwise): "later found out currency issues, smart bifurcation issues and every day a new debit and credit note in it" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=a4752262-cf01-4a53-837a-1fad8bed6ff1)
- No way to settle a balance as forgiven or bad debt, so debts cannot be cleared without recording a payment. (Splitwise): "there should be an option to settle money owed through "Forgive" or "Bad Debt" - currently only allows recording payment to settle." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=f781689c-27b5-4a6f-a61d-181149c8ba63)
- The app's split logic is inconsistent and confusing for families tracking shared bills, repeatedly asking who pays what. (Splitwise): "It keeps trying to ask who is paying what amount and there is too much inconsistency" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=aa2e0ee4-c048-407d-9167-39ebc4b03198)

Searched: expense splitting app group shared expenses, split bill app settlement balance tracker, alternative to Splitwise for shared expenses, shared expenses spreadsheet template manual settlement tracking, app calculates wrong who owes what group expenses (appstore, googleplay). Gaps are complaints about competitors, still to be validated with target users.

**Counter-evidence and gaps**

- 33 of 37 authors give no payment signal at all.
- 4 direct competitor(s) already serve this pain: Splitwise, Settle Up – Group Expenses, Splid – Split group bills, Splitwise.
- No web search results were read; only app stores were checked for competitors.

## #4 Saved expense records fail to persist, disappearing or becoming inaccessible after being added.

- Combined **62.31** = evidence **62.31** x fit **1.0** (evidence rank 4, top-5 stability 100%)
- Frequency: 70 of 900 authors in the sample (7.8%); items 71; platforms 1; flags: low_evidence, single_platform
- Payment evidence (authors): already paying 0, say they would pay 0, indirect (workaround / switching) 2, no payment evidence 68
- Scores: frequency 0.92, emotion 0.54, recency 0.56, payment 0.40

**Founder fit (M4)**

- Leanest MVP (hypothesis, not evidence): `web_app` - Mobile-friendly Flask web app for shared living expense tracking with reliable persistence: users create a group, add expenses (amount, payer, split), and data is stored in SQLite/Postgres with immediate commit and confirmation. Includes simple auth, group invite via link, and a ledger view. No nati (native needed: No native OS APIs required; web app suffices for expense logging and sync.)
- Build time: estimated 60 h vs available 80 h (hours/week x 8)

| dimension | score | cited from profile | reasoning |
|---|---|---|---|
| skills | 4/4 | Python, 2 years, built Flask web apps, basic React | Founder has direct experience with Flask and Python, exactly matching the proposed stack. Basic React can enhance UI if needed, but core MVP can be built with Flask templates. |
| budget | 4/4 | Budget (SGD): 500.0 | MVP can be hosted on free tiers (e.g., Render, Fly.io) with free PostgreSQL, and domain cost ~SGD 15/year. Total well under SGD 500. |
| time | 4/4 | Available build time: 80 hours (hours_per_week * 8 weeks) | Estimated 60 hours fits within 80-hour budget, leaving buffer for testing and iteration. |
| channel | 4/4 | Network: NTU hall Telegram groups (~300 students), NTU Fintech Club | Direct access to target users (students in shared living) via Telegram groups enables quick distribution and feedback. Fintech club can provide additional validation. |

Missing: No explicit mention of database experience, but Flask implies some familiarity; may need to learn basic SQLAlchemy or use SQLite., No mention of deployment experience; may need to learn free-tier hosting setup.

**Evidence (M2/M3)**

- [play_bf03201e-1638-4e7f-9999-ef464a9edf8e] "there have been a lot of bugs recently with all the data keep deleting itself, so frustrating... I filled so many entries and all of sudden, nothing at all. Happened many times already. Not sure I'll continue using it since the app it is not reliable" (googleplay, 2025-05-28, emotion 4/5, payment: switching_intent) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=bf03201e-1638-4e7f-9999-ef464a9edf8e)
- [play_a36baed9-f450-4def-92ea-61707b75058a] "not trustfull. use it 2 months and decided to move to other app. Poor sinchronisation with other users who are in common group of bills and other problems..." (googleplay, 2026-11-16, emotion 3/5, payment: switching_intent) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=a36baed9-f450-4def-92ea-61707b75058a)
- [play_f811a9c1-cb89-4e29-a5e7-9126c847a2bc] "I had to log in again. Trips are visible but all expenses disappeared. This app cannot be trusted and is completely useless. Just a total loss of time." (googleplay, 2026-10-10, emotion 5/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=f811a9c1-cb89-4e29-a5e7-9126c847a2bc)
- [play_10591d76-5c3f-44f5-a449-b01f774fb964] "Expenses were out of sync in my device, so I logged out and in to force refresh it. now it is completely empty and only my partner can see the expenses. unusable." (googleplay, 2026-09-09, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=10591d76-5c3f-44f5-a449-b01f774fb964)
- [play_161f762f-c749-4f5e-8637-16e1c02d3808] "they wiped all my exspenses because i went into one category and backed without editing or saving. ALLL MY EXSPENSES ARE GONE. I am sharing these exspenses with a friend." (googleplay, 2025-07-08, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=161f762f-c749-4f5e-8637-16e1c02d3808)
- [play_561255ef-6e11-4ee9-a021-fb9a1775f09e] "tricounts keep disappearing. app is unusable now." (googleplay, 2026-09-17, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=561255ef-6e11-4ee9-a021-fb9a1775f09e)
- [play_6dfb23f2-b4ea-4f95-abab-b7316b63aec4] "I don't trust this app anymore to accurately keep the state of who paid what, it's synchronisation isn't what it used to be" (googleplay, 2025-07-25, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=6dfb23f2-b4ea-4f95-abab-b7316b63aec4)
- [play_796736ad-c045-4e38-a943-19c064ed86e0] "since a recent update, one of the two tricounts that I have keep disappearing and reappearing randomly! it's important notes that I keep here, it's not tolerable to just lose all the data like this or at least have it inaccessible for a while" (googleplay, 2026-06-14, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=796736ad-c045-4e38-a943-19c064ed86e0)

**Counter-evidence and gaps**

- Low evidence: 70 author(s) on 1 platform(s) (needs >= 5 authors on >= 2 platforms).
- All evidence comes from one platform; it may reflect that platform's audience only.
- No author says they pay or would pay (2 indirect signal(s) only).
- No competitor scan for this pain yet.

## #5 Basic expense entry is gated by forced waits and excessive ads unless users pay for the pro version. (matches your idea)

- Combined **54.82** = evidence **54.82** x fit **1.0** (evidence rank 5, top-5 stability 62%)
- Frequency: 19 of 900 authors in the sample (2.1%); items 19; platforms 2; flags: none
- Payment evidence (authors): already paying 0, say they would pay 0, indirect (workaround / switching) 2, no payment evidence 17
- Scores: frequency 0.65, emotion 0.54, recency 0.59, payment 0.40

**Founder fit (M4)**

- Leanest MVP (hypothesis, not evidence): `telegram_mini_app` - A Telegram Mini App for NTU hall students to split shared living expenses. Users create groups, add expenses, and see balances. No ads, no forced waits, free unlimited entries. Built with Flask backend and React frontend, leveraging existing Telegram groups for distribution. (native needed: No native OS APIs required; Telegram Mini App provides seamless integration with existing Telegram groups and avoids app store friction.)
- Build time: estimated 60 h vs available 80 h (hours/week x 8)

| dimension | score | cited from profile | reasoning |
|---|---|---|---|
| skills | 4/4 | Python, 2 years, built Flask web apps, basic React | Founder has direct experience with Flask and React, which are the core technologies for a Telegram Mini App. No new learning required. |
| budget | 4/4 | Budget (SGD): 500.0 | MVP can be built with free tiers: Telegram Bot API, Flask on free hosting (e.g., Render), and SQLite. Budget is more than sufficient. |
| time | 4/4 | Hours per week: 10.0, Available build time: 80 hours | Estimated 60 hours is within the 80-hour available time. Founder can complete within 8 weeks at 10 hours/week. |
| channel | 4/4 | Network: NTU hall Telegram groups (~300 students), NTU Fintech Club | Direct access to target users via Telegram groups. Can launch and get feedback immediately within existing channels. |

Missing: Telegram Bot API token and setup, Basic UI/UX design for Mini App, User authentication (can use Telegram user ID)

**Evidence (M2/M3)**

- [apple_12190190740] "The ads are long, annoying and the limit is ridiculously low. I’ve switched to using another app instead." (appstore, 2025-01-15, emotion 4/5, payment: switching_intent) [source](https://apps.apple.com/sg/app/id458023433?see-all=reviews)
- [apple_10819022395] "I have to wait 10 seconds looking at a Splitwise Pro advertisement before I can add an expense. Needless to say I'll be looking out for an alternative." (appstore, 2024-01-13, emotion 3/5, payment: switching_intent) [source](https://apps.apple.com/sg/app/id458023433?see-all=reviews)
- [apple_10584941364] "Stupid update with ads I understand there is no free lunch but your limit and wait time is absolutely unreasonable" (appstore, 2023-11-14, emotion 4/5, payment: none) [source](https://apps.apple.com/sg/app/id458023433?see-all=reviews)
- [play_107f5297-34f7-48fa-9487-e46c2becb91a] "was a good ap until u need to wait for each expense u want to put and after a few expenses they force you to pay that's ridiculous for a bit upgraded calculator app" (googleplay, 2026-09-13, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=107f5297-34f7-48fa-9487-e46c2becb91a)
- [play_a2646cf6-f28c-4303-ba91-50c5b8a23e79] "too many ads, limit on adding expenses. this app is not useful unless you buy the pro version. predatory behaviour." (googleplay, 2026-10-18, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=a2646cf6-f28c-4303-ba91-50c5b8a23e79)
- [play_c8c921b7-f00a-4835-b955-9289d0c11512] "App used to be good, now it's completely unusable. Can't do anything without an ad and it stops you from adding expenses after a while." (googleplay, 2026-09-24, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=c8c921b7-f00a-4835-b955-9289d0c11512)
- [apple_10587913783] "ads and transaction limits for basic users - basically forcing to purchase pro." (appstore, 2023-11-15, emotion 3/5, payment: none) [source](https://apps.apple.com/sg/app/id458023433?see-all=reviews)
- [play_016d7075-c4e0-4905-9819-64e5e1e78f93] "they have increased the ads frequency on adding evry single transaction im getting an ad" (googleplay, 2025-09-25, emotion 3/5, payment: none) [source](https://play.google.com/store/apps/details?id=cz.destil.settleup&reviewId=016d7075-c4e0-4905-9819-64e5e1e78f93)

**Counter-evidence and gaps**

- No author says they pay or would pay (2 indirect signal(s) only).
- Rank is sensitive to the score weights: in the top-5 for only 62% of weight variants.
- No competitor scan for this pain yet.
