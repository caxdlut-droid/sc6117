# Startup Validator report (M1-M5)

Generated 2026-12-01 11:09 UTC for session ses_bd7bdee3836c, idea version 1.

## Idea (M1)

- Target customer: NTU hall students who share rent, utilities and groceries
- Problem: They keep fighting over who owes whom, and Splitwise's free tier now caps entries per day
- Solution: A free Telegram Mini App ledger for hall groups with no daily limit

**Evidence check: `supported`.** Collected evidence covers this problem (at least one cluster stating it has no low_evidence flag).

5 cluster(s) state the idea's problem, 194 independent author(s) in total (judged by llm among 24 candidates).

| cluster | relation | evidence score (rank) | authors | flags | pain | why |
|---|---|---|---|---|---|---|
| C001 | same_problem | 78.05 (#1) | 185 | - | Core functionality is restricted behind a paid subscription or free-tier limit, making the app unusable without paying. | Core functionality restricted behind free-tier limits matches the idea's complaint about Splitwise caps. |
| C024 | same_problem | 36.43 (#48) | 5 | no_payment_signal | Users find it confusing to track who paid what and who owes whom, including how suggested balances are derived. | Confusion over who paid what and who owes whom is the idea's core problem. |
| C198 | same_problem | 33.1 (#77) | 1 | low_evidence, single_platform, no_payment_signal | Free tier runs out of splits almost immediately, forcing payment for basic expense-splitting functionality. | Free tier running out of splits is the same free-tier cap problem the idea addresses. |
| C158 | same_problem | 29.51 (#108) | 1 | low_evidence, single_platform, stale, no_payment_signal | Organizing and collecting monthly utility payments from roommates is a nightmare, especially when people owe for months; tracking reimbursements for shared supplies is also annoying. | Collecting shared utility and supply payments from roommates matches the idea's shared-rent/utilities/groceries problem. |
| C046 | same_problem | 26.24 (#142) | 2 | low_evidence, single_platform, no_payment_signal | The free tier limits users to a small number of expense entries per day. | Free-tier daily entry cap is exactly the Splitwise limitation the idea names. |
| C009 | related | 63.65 (#2) | 15 | - | The subscription price is too high because the paid version offers little value or additional features over the free version. | High subscription price is a different monetization complaint than free-tier entry caps. |
| C004 | related | 58.52 (#3) | 25 | - | The app shows incorrect balances and expense splits, so users cannot trust who owes whom and must verify manually. | Incorrect balances causing distrust is a related expense-splitting failure but not the named problem. |
| C002 | related | 57.85 (#4) | 81 | low_evidence, single_platform | Expenses and tricounts fail to appear, sync, or remain accessible, so users cannot reliably view or track their data. | Sync and data-access failures are a different failure than the idea's problem. |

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

- Raw posts: 984; status counts: {'accepted': 839, 'screened_out': 137, 'not_pain_point': 7, 'quote_not_in_source': 1}
- Pain claims with a quote: 840; unsupported (quote not in source, dropped): 1 (0.1%)
- M3 annotations downgraded (evidence phrase not in quote): 3
- M4 fit scores reset (no citation in profile): 0
- M5 prices not verifiable: 0; not published: 0
- Duplicate posts skipped (same text): 0
- Outputs that failed the schema twice (manual review): 0

Weight sensitivity (each weight +/-0.1): top-5 unchanged in 5/8 variants, mean Jaccard 0.875.

## #1 Core functionality is restricted behind a paid subscription or free-tier limit, making the app unusable without paying. (matches your idea)

- Combined **73.17** = evidence **78.05** x fit **0.938** (evidence rank 1, top-5 stability 100%)
- Frequency: 185 of 743 authors in the sample (24.9%); items 187; platforms 3; flags: none
- Payment evidence (authors): already paying 2, say they would pay 8, indirect (workaround / switching) 32, no payment evidence 143
- Scores: frequency 1.00, emotion 0.53, recency 0.49, payment 1.00

**Founder fit (M4)**

- Leanest MVP (hypothesis, not evidence): `telegram_mini_app` - A no-paywall expense splitter for shared living costs: create a group, add members, log expenses with equal/custom splits, and see who owes whom. Runs as a Telegram Mini App (React frontend + Flask API) so NTU hall groups can open it directly from their existing chats with zero install friction. (native needed: None — no native OS APIs needed; Telegram Mini App covers distribution and auth via existing Telegram groups.)
- Build time: estimated 70 h vs available 80 h (hours/week x 8)

| dimension | score | cited from profile | reasoning |
|---|---|---|---|
| skills | 4/4 | Python, 2 years, built Flask web apps, basic React | Flask backend + React frontend is exactly the founder's stack; Telegram Mini App is a webview wrapping the same React app, so no new core language or framework is required. |
| budget | 4/4 | Budget (SGD): 500.0 | Free-tier hosting (Render/Fly), free Postgres/SQLite, and Telegram Bot API cost nothing; SGD 500 comfortably covers a domain and any small hosting overage. |
| time | 3/4 | Hours per week: 10.0; Available build time: 80 hours | ~70h estimate fits within the 80h budget, but Telegram Mini App SDK wiring and split-balance logic add minor learning overhead, leaving little slack. |
| channel | 4/4 | Network: NTU hall Telegram groups (~300 students), NTU Fintech Club | The MVP lives inside Telegram, the exact channel where ~300 NTU hall students already coordinate shared costs; distribution is a direct match with zero acquisition cost. |

Missing: Telegram Bot API / Mini App SDK familiarity (small learning curve), Simple auth/user identity mapping between Telegram and app users, Balance-settlement algorithm design and testing, Basic responsive UI polish for mobile webview

**Evidence (M2/M3)**

- [play_211ca61a-9388-4fce-b8ca-2814302fff5a] "would've paid for pro, but blocking number entries behind a paywall is gross and sleazy" (googleplay, 2025-12-15, emotion 4/5, payment: explicit_wtp) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=211ca61a-9388-4fce-b8ca-2814302fff5a)
- [play_4176b473-1ceb-4cd9-aa12-aca8747c6342] "I got ripped off by paying for it. It worked better before I paid for it than after I paid for it." (googleplay, 2019-11-24, emotion 4/5, payment: current_spend) [source](https://play.google.com/store/apps/details?id=cz.destil.settleup&reviewId=4176b473-1ceb-4cd9-aa12-aca8747c6342)
- [play_cbbf29eb-ee54-4701-bfe8-4b82dd65c9ea] "limits of 3-4 a day is a disaster. I wouldn't even mind paying if it had better OCR capabilities for receipts." (googleplay, 2026-04-08, emotion 4/5, payment: explicit_wtp) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=cbbf29eb-ee54-4701-bfe8-4b82dd65c9ea)
- [apple_10899505696] "but now with the daily limit it’s basically unusable. i’d pay if it was a one-time fee, but asking me to subscribe on an app that’s supposed to help me keep track of a portion of my expenses is just dumb irony." (appstore, 2024-02-03, emotion 3/5, payment: explicit_wtp) [source](https://apps.apple.com/sg/app/id458023433?see-all=reviews)
- [play_160fa648-39ff-469a-b26d-5dc033f04e23] "But some years ago they started making it unusable for free. I know very well the amount of work it goes into developing and operating an app like this. It's non negligible, but not worth €50 per year. Bought it last year as a token of appreciation for so many great years, it was useless." (googleplay, 2026-09-27, emotion 3/5, payment: current_spend) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=160fa648-39ff-469a-b26d-5dc033f04e23)
- [play_171b0f6b-5248-4070-8737-81a0de5241db] "This is a nifty app and I want to like it, but it endlessly nags to to subscribe to it. I'd happily pay a small one-time fee, but a monthly subscription for what you can easily replicate in a spreadsheet in 30 seconds?" (googleplay, 2026-10-09, emotion 3/5, payment: explicit_wtp) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=171b0f6b-5248-4070-8737-81a0de5241db)
- [play_37a18808-9bcc-4dc2-bbea-4c065e213f9d] "but then they put tons of paywalls in the way of it working. if it was such that just one person in a community could pay a yearly amount and then other people who came and went from the community could join for free it would make sense to pay. but if everyone has to pay for it to work it becomes pr" (googleplay, 2026-10-02, emotion 3/5, payment: explicit_wtp) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=37a18808-9bcc-4dc2-bbea-4c065e213f9d)
- [play_5c37f811-165a-4992-9bf1-ef1030c7c959] "4 expenses per day? Common. I'd be ok with a one time payment. But never a subscription." (googleplay, 2026-08-18, emotion 3/5, payment: explicit_wtp) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=5c37f811-165a-4992-9bf1-ef1030c7c959)

**Competitor scan (M5)**: coverage `competitors_found`, direct 3, substitutes 0, sources appstore, googleplay

| competitor | type | price | Expense splitting | Debt settlement / payments | Multi-currency | Offline use | Expense tracking and totals | Export and backups | Unlimited free access | Groups and friendships | Multiple payers | Receipt scanning | source |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Splitwise | direct | Free; in-app purchases $1.48 - $119.99 per item | x | x | x | x | x | x |  | x | x | x | [link](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile) |
| Splid | direct | Free; in-app purchases $4.49 per item | x | x | x | x | x | x |  |  |  |  | [link](https://play.google.com/store/apps/details?id=splid.teamturtle.com.splid) |
| tricount: Split & Settle Bills | direct | 0 SGD | x | x | x | x | x |  | x |  |  |  | [link](https://play.google.com/store/apps/details?id=com.tribab.tricount.android) |

Filtered out as not serving this pain's core scenario: SubShare: Subscription Manager ([source](https://apps.apple.com/sg/app/subshare-subscription-manager/id6794603046?uo=4))

Differentiation gaps (from 1-2 star competitor reviews):
- No flexible pricing tiers for occasional/vacation-only users; only a steep free-to-pro jump exists. (Splitwise): "your jump from free to pro version is very steep. here's a suggestion. have multiple pricing tier, like lite, basic, everyday user and pro for example." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=8095aa38-a967-49d5-a14b-417f45303c9a)
- No one-time payment option; users who would pay once are forced into subscriptions. (Splitwise): "I'd be ok with a one time payment. But never a subscription." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=5c37f811-165a-4992-9bf1-ef1030c7c959)
- No ad-supported free tier that keeps core expense-adding functional. (Splitwise): "I'm fully fine with ad supported free tier, but basic functionality like adding expenses should not be limited" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=7bc02a6c-997e-45b5-83c2-21a1094055b0)
- No option to settle debts via 'Forgive' or 'Bad Debt' rather than only recording a payment. (Splitwise): "there should be an option to settle money owed through "Forgive" or "Bad Debt" - currently only allows recording payment to settle." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=f781689c-27b5-4a6f-a61d-181149c8ba63)
- No way to skip or avoid the 10-second ad delay before adding each expense. (Splitwise): "Now can't even add a single expense without an unskiplable 10s Pro ad." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=7bb9221e-3c3b-40e5-90f2-c2d3b755a5d0)
- No accommodation expense category. (Splitwise): "the categories are a joke. no accommodation category???" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=43f5000b-49a5-42a5-b74c-de5447c76fca)
- No control over Splitwise Pay defaulting for receivers who haven't enabled it. (Splitwise): "The app defaults to letting users pay using Splitwise Pay even if the receiver does not have Splitwise Pay enabled." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=c124e28a-4cb2-40a1-a3fd-1ca56c7e6f79)
- No higher withdrawal limit or faster access to one's own transferred money. (Splitwise): "the new splitwise pay system WON'T let you withdraw more than $2000 of YOUR OWN money unless you wait another week tho." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=1b915a8f-fdc8-42b1-ae1f-1726030fa844)
- No simple, intuitive way to find 'Record a payment'. (Splitwise): "Record a payment is hard to find. These sorts of things should be intuitive." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=b8bfef4a-c010-4052-a999-cd7467c4d81c)
- No simple flat split (expense divided by number of people) without complex bifurcation. (Splitwise): "make it simple....expense divided by number of people." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=a4752262-cf01-4a53-837a-1fad8bed6ff1)

Searched: expense splitting app free no subscription, split bills app unlimited groups free, alternative to Splitwise free, shared household expenses spreadsheet template, NTU hall expense splitter telegram (appstore, googleplay). Gaps are complaints about competitors, still to be validated with target users.

**Counter-evidence and gaps**

- 143 of 185 authors give no payment signal at all.
- 3 direct competitor(s) already serve this pain: Splitwise, Splid, tricount: Split & Settle Bills.
- No web search results were read; only app stores were checked for competitors.

## #2 The subscription price is too high because the paid version offers little value or additional features over the free version.

- Combined **63.65** = evidence **63.65** x fit **1.0** (evidence rank 2, top-5 stability 100%)
- Frequency: 15 of 743 authors in the sample (2.0%); items 15; platforms 2; flags: none
- Payment evidence (authors): already paying 1, say they would pay 3, indirect (workaround / switching) 0, no payment evidence 11
- Scores: frequency 0.60, emotion 0.45, recency 0.47, payment 1.00

**Founder fit (M4)**

- Leanest MVP (hypothesis, not evidence): `web_app` - A mobile-friendly Flask web app for NTU hall students to split shared living costs (rent, utilities, groceries) with a simple ledger, balance summary, and optional Telegram login. Free to use, no paywall, distributed via hall Telegram groups. (native needed: No native OS APIs required; web app suffices for core expense splitting.)
- Build time: estimated 60 h vs available 80 h (hours/week x 8)

| dimension | score | cited from profile | reasoning |
|---|---|---|---|
| skills | 4/4 | Python, 2 years, built Flask web apps, basic React | Founder has direct experience building Flask web apps and basic React, enabling immediate execution with zero new learning. |
| budget | 4/4 | Budget (SGD): 500.0 | MVP can be built with free-tier hosting (e.g., Render, Vercel) and free database (SQLite/PostgreSQL free tier), well within SGD 500. |
| time | 4/4 | Hours per week: 10.0, Available build time: 80 hours | Estimated 60 hours fits comfortably within 80-hour budget, leaving buffer for testing and iteration. |
| channel | 4/4 | Network: NTU hall Telegram groups (~300 students), NTU Fintech Club | Direct access to target users via Telegram groups enables immediate distribution and feedback. |

Missing: No explicit mention of UI/UX design skills; may need to use a template or basic CSS framework., No prior experience with payment integration (not needed for free MVP)., No mention of database experience; but Flask with SQLite is straightforward.

**Evidence (M2/M3)**

- [play_c478e353-d3af-4308-8bde-cd0666c05554] "the costs are out of this world. I am generally not one of these "apps should be free forever" type characters but theyre asking too much for an app like this. I would be happy to pay as needed on trips to help break up costs with people I'm traveling with but that's my only use case. Not worth a fu" (googleplay, 2025-09-01, emotion 4/5, payment: explicit_wtp) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=c478e353-d3af-4308-8bde-cd0666c05554)
- [apple_13221391316] "Not a bad app but wayyyy too expensive. If you made the app and all features available for a year for $10 I would definitely pay for it every year" (appstore, 2025-10-04, emotion 3/5, payment: explicit_wtp) [source](https://apps.apple.com/sg/app/id458023433?see-all=reviews)
- [play_08809afe-d436-4f73-9d66-fab30b5b136a] "I just switched to the pro version and I'm not seeing many upgrades. It's basically the same app features, with unlimited transactions and 2 charts, not worth the money." (googleplay, 2026-04-17, emotion 3/5, payment: current_spend) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=08809afe-d436-4f73-9d66-fab30b5b136a)
- [play_7919a79c-6879-48bb-bbf1-3684f593e7db] "I like the app but in a household of two the price of £20 each is mad. Do I really want to pay that to forgo ads. Not really. Half the price and we've got a deal" (googleplay, 2022-11-19, emotion 3/5, payment: explicit_wtp) [source](https://play.google.com/store/apps/details?id=cz.destil.settleup&reviewId=7919a79c-6879-48bb-bbf1-3684f593e7db)
- [apple_10747328120] "You want me pay for Pro version is your Pro version issit super pro however your Pro same Sht and $60? Per year ?" (appstore, 2023-12-26, emotion 4/5, payment: none) [source](https://apps.apple.com/sg/app/id458023433?see-all=reviews)
- [apple_12478492511] "A sub par app with a very expensive subscription. Not a big deal in feature but sticks you a big monthly bill" (appstore, 2025-03-29, emotion 3/5, payment: none) [source](https://apps.apple.com/sg/app/id458023433?see-all=reviews)
- [apple_14055174617] "Premium is very expensive, limits inputs and does not allow my friends to post multiple expense in a group we share.  It does not connect to my banks as I am based in Asia.  As for the free version, it is far too limited." (appstore, 2026-05-11, emotion 3/5, payment: none) [source](https://apps.apple.com/sg/app/id458023433?see-all=reviews)
- [play_6843bbdb-7be9-4ed0-98f9-04f9e0328593] "2 star for advertisements. Paid subscriptions are just a money gouges, like micro transactions for games." (googleplay, 2017-12-24, emotion 3/5, payment: none) [source](https://play.google.com/store/apps/details?id=cz.destil.settleup&reviewId=6843bbdb-7be9-4ed0-98f9-04f9e0328593)

**Competitor scan (M5)**: coverage `competitors_found`, direct 3, substitutes 0, sources appstore, googleplay

| competitor | type | price | Currency conversion | Debt simplification and settlement | Flexible splitting | Offline access | Receipt scanning and storage | Budgeting and charts | Export and backup | Integrated payments | Recurring bills | History and activity | source |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Splitwise | direct | Free; in-app purchases $1.48 - $119.99 per item | x | x | x | x | x | x | x | x | x | x | [link](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile) |
| Splid | direct | Free; in-app purchases $4.49 per item | x | x | x | x |  | x | x |  |  |  | [link](https://play.google.com/store/apps/details?id=splid.teamturtle.com.splid) |
| tricount | direct | 0 SGD | x | x | x | x | x |  |  |  |  |  | [link](https://play.google.com/store/apps/details?id=com.tribab.tricount.android) |

Filtered out as not serving this pain's core scenario: SubShare: Subscription Manager ([source](https://apps.apple.com/sg/app/subshare-subscription-manager/id6794603046?uo=4))

Differentiation gaps (from 1-2 star competitor reviews):
- Free tier caps daily expense entries, making the app unusable for trips or ongoing tracking without paying. (Splitwise): "There is a daily expense cap of 4. that is crazy. what is this app even for??? you can't use it for vacations with friends with that limit." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=4cf1f1df-7364-4db7-87f2-6c43ce60a59a)
- Core functionality (adding expenses) is paywalled, so the free version cannot perform its main purpose. (Splitwise): "YOU CANNOT PAYWALL BASIC FUNCTIONALITY SUCH AS ADDING EXPENSES!!" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=bfb20b3e-ed5e-4b10-80f9-68a74340603e)
- Unskippable 10-second ads before each expense entry make the free experience painful. (Splitwise): "Now can't even add a single expense without an unskiplable 10s Pro ad." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=7bb9221e-3c3b-40e5-90f2-c2d3b755a5d0)
- No intermediate pricing tier; the jump from free to pro is too steep for occasional users. (Splitwise): "your jump from free to pro version is very steep. here's a suggestion. have multiple pricing tier, like lite, basic, everyday user and pro for example." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=8095aa38-a967-49d5-a14b-417f45303c9a)
- Paid subscription offers no meaningful benefits over the free plan. (Splitwise): "pro did not provide any benefits. ..stick with the free plan" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=cc44a8b5-3e45-474a-bfd8-ea232aa54854)
- Users want a one-time payment option instead of a recurring subscription for a simple expense-splitting tool. (Splitwise): "I'd happily pay a small one-time fee, but a monthly subscription for what you can easily replicate in a spreadsheet in 30 seconds?" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=171b0f6b-5248-4070-8737-81a0de5241db)
- Free tier is so limited it is worse than useless, pushing users to alternatives. (Splitwise): "Free tier is worse than useless." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=f781689c-27b5-4a6f-a61d-181149c8ba63)
- Aggressive upsell pop-ups interrupt usage even for basic tasks. (Splitwise): "IN EVERY CLICK PAGE GO ON UPDATE PRO VERSION." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=1cbfb0e2-12ba-4a12-ac79-57407d7f0833)
- Subscription is required after only a short trial, blocking the whole app. (Splitwise): "requires payment just after 2 days and whole application blocked..." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=b8163043-e400-4c7c-8087-c5c30efa883a)
- Free version limits are so tight that even a single trip cannot be tracked. (Splitwise): "I am on a trip and I can only put in 3 transactions????" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=22d79a90-9ec8-4f61-88ad-fba912254c60)

Searched: expense splitting app free no subscription, shared household bill splitting app free, alternative to Splitwise free, spreadsheet template split rent utilities roommates, how to split rent and utilities with hall mates app (appstore, googleplay). Gaps are complaints about competitors, still to be validated with target users.

**Counter-evidence and gaps**

- 11 of 15 authors give no payment signal at all.
- 3 direct competitor(s) already serve this pain: Splitwise, Splid, tricount.
- No web search results were read; only app stores were checked for competitors.

## #3 Expenses and tricounts fail to appear, sync, or remain accessible, so users cannot reliably view or track their data.

- Combined **57.85** = evidence **57.85** x fit **1.0** (evidence rank 4, top-5 stability 88%)
- Frequency: 81 of 743 authors in the sample (10.9%); items 85; platforms 1; flags: low_evidence, single_platform
- Payment evidence (authors): already paying 0, say they would pay 0, indirect (workaround / switching) 1, no payment evidence 80
- Scores: frequency 0.95, emotion 0.52, recency 0.55, payment 0.20

**Founder fit (M4)**

- Leanest MVP (hypothesis, not evidence): `telegram_mini_app` - A dead-simple shared expense ledger for NTU hall groups: create a group, add expenses (payer, amount, split among members), and always see a reliable, server-authoritative balance. Built as a Telegram Mini App (React frontend + Flask API + SQLite/Postgres) so it lives where hall groups already chat, (native needed: No native OS APIs needed; Telegram Mini App + web stack covers auth, notifications, and group distribution.)
- Build time: estimated 60 h vs available 80 h (hours/week x 8)

| dimension | score | cited from profile | reasoning |
|---|---|---|---|
| skills | 4/4 | Python, 2 years, built Flask web apps, basic React | Flask backend + basic React frontend maps directly to a Telegram Mini App; no new core stack required, only light Telegram WebApp SDK wiring. |
| budget | 4/4 | Budget (SGD): 500.0 | Free-tier hosting (Render/Fly) + free Postgres/SQLite and Telegram Bot API fit well under SGD 500; only minor domain/hosting costs. |
| time | 4/4 | Available build time: 80 hours (hours_per_week * 8 weeks) | ~60h estimate for a single-source-of-truth ledger with group balances fits comfortably within the 80h window at 10h/week. |
| channel | 4/4 | Network: NTU hall Telegram groups (~300 students), NTU Fintech Club | Direct access to ~300 students already in Telegram hall groups is an ideal zero-cost distribution channel for a Telegram Mini App. |

Missing: Telegram Bot token / Mini App setup experience, Basic auth/user identity handling within Telegram WebApp, Simple debt-settlement algorithm (minimize transfers), Lightweight UI polish for mobile webview

**Evidence (M2/M3)**

- [play_a36baed9-f450-4def-92ea-61707b75058a] "not trustfull. use it 2 months and decided to move to other app. Poor sinchronisation with other users who are in common group of bills and other problems..." (googleplay, 2026-11-16, emotion 3/5, payment: switching_intent) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=a36baed9-f450-4def-92ea-61707b75058a)
- [play_f811a9c1-cb89-4e29-a5e7-9126c847a2bc] "I had to log in again. Trips are visible but all expenses disappeared. This app cannot be trusted and is completely useless. Just a total loss of time." (googleplay, 2026-10-10, emotion 5/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=f811a9c1-cb89-4e29-a5e7-9126c847a2bc)
- [play_10591d76-5c3f-44f5-a449-b01f774fb964] "Expenses were out of sync in my device, so I logged out and in to force refresh it. now it is completely empty and only my partner can see the expenses. unusable." (googleplay, 2026-09-09, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=10591d76-5c3f-44f5-a449-b01f774fb964)
- [play_561255ef-6e11-4ee9-a021-fb9a1775f09e] "tricounts keep disappearing. app is unusable now." (googleplay, 2026-09-17, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=561255ef-6e11-4ee9-a021-fb9a1775f09e)
- [play_6c09d74a-dfe2-4c08-ad8c-a17e896f45cd] "The tricount never updates. I do not see spends added by others. Base currency can not be update after account creation. Still a terrible product. Completely unusable" (googleplay, 2026-07-27, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=6c09d74a-dfe2-4c08-ad8c-a17e896f45cd)
- [play_74a8fa4c-6ae3-4e79-a5e9-f8778892b488] "app doesn't load on a Sunday evening. Invest in servers. not being able to use the app after a weekend with friends makes the app useless" (googleplay, 2026-11-15, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=74a8fa4c-6ae3-4e79-a5e9-f8778892b488)
- [play_796736ad-c045-4e38-a943-19c064ed86e0] "since a recent update, one of the two tricounts that I have keep disappearing and reappearing randomly! it's important notes that I keep here, it's not tolerable to just lose all the data like this or at least have it inaccessible for a while" (googleplay, 2026-06-14, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=796736ad-c045-4e38-a943-19c064ed86e0)
- [play_7d96bfb5-f422-4225-bb06-82f06077346c] "Totally messed up all the transactions. - members account got mixed up - profile pictures got mixed up - transactions hot mixed" (googleplay, 2026-05-19, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=7d96bfb5-f422-4225-bb06-82f06077346c)

**Competitor scan (M5)**: coverage `insufficient_coverage`, direct 4, substitutes 0, sources googleplay

| competitor | type | price | Offline access and sync | Expense and IOU tracking | Splitting and multiple payers | Debt settlement | Multi-currency | Export and backup | Group sharing and access | Balances and totals | Notifications and history | Recurring and categorization | source |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Splitwise | direct | Free; in-app purchases $1.48 - $119.99 per item | x | x | x | x | x | x | x | x | x | x | [link](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile) |
| Splid | direct | Free; in-app purchases $4.49 per item | x | x | x | x | x | x | x |  |  |  | [link](https://play.google.com/store/apps/details?id=splid.teamturtle.com.splid) |
| tricount | direct | 0 SGD | x | x | x | x | x |  |  | x |  |  | [link](https://play.google.com/store/apps/details?id=com.tribab.tricount.android) |
| Settle Up – Group Expenses | direct | Free; in-app purchases $1.21 - $209.98 per item | x | x | x | x | x | x | x |  | x | x | [link](https://play.google.com/store/apps/details?id=cz.destil.settleup) |

Differentiation gaps (from 1-2 star competitor reviews):
- No way to add more than a few expenses per day without paying, making the app unusable for real trips or month-end splitting. (Splitwise): "then after 4 expenses, YOU CAN NO LONGER ADD ANY. There is a daily expense cap of 4." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=4cf1f1df-7364-4db7-87f2-6c43ce60a59a)
- Unskippable 10-second ad before each expense entry blocks basic data entry. (Splitwise): "Now can't even add a single expense without an unskiplable 10s Pro ad." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=7bb9221e-3c3b-40e5-90f2-c2d3b755a5d0)
- Daily expense limit is consumed even when no expense is actually added. (Splitwise): "Daily expense limit is deducted even if you don't add an expense." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=17034d8f-266a-4dc2-a747-b84b4d422694)
- Group split calculations show wrong amounts owed, so users cannot trust their balances. (Splitwise): "Recently its calculating the group splits correctly. showing the wrong amount that is owed." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=884c1084-95b5-4381-9cb5-ce4fcaabe0b8)
- Calculations break down after about a month of use, making tracked data unreliable. (Splitwise): "1 month it was running smoothly after that we are facing lots of issues regarding calculation" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=1628cdd8-4b1e-48f3-97b1-919a66e63f11)
- No option to settle or forgive a debt without recording an actual payment, leaving balances stuck. (Splitwise): "there should be an option to settle money owed through "Forgive" or "Bad Debt" - currently only allows recording payment to settle." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=f781689c-27b5-4a6f-a61d-181149c8ba63)
- Payments sent through the app get stuck or expire, so users cannot access money they are owed. (Splitwise): "multiple folks unable to get their payments after thinking everything is settled up. Extra time added for funding transfers and a bunch of expired payments that are hard to access." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=a69945b7-d35f-4f7f-bfd2-7ed18b33628e)
- Withdrawal of one's own money is capped per week, blocking access to settled funds. (Splitwise): "only allowing me to transfer $800 of my own money into my bank account a week. It's my money, why can't I access it?" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=b93820d1-4859-44d1-ac38-4d134bdb88d0)
- App defaults to its own payment method even when the receiver has not enabled it, causing failed settlements. (Splitwise): "The app defaults to letting users pay using Splitwise Pay even if the receiver does not have Splitwise Pay enabled." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=c124e28a-4cb2-40a1-a3fd-1ca56c7e6f79)
- Currency and smart-bifurcation issues make expense tracking more complex than a simple split. (Splitwise): "later found out currency issues, smart bifurcation issues and every day a new debit and credit note in it" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=a4752262-cf01-4a53-837a-1fad8bed6ff1)
- Interface becomes confusing and unlabeled on small screens during active events, preventing reliable tracking. (Splitwise): "things are not clearly labelled or set out while an event is going on and trying to get things worked out on a normal phone screen" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=7132a346-9582-4eb3-8c94-9c6e2b5aeb82)
- Recording a payment is hard to find, so users cannot easily update settled balances. (Splitwise): "Record a payment is hard to find. These sorts of things should be intuitive." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=b8bfef4a-c010-4052-a999-cd7467c4d81c)
- No accommodation category, so travel expenses cannot be categorized correctly. (Splitwise): "the categories are a joke. no accommodation category???" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=43f5000b-49a5-42a5-b74c-de5447c76fca)
- Free tier is so limited that users cannot complete a trip without hitting paywalls. (Splitwise): "I am on a trip and I can only put in 3 transactions???? I might as well calculate on a pen and paper" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=22d79a90-9ec8-4f61-88ad-fba912254c60)
- App becomes slow and has a steep learning curve, hindering reliable data entry. (Splitwise): "slow operation and. huge learning curve to set up and work" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=afce49a6-6ed5-450d-89a8-04596a1be119)

Searched: shared expense tracker app group split bills, telegram mini app expense splitting group, alternative to Splitwise for group expenses, shared expense spreadsheet template hall group, expenses not syncing tricount missing data (googleplay). Gaps are complaints about competitors, still to be validated with target users.

**Counter-evidence and gaps**

- Low evidence: 81 author(s) on 1 platform(s) (needs >= 5 authors on >= 2 platforms).
- All evidence comes from one platform; it may reflect that platform's audience only.
- No author says they pay or would pay (1 indirect signal(s) only).
- Rank is sensitive to the score weights: in the top-5 for only 88% of weight variants.
- 4 direct competitor(s) already serve this pain: Splitwise, Splid, tricount, Settle Up – Group Expenses.
- Competitor search coverage was insufficient (too few queries or sources); competitors may be missing.
- No web search results were read; only app stores were checked for competitors.

## #4 Users who pay for the premium upgrade are still blocked from premium features and repeatedly prompted to purchase again.

- Combined **56.1** = evidence **56.1** x fit **1.0** (evidence rank 5, top-5 stability 75%)
- Frequency: 3 of 743 authors in the sample (0.4%); items 3; platforms 1; flags: low_evidence, single_platform, stale
- Payment evidence (authors): already paying 3, say they would pay 0, indirect (workaround / switching) 0, no payment evidence 0
- Scores: frequency 0.30, emotion 0.67, recency 0.27, payment 1.00

**Founder fit (M4)**

- Leanest MVP (hypothesis, not evidence): `web_app` - A simple web app for splitting shared living expenses among NTU hall students. Users create groups, add expenses, and see who owes whom. Includes a 'premium' toggle that unlocks receipt uploads and charts, with a mock payment flow that immediately activates premium features and shows a clear 'alread (native needed: No native OS APIs required; web app suffices for expense tracking and receipt uploads via browser file input.)
- Build time: estimated 60 h vs available 80 h (hours/week x 8)

| dimension | score | cited from profile | reasoning |
|---|---|---|---|
| skills | 4/4 | Python, 2 years, built Flask web apps, basic React | Founder has direct experience building Flask web apps and basic React, which are exactly the skills needed for this MVP. No new learning required. |
| budget | 4/4 | Budget (SGD): 500.0 | MVP can be built with free-tier services (e.g., Heroku free dyno, SQLite, free file storage) and minimal costs for domain (if needed). $500 is more than sufficient. |
| time | 4/4 | Hours per week: 10.0, Available build time: 80 hours | Estimated 60 hours is well within the 80-hour budget. Founder can complete within 8 weeks at 10 hours/week. |
| channel | 4/4 | Network: NTU hall Telegram groups (~300 students), NTU Fintech Club | Founder has direct access to target users (NTU hall students) via Telegram groups, enabling immediate distribution and feedback. |

Missing: No explicit mention of payment gateway integration experience, but mock payment is sufficient for MVP validation., No mention of UI/UX design skills, but basic React knowledge should suffice for a simple interface.

**Evidence (M2/M3)**

- [play_06390b95-cf83-4c27-9b2a-0683804f6f80] "I cannot upload receipts & when I try.. . I get a pop-up stating I need to upgrade to Premium. When I click upgrade to Premium a pop-up states you are already subscribed to Premium. My credit card was charged and I have no access to Piad Premium features." (googleplay, 2022-04-23, emotion 4/5, payment: current_spend) [source](https://play.google.com/store/apps/details?id=cz.destil.settleup&reviewId=06390b95-cf83-4c27-9b2a-0683804f6f80)
- [play_fa5a5416-5c96-4d60-970b-fac1eb4917dd] "i updated to premium, but can't transfer from free to Premium and no one answered my inquiry. Still don't have what I paid for." (googleplay, 2022-08-03, emotion 4/5, payment: current_spend) [source](https://play.google.com/store/apps/details?id=cz.destil.settleup&reviewId=fa5a5416-5c96-4d60-970b-fac1eb4917dd)
- [play_2c0296ad-3df5-4ba7-952e-3c4f59ef459a] "I upgraded and it didn't work and kept pushing me to purchase premium when I tried to access charts etc" (googleplay, 2026-06-13, emotion 3/5, payment: current_spend) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=2c0296ad-3df5-4ba7-952e-3c4f59ef459a)

**Counter-evidence and gaps**

- Low evidence: 3 author(s) on 1 platform(s) (needs >= 5 authors on >= 2 platforms).
- All evidence comes from one platform; it may reflect that platform's audience only.
- Most evidence is older than 2 years.
- Rank is sensitive to the score weights: in the top-5 for only 75% of weight variants.
- No competitor scan for this pain yet.

## #5 The app shows incorrect balances and expense splits, so users cannot trust who owes whom and must verify manually.

- Combined **54.86** = evidence **58.52** x fit **0.938** (evidence rank 3, top-5 stability 100%)
- Frequency: 25 of 743 authors in the sample (3.4%); items 27; platforms 2; flags: none
- Payment evidence (authors): already paying 0, say they would pay 0, indirect (workaround / switching) 4, no payment evidence 21
- Scores: frequency 0.71, emotion 0.46, recency 0.67, payment 0.50

**Founder fit (M4)**

- Leanest MVP (hypothesis, not evidence): `telegram_mini_app` - A Telegram Mini App (web-based, Python/Flask backend + React frontend) for NTU hall groups to log shared expenses and see a transparent, auditable balance ledger. Every split shows its math step-by-step so users can verify trust instantly; no hidden sync, single source of truth per group. (native needed: None — Telegram Mini App runs on web tech the founder already knows and reaches the ~300-student NTU hall Telegram groups directly.)
- Build time: estimated 70 h vs available 80 h (hours/week x 8)

| dimension | score | cited from profile | reasoning |
|---|---|---|---|
| skills | 4/4 | Python, 2 years, built Flask web apps, basic React | Flask backend + React frontend for a Telegram Mini App maps directly onto existing stack; Telegram WebApp SDK is a thin JS wrapper, no new core learning. |
| budget | 4/4 | Budget (SGD): 500.0 | Free-tier hosting (Render/Fly), free Telegram Bot API, and SQLite/Postgres free tier keep costs well under SGD 500; only a domain (~SGD 15) is optional. |
| time | 3/4 | Hours per week: 10.0; Available build time: 80 hours | ~70h scope fits within 80h, but Telegram Mini App SDK + transparent split-math UI adds minor learning; tight but feasible with disciplined scope. |
| channel | 4/4 | Network: NTU hall Telegram groups (~300 students), NTU Fintech Club | Direct distribution via existing Telegram groups where the Mini App lives natively; Fintech Club gives secondary validation and beta testers. |

Missing: No explicit prior experience with Telegram Bot API / Mini App SDK, No stated design/UI skills for trust-building ledger visualization, No mention of payment settlement integrations (PayNow) if users want to settle debts, No existing user base or waitlist beyond the ~300-student network

**Evidence (M2/M3)**

- [play_69e96732-c7bc-4fb6-953b-890affe19415] "After an unknown point it becomes *100% UNRELIABLE* and makes up that you owe when you don't. I had to create a new tricount to show the correct balance because errors kept piling up." (googleplay, 2026-10-18, emotion 4/5, payment: workaround) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=69e96732-c7bc-4fb6-953b-890affe19415)
- [apple_13811882071] "After calculating manually, I found the total that this app displayed is wrong!" (appstore, 2026-03-03, emotion 3/5, payment: workaround) [source](https://apps.apple.com/sg/app/id458023433?see-all=reviews)
- [apple_14045133426] "Not accurate, do manual count after u key in." (appstore, 2026-05-09, emotion 3/5, payment: workaround) [source](https://apps.apple.com/sg/app/id349866256?see-all=reviews)
- [play_ad0e0e66-3d76-4774-82c0-e9c4bee432a7] "Tomorrow i check the app again, it says i owe some more, even though nobody added nothing since i paid my share. Stupid and a waste of time, both times I manually had to check the expenses because the app is not capable of working properly." (googleplay, 2026-07-31, emotion 3/5, payment: workaround) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=ad0e0e66-3d76-4774-82c0-e9c4bee432a7)
- [play_0613f2dd-d755-4609-8c2f-d49c935414fe] "the app has a problem with synchronization!! it shows very wrong balances! it doesn't split the expenses correctly. it doesn't work." (googleplay, 2026-08-01, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=0613f2dd-d755-4609-8c2f-d49c935414fe)
- [play_366692b0-c5cd-4d03-bd04-cf3157ffb287] "A algunos del grupo les dice que X le debe a Y €Z, pero a otros les muestra cosas completamente distintas. Nada hace sentido. Hemos hecho un lío en nuestro grupo de amigos porque la App está pesimamente diseñada" (googleplay, 2026-08-12, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=366692b0-c5cd-4d03-bd04-cf3157ffb287)
- [play_d64c4e3b-8e11-49e7-a321-7b9866fa1217] "There is a glitch in this app...wrong calculations of split expenses. dont download it" (googleplay, 2026-09-05, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=d64c4e3b-8e11-49e7-a321-7b9866fa1217)
- [play_0836c1bf-cd94-40e3-a21b-b4c72e84eabe] "Older version was good. Newer UI is very complex to use. Even there is balance mis-match in newer version." (googleplay, 2017-11-09, emotion 3/5, payment: none) [source](https://play.google.com/store/apps/details?id=cz.destil.settleup&reviewId=0836c1bf-cd94-40e3-a21b-b4c72e84eabe)

**Counter-evidence and gaps**

- No author says they pay or would pay (4 indirect signal(s) only).
- No competitor scan for this pain yet.

## #13 Users find it confusing to track who paid what and who owes whom, including how suggested balances are derived. (matches your idea)

- Combined **34.15** = evidence **36.43** x fit **0.938** (evidence rank 48, top-5 stability 0%)
- Frequency: 5 of 743 authors in the sample (0.7%); items 5; platforms 2; flags: no_payment_signal
- Payment evidence (authors): already paying 0, say they would pay 0, indirect (workaround / switching) 0, no payment evidence 5
- Scores: frequency 0.39, emotion 0.45, recency 0.68, payment 0.00

**Founder fit (M4)**

- Leanest MVP (hypothesis, not evidence): `telegram_mini_app` - A Telegram Mini App (web-based, Flask + React) for NTU hall groups: log shared expenses, see a plain-language 'who owes whom' ledger with a transparent breakdown showing exactly which expenses produce each suggested balance. No opaque debt-simplification; every balance is expandable to its source ex (native needed: None — Telegram Mini App runs on web stack; no native OS APIs needed.)
- Build time: estimated 70 h vs available 80 h (hours/week x 8)

| dimension | score | cited from profile | reasoning |
|---|---|---|---|
| skills | 4/4 | Python, 2 years, built Flask web apps, basic React | Flask backend + React frontend directly matches the Mini App stack; Telegram WebApp SDK is a thin JS wrapper, minimal new learning. |
| budget | 4/4 | Budget (SGD): 500.0 | Free-tier hosting (Render/Fly) + free Telegram Bot API + SQLite keeps costs near zero, well within SGD 500. |
| time | 3/4 | Available build time: 80 hours (hours_per_week * 8 weeks) | ~70h estimate fits within 80h, but leaves little buffer for Telegram SDK quirks and testing; tight but feasible. |
| channel | 4/4 | Network: NTU hall Telegram groups (~300 students), NTU Fintech Club | Distribution is native to Telegram groups the founder already owns; Mini App installs in one tap inside existing chats. |

Missing: Telegram Bot/Mini App SDK experience (small learning curve), User testing plan to validate balance-transparency UX, Basic auth/data persistence design for multi-group use

**Evidence (M2/M3)**

- [play_f249d7b8-ff76-4d1b-bd9e-e9968b1a0a26] "soooo freaking complicated. invites arguments and inequality, then makes it impossible to get paid. not super cool" (googleplay, 2026-09-20, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=f249d7b8-ff76-4d1b-bd9e-e9968b1a0a26)
- [apple_13974082229] "Super confusing and complicated, hard to track what pay what who pay who, why make things complicated, last time function is better." (appstore, 2026-04-19, emotion 3/5, payment: none) [source](https://apps.apple.com/sg/app/id458023433?see-all=reviews)
- [apple_14107214873] "we turned on the “Simply debt” function which made everything very confusing and even caused some minor disagreement in the group" (appstore, 2026-05-26, emotion 3/5, payment: none) [source](https://apps.apple.com/sg/app/id458023433?see-all=reviews)
- [play_593b46b2-a442-48a9-bbea-1c5d0a43fed5] "awkward to finally settle up and understand who owes what" (googleplay, 2025-09-27, emotion 2/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=593b46b2-a442-48a9-bbea-1c5d0a43fed5)
- [play_5d484abf-b765-4dd3-bceb-708cfc91c1fb] "the final simplified suggested balance sometimes is a little confusing. It would be nice that the suggested balance has the detail of the expenses that conform it, and the people involved in the simplification chain so anybody can track the origin of their debt." (googleplay, 2026-06-13, emotion 2/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=5d484abf-b765-4dd3-bceb-708cfc91c1fb)

**Counter-evidence and gaps**

- No author says they pay or would pay (0 indirect signal(s) only).
- Rank is sensitive to the score weights: in the top-5 for only 0% of weight variants.
- No competitor scan for this pain yet.
