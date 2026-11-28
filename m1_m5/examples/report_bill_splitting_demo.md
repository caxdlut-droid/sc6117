# Startup Validator report (M1-M5)

> Example output of a real run (Nov 2026): 984 public posts and app reviews (Hacker News, Google Play and App Store reviews of Splitwise, Tricount, Settle Up), DeepSeek `deepseek-chat`, BGE embeddings. The founder profile is a made-up demo profile. Regenerate with `uv run python run.py report`.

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
- M5 prices not verifiable: 0; not published: 2
- Outputs that failed the schema twice (manual review): 0

Weight sensitivity (each weight +/-0.1): top-5 unchanged in 2/8 variants, mean Jaccard 0.75.

## #1 Core functionality is restricted behind a paid subscription or free-tier limit, making the app unusable without paying.

- Combined **73.22** = evidence **78.1** x fit **0.938** (evidence rank 1, top-5 stability 100%)
- Authors 185 / items 187 / platforms 3; flags: none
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

- [play_211ca61a-9388-4fce-b8ca-2814302fff5a] "would've paid for pro, but blocking number entries behind a paywall is gross and sleazy" (googleplay, emotion 4/5, payment: explicit_wtp) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=211ca61a-9388-4fce-b8ca-2814302fff5a)
- [play_4176b473-1ceb-4cd9-aa12-aca8747c6342] "I got ripped off by paying for it. It worked better before I paid for it than after I paid for it." (googleplay, emotion 4/5, payment: current_spend) [source](https://play.google.com/store/apps/details?id=cz.destil.settleup&reviewId=4176b473-1ceb-4cd9-aa12-aca8747c6342)
- [play_cbbf29eb-ee54-4701-bfe8-4b82dd65c9ea] "limits of 3-4 a day is a disaster. I wouldn't even mind paying if it had better OCR capabilities for receipts." (googleplay, emotion 4/5, payment: explicit_wtp) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=cbbf29eb-ee54-4701-bfe8-4b82dd65c9ea)
- [apple_10899505696] "but now with the daily limit it’s basically unusable. i’d pay if it was a one-time fee, but asking me to subscribe on an app that’s supposed to help me keep track of a portion of my expenses is just dumb irony." (appstore, emotion 3/5, payment: explicit_wtp) [source](https://apps.apple.com/sg/app/id458023433?see-all=reviews)
- [play_160fa648-39ff-469a-b26d-5dc033f04e23] "But some years ago they started making it unusable for free. I know very well the amount of work it goes into developing and operating an app like this. It's non negligible, but not worth €50 per year. Bought it last year as a token of appreciation for so many great years, it was useless." (googleplay, emotion 3/5, payment: current_spend) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=160fa648-39ff-469a-b26d-5dc033f04e23)
- [play_171b0f6b-5248-4070-8737-81a0de5241db] "This is a nifty app and I want to like it, but it endlessly nags to to subscribe to it. I'd happily pay a small one-time fee, but a monthly subscription for what you can easily replicate in a spreadsheet in 30 seconds?" (googleplay, emotion 3/5, payment: explicit_wtp) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=171b0f6b-5248-4070-8737-81a0de5241db)
- [play_37a18808-9bcc-4dc2-bbea-4c065e213f9d] "but then they put tons of paywalls in the way of it working. if it was such that just one person in a community could pay a yearly amount and then other people who came and went from the community could join for free it would make sense to pay. but if everyone has to pay for it to work it becomes pr" (googleplay, emotion 3/5, payment: explicit_wtp) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=37a18808-9bcc-4dc2-bbea-4c065e213f9d)
- [play_5c37f811-165a-4992-9bf1-ef1030c7c959] "4 expenses per day? Common. I'd be ok with a one time payment. But never a subscription." (googleplay, emotion 3/5, payment: explicit_wtp) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=5c37f811-165a-4992-9bf1-ef1030c7c959)

**Competitor scan (M5)**: coverage `competitors_found`, direct 4, substitutes 0, sources appstore, googleplay

| competitor | type | price | Expense splitting | Multi-currency | Debt settlement | Offline access | Balances and totals | Groups and friends | Export and backup | Receipt scanning | Unlimited free access | Multiple payers | source |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Splitwise | direct | Free; in-app purchases $1.48 - $119.99 per item | x | x | x | x | x | x | x | x |  | x | [link](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile) |
| Splid – Split group bills | direct | Free; in-app purchases $4.49 per item | x | x | x | x | x | x | x |  |  |  | [link](https://play.google.com/store/apps/details?id=splid.teamturtle.com.splid) |
| tricount: Split & Settle Bills | direct | 0 SGD | x | x | x | x | x |  |  | x | x |  | [link](https://play.google.com/store/apps/details?id=com.tribab.tricount.android) |
| SubShare: Subscription Manager | direct | not published (unverified) | x |  |  |  |  |  |  |  |  |  | [link](https://apps.apple.com/sg/app/subshare-subscription-manager/id6794603046?uo=4) |

Differentiation gaps (from 1-2 star competitor reviews):
- Free tier caps daily expense entries, making the app unusable for trips or ongoing tracking without paying. (Splitwise): "this has become unusable. After two expenses, you need to wait 10 seconds after hitting add expense before you can add another. as if it is a YouTube skip add button. then after 4 expenses, YOU CAN NO LONGER ADD ANY. There is a daily expense cap of 4." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=4cf1f1df-7364-4db7-87f2-6c43ce60a59a)
- Core function of adding expenses is paywalled, so the free version cannot perform its main purpose. (Splitwise): "YOU CANNOT PAYWALL BASIC FUNCTIONALITY SUCH AS ADDING EXPENSES!!" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=bfb20b3e-ed5e-4b10-80f9-68a74340603e)
- Unskippable 10-second ad before each expense entry adds forced delay to basic use. (Splitwise): "Now can't even add a single expense without an unskiplable 10s Pro ad." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=7bb9221e-3c3b-40e5-90f2-c2d3b755a5d0)
- Free tier is so limited that users switch to alternatives rather than pay. (Splitwise): "The free version is far too limited. Switched to Sesterce instead." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=6d58aab7-5bac-4585-8e7b-c8e62432306d)
- No affordable middle-ground pricing; jump from free to pro is too steep for occasional users. (Splitwise): "your jump from free to pro version is very steep. here's a suggestion. have multiple pricing tier, like lite, basic, everyday user and pro for example." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=8095aa38-a967-49d5-a14b-417f45303c9a)
- Users want a one-time payment option instead of a recurring subscription for basic use. (Splitwise): "I'd happily pay a small one-time fee, but a monthly subscription for what you can easily replicate in a spreadsheet in 30 seconds?" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=171b0f6b-5248-4070-8737-81a0de5241db)
- App blocks usage entirely after a few days unless user pays. (Splitwise): "very bad application.. requires payment just after 2 days and whole application blocked..." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=b8163043-e400-4c7c-8087-c5c30efa883a)
- Free tier limit is so low that even a single trip cannot be tracked. (Splitwise): "Works fine but has such a tiny daily limit to put in expenses. I am on a trip and I can only put in 3 transactions????" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=22d79a90-9ec8-4f61-88ad-fba912254c60)
- Pro subscription provides no perceived benefit over free plan, so paying feels pointless. (Splitwise): "pro did not provide any benefits. ..stick with the free plan" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=cc44a8b5-3e45-474a-bfd8-ea232aa54854)
- Aggressive upsell prompts interrupt every page/click. (Splitwise): "NOT SUGGEST. IN EVERY CLICK PAGE GO ON UPDATE PRO VERSION." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=1cbfb0e2-12ba-4a12-ac79-57407d7f0833)

## #2 The subscription price is too high because the paid version offers little value or additional features over the free version.

- Combined **69.89** = evidence **69.89** x fit **1.0** (evidence rank 2, top-5 stability 100%)
- Authors 15 / items 15 / platforms 2; flags: none
- Scores: frequency 0.81, emotion 0.45, recency 0.47, payment 1.00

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

- [play_c478e353-d3af-4308-8bde-cd0666c05554] "the costs are out of this world. I am generally not one of these "apps should be free forever" type characters but theyre asking too much for an app like this. I would be happy to pay as needed on trips to help break up costs with people I'm traveling with but that's my only use case. Not worth a fu" (googleplay, emotion 4/5, payment: explicit_wtp) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=c478e353-d3af-4308-8bde-cd0666c05554)
- [apple_13221391316] "Not a bad app but wayyyy too expensive. If you made the app and all features available for a year for $10 I would definitely pay for it every year" (appstore, emotion 3/5, payment: explicit_wtp) [source](https://apps.apple.com/sg/app/id458023433?see-all=reviews)
- [play_08809afe-d436-4f73-9d66-fab30b5b136a] "I just switched to the pro version and I'm not seeing many upgrades. It's basically the same app features, with unlimited transactions and 2 charts, not worth the money." (googleplay, emotion 3/5, payment: current_spend) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=08809afe-d436-4f73-9d66-fab30b5b136a)
- [play_7919a79c-6879-48bb-bbf1-3684f593e7db] "I like the app but in a household of two the price of £20 each is mad. Do I really want to pay that to forgo ads. Not really. Half the price and we've got a deal" (googleplay, emotion 3/5, payment: explicit_wtp) [source](https://play.google.com/store/apps/details?id=cz.destil.settleup&reviewId=7919a79c-6879-48bb-bbf1-3684f593e7db)
- [apple_10747328120] "You want me pay for Pro version is your Pro version issit super pro however your Pro same Sht and $60? Per year ?" (appstore, emotion 4/5, payment: none) [source](https://apps.apple.com/sg/app/id458023433?see-all=reviews)
- [apple_12478492511] "A sub par app with a very expensive subscription. Not a big deal in feature but sticks you a big monthly bill" (appstore, emotion 3/5, payment: none) [source](https://apps.apple.com/sg/app/id458023433?see-all=reviews)
- [apple_14055174617] "Premium is very expensive, limits inputs and does not allow my friends to post multiple expense in a group we share.  It does not connect to my banks as I am based in Asia.  As for the free version, it is far too limited." (appstore, emotion 3/5, payment: none) [source](https://apps.apple.com/sg/app/id458023433?see-all=reviews)
- [play_6843bbdb-7be9-4ed0-98f9-04f9e0328593] "2 star for advertisements. Paid subscriptions are just a money gouges, like micro transactions for games." (googleplay, emotion 3/5, payment: none) [source](https://play.google.com/store/apps/details?id=cz.destil.settleup&reviewId=6843bbdb-7be9-4ed0-98f9-04f9e0328593)

**Competitor scan (M5)**: coverage `competitors_found`, direct 4, substitutes 0, sources appstore, googleplay

| competitor | type | price | Free core splitting | Multi-currency | Debt settlement | Offline access | Expense tracking | Export and backup | Recurring bills and alerts | Collaboration and notifications | Premium-only features | No-cost unlimited use | source |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Splitwise | direct | Free; in-app purchases $1.48 - $119.99 per item | x | x | x | x | x | x | x | x | x |  | [link](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile) |
| Splid | direct | Free; in-app purchases $4.49 per item | x | x | x | x | x | x |  | x |  |  | [link](https://play.google.com/store/apps/details?id=splid.teamturtle.com.splid) |
| tricount: Split & Settle Bills | direct | 0 SGD | x | x | x | x | x |  |  |  |  | x | [link](https://play.google.com/store/apps/details?id=com.tribab.tricount.android) |
| SubShare: Subscription Manager | direct | not published (unverified) |  |  |  |  |  |  | x |  |  |  | [link](https://apps.apple.com/sg/app/subshare-subscription-manager/id6794603046?uo=4) |

Differentiation gaps (from 1-2 star competitor reviews):
- Free tier caps daily expense entries, making the app unusable for real trips or ongoing tracking. (Splitwise): "There is a daily expense cap of 4. that is crazy. what is this app even for??? you can't use it for vacations with friends with that limit." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=4cf1f1df-7364-4db7-87f2-6c43ce60a59a)
- Core functionality (adding expenses) is paywalled, so the paid tier offers no meaningful upgrade—just removal of artificial limits. (Splitwise): "YOU CANNOT PAYWALL BASIC FUNCTIONALITY SUCH AS ADDING EXPENSES!! If you want premium features such as auto sync whatever sure, the MAIN point is to add expenses." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=bfb20b3e-ed5e-4b10-80f9-68a74340603e)
- Users report the Pro/paid version provides no additional benefits over free, so the subscription price is unjustified. (Splitwise): "pro did not provide any benefits. ..stick with the free plan" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=cc44a8b5-3e45-474a-bfd8-ea232aa54854)
- No intermediate or one-time pricing tier; the jump from free to subscription is too steep for occasional users. (Splitwise): "your jump from free to pro version is very steep. here's a suggestion. have multiple pricing tier, like lite, basic, everyday user and pro for example." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=8095aa38-a967-49d5-a14b-417f45303c9a)
- Users want a one-time payment option instead of a recurring subscription for a simple expense-splitting tool. (Splitwise): "I'd happily pay a small one-time fee, but a monthly subscription for what you can easily replicate in a spreadsheet in 30 seconds?" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=171b0f6b-5248-4070-8737-81a0de5241db)
- Forced 10-second ads before each expense entry add friction that the paid tier only removes, not improves. (Splitwise): "Now can't even add a single expense without an unskiplable 10s Pro ad. On top of that, you can't add more than 4 expenses a day on the free tier." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=7bb9221e-3c3b-40e5-90f2-c2d3b755a5d0)
- Free tier is so limited that the app is effectively unusable without paying, yet paying still feels like poor value. (Splitwise): "Im all about paying and support but not when it's rendering the free version useless." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=c975a023-1371-4f30-9a40-16452e4f8e79)
- Annual-only subscription model doesn't fit pay-as-you-use travelers, driving users away. (Splitwise): "instead of a "pay as you use", annual subscription has made me stop using it." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=0661d3d0-21da-42d5-ab63-af088c6fdae8)
- Aggressive upselling and paywall prompts interrupt basic use, making the paid upgrade feel like extortion rather than value. (Splitwise): "Good software which is enshittifying itself to push users to go premium. Now you can only add 3 or so expenses per day." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=6acf056f-7aea-40d0-b4dc-0fe1b3b30c4f)
- No ad-supported free tier option; users would accept ads instead of a subscription if core features stayed free. (Splitwise): "I'm fully fine with ad supported free tier, but basic functionality like adding expenses should not be limited" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=7bc02a6c-997e-45b5-83c2-21a1094055b0)

## #3 The app shows incorrect balances and expense splits, so users cannot trust who owes whom and must verify manually.

- Combined **61.76** = evidence **65.88** x fit **0.938** (evidence rank 3, top-5 stability 100%)
- Authors 25 / items 27 / platforms 2; flags: none
- Scores: frequency 0.95, emotion 0.46, recency 0.67, payment 0.50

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

- [play_69e96732-c7bc-4fb6-953b-890affe19415] "After an unknown point it becomes *100% UNRELIABLE* and makes up that you owe when you don't. I had to create a new tricount to show the correct balance because errors kept piling up." (googleplay, emotion 4/5, payment: workaround) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=69e96732-c7bc-4fb6-953b-890affe19415)
- [apple_13811882071] "After calculating manually, I found the total that this app displayed is wrong!" (appstore, emotion 3/5, payment: workaround) [source](https://apps.apple.com/sg/app/id458023433?see-all=reviews)
- [apple_14045133426] "Not accurate, do manual count after u key in." (appstore, emotion 3/5, payment: workaround) [source](https://apps.apple.com/sg/app/id349866256?see-all=reviews)
- [play_ad0e0e66-3d76-4774-82c0-e9c4bee432a7] "Tomorrow i check the app again, it says i owe some more, even though nobody added nothing since i paid my share. Stupid and a waste of time, both times I manually had to check the expenses because the app is not capable of working properly." (googleplay, emotion 3/5, payment: workaround) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=ad0e0e66-3d76-4774-82c0-e9c4bee432a7)
- [play_0613f2dd-d755-4609-8c2f-d49c935414fe] "the app has a problem with synchronization!! it shows very wrong balances! it doesn't split the expenses correctly. it doesn't work." (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=0613f2dd-d755-4609-8c2f-d49c935414fe)
- [play_366692b0-c5cd-4d03-bd04-cf3157ffb287] "A algunos del grupo les dice que X le debe a Y €Z, pero a otros les muestra cosas completamente distintas. Nada hace sentido. Hemos hecho un lío en nuestro grupo de amigos porque la App está pesimamente diseñada" (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=366692b0-c5cd-4d03-bd04-cf3157ffb287)
- [play_d64c4e3b-8e11-49e7-a321-7b9866fa1217] "There is a glitch in this app...wrong calculations of split expenses. dont download it" (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=d64c4e3b-8e11-49e7-a321-7b9866fa1217)
- [play_0836c1bf-cd94-40e3-a21b-b4c72e84eabe] "Older version was good. Newer UI is very complex to use. Even there is balance mis-match in newer version." (googleplay, emotion 3/5, payment: none) [source](https://play.google.com/store/apps/details?id=cz.destil.settleup&reviewId=0836c1bf-cd94-40e3-a21b-b4c72e84eabe)

**Competitor scan (M5)**: coverage `competitors_found`, direct 4, substitutes 0, sources appstore, googleplay

| competitor | type | price | Flexible expense splitting | Balance calculation and overview | Debt settlement / payments | Multi-currency | Offline mode | Groups and sharing | Export and backup | Expense tracking and history | Multiple payers | Recurring expenses | source |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Splitwise | direct | Free; in-app purchases $1.48 - $119.99 per item | x | x | x | x | x | x | x | x | x | x | [link](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile) |
| Splid | direct | Free; in-app purchases $4.49 per item | x | x | x | x | x | x | x |  |  |  | [link](https://play.google.com/store/apps/details?id=splid.teamturtle.com.splid) |
| tricount: Split & Settle Bills | direct | 0 SGD | x | x | x | x | x |  |  | x |  |  | [link](https://play.google.com/store/apps/details?id=com.tribab.tricount.android) |
| Banana Split - Bill & Expenses | direct | Free (Premium subscription available; price shown in app) | x | x | x | x |  | x | x | x | x | x | [link](https://apps.apple.com/sg/app/banana-split-bill-expenses/id497258676?uo=4) |

Differentiation gaps (from 1-2 star competitor reviews):
- Balance calculations are wrong, so users cannot trust who owes whom and must verify manually. (Splitwise): "Recently its calculating the group splits correctly. showing the wrong amount that is owed." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=884c1084-95b5-4381-9cb5-ce4fcaabe0b8)
- Calculations break down after a period of use, making owed amounts unreliable. (Splitwise): "1 month it was running smoothly after that we are facing lots of issues regarding calculation 🥲..." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=1628cdd8-4b1e-48f3-97b1-919a66e63f11)
- Currency and split logic are confusing and inconsistent, so users cannot trust the resulting balances. (Splitwise): "later found out currency issues, smart bifurcation issues and every day a new debit and credit note in it" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=a4752262-cf01-4a53-837a-1fad8bed6ff1)
- Inconsistent prompts about who pays what make splits unclear for families tracking bills. (Splitwise): "It keeps trying to ask who is paying what amount and there is too much inconsistency" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=aa2e0ee4-c048-407d-9167-39ebc4b03198)
- No way to settle a balance as forgiven/bad debt, so owed amounts cannot be cleared without recording a fake payment. (Splitwise): "there should be an option to settle money owed through "Forgive" or "Bad Debt" - currently only allows recording payment to settle." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=f781689c-27b5-4a6f-a61d-181149c8ba63)
- Payment attempts fail or silently only change the recorded balance, leaving users unsure what was actually settled. (Splitwise): "every attempt I made to pay my shares were met with messages saying that no money would be sent and that the change was only to the balance recorded in the app" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=64ef41c4-4fa6-4aa6-aae1-f4b40498a797)
- Settlements fail to reach recipients, so users who think they are settled up still owe or are owed money. (Splitwise): "Splitwise Pay has been a huge pain with multiple folks unable to get their payments after thinking everything is settled up." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=a69945b7-d35f-4f7f-bfd2-7ed18b33628e)
- Payment defaults to Splitwise Pay even when the receiver has not enabled it, causing settlement confusion. (Splitwise): "The app defaults to letting users pay using Splitwise Pay even if the receiver does not have Splitwise Pay enabled." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=c124e28a-4cb2-40a1-a3fd-1ca56c7e6f79)
- On small screens, owed amounts and event details are not clearly laid out, making it hard to work out who owes whom. (Splitwise): "things are not clearly labelled or set out while an event is going on and trying to get things worked out on a normal phone screen" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=7132a346-9582-4eb3-8c94-9c6e2b5aeb82)
- The app is too complicated and invites arguments and inequality over shared expenses. (Splitwise): "soooo freaking complicated. invites arguments and inequality, then makes it impossible to get paid." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=f249d7b8-ff76-4d1b-bd9e-e9968b1a0a26)

## #4 Expenses and tricounts fail to appear, sync, or remain accessible, so users cannot reliably view or track their data.

- Combined **59.26** = evidence **59.26** x fit **1.0** (evidence rank 4, top-5 stability 75%)
- Authors 81 / items 85 / platforms 1; flags: low_evidence, single_platform
- Scores: frequency 1.00, emotion 0.52, recency 0.56, payment 0.20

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

- [play_a36baed9-f450-4def-92ea-61707b75058a] "not trustfull. use it 2 months and decided to move to other app. Poor sinchronisation with other users who are in common group of bills and other problems..." (googleplay, emotion 3/5, payment: switching_intent) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=a36baed9-f450-4def-92ea-61707b75058a)
- [play_f811a9c1-cb89-4e29-a5e7-9126c847a2bc] "I had to log in again. Trips are visible but all expenses disappeared. This app cannot be trusted and is completely useless. Just a total loss of time." (googleplay, emotion 5/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=f811a9c1-cb89-4e29-a5e7-9126c847a2bc)
- [play_10591d76-5c3f-44f5-a449-b01f774fb964] "Expenses were out of sync in my device, so I logged out and in to force refresh it. now it is completely empty and only my partner can see the expenses. unusable." (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=10591d76-5c3f-44f5-a449-b01f774fb964)
- [play_561255ef-6e11-4ee9-a021-fb9a1775f09e] "tricounts keep disappearing. app is unusable now." (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=561255ef-6e11-4ee9-a021-fb9a1775f09e)
- [play_6c09d74a-dfe2-4c08-ad8c-a17e896f45cd] "The tricount never updates. I do not see spends added by others. Base currency can not be update after account creation. Still a terrible product. Completely unusable" (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=6c09d74a-dfe2-4c08-ad8c-a17e896f45cd)
- [play_74a8fa4c-6ae3-4e79-a5e9-f8778892b488] "app doesn't load on a Sunday evening. Invest in servers. not being able to use the app after a weekend with friends makes the app useless" (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=74a8fa4c-6ae3-4e79-a5e9-f8778892b488)
- [play_796736ad-c045-4e38-a943-19c064ed86e0] "since a recent update, one of the two tricounts that I have keep disappearing and reappearing randomly! it's important notes that I keep here, it's not tolerable to just lose all the data like this or at least have it inaccessible for a while" (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=796736ad-c045-4e38-a943-19c064ed86e0)
- [play_7d96bfb5-f422-4225-bb06-82f06077346c] "Totally messed up all the transactions. - members account got mixed up - profile pictures got mixed up - transactions hot mixed" (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=7d96bfb5-f422-4225-bb06-82f06077346c)

**Competitor scan (M5)**: coverage `competitors_found`, direct 4, substitutes 0, sources appstore, googleplay

| competitor | type | price | Offline access and sync | Expense entry and splitting | Multi-currency support | Settlement and balances | Group sharing and collaboration | Data export and backup | Receipts and attachments | Activity history and notifications | Recurring and categorized expenses | Restore and recovery | source |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Splitwise | direct | Free; in-app purchases $1.48 - $119.99 per item | x | x | x | x | x | x | x | x | x | x | [link](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile) |
| Splid | direct | Free; in-app purchases $4.49 per item | x | x | x | x | x | x |  |  |  |  | [link](https://play.google.com/store/apps/details?id=splid.teamturtle.com.splid) |
| tricount | direct | 0 SGD | x | x | x | x |  |  | x |  |  |  | [link](https://play.google.com/store/apps/details?id=com.tribab.tricount.android) |
| Settle Up – Group Expenses | direct | Free; in-app purchases $1.21 - $209.98 per item | x | x | x | x | x | x | x | x | x |  | [link](https://play.google.com/store/apps/details?id=cz.destil.settleup) |

Differentiation gaps (from 1-2 star competitor reviews):
- Expense entry is blocked by a daily cap, so users cannot log all their transactions during trips or busy periods. (Splitwise): "then after 4 expenses, YOU CAN NO LONGER ADD ANY. There is a daily expense cap of 4." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=4cf1f1df-7364-4db7-87f2-6c43ce60a59a)
- A forced 10-second ad delay before each expense entry makes adding expenses slow and frustrating. (Splitwise): "Now can't even add a single expense without an unskiplable 10s Pro ad." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=7bb9221e-3c3b-40e5-90f2-c2d3b755a5d0)
- Group split calculations show incorrect amounts owed, so users cannot trust the balances they see. (Splitwise): "Recently its calculating the group splits correctly. showing the wrong amount that is owed." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=884c1084-95b5-4381-9cb5-ce4fcaabe0b8)
- Calculations break down after a month of use, making tracked data unreliable. (Splitwise): "1 month it was running smoothly after that we are facing lots of issues regarding calculation" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=1628cdd8-4b1e-48f3-97b1-919a66e63f11)
- Users cannot access their own money after settling because of withdrawal limits and expired payments. (Splitwise): "but only allowing me to transfer $800 of my own money into my bank account a week. It's my money, why can't I access it?" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=b93820d1-4859-44d1-ac38-4d134bdb88d0)
- Payments fail to reach recipients even when users think everything is settled. (Splitwise): "Splitwise Pay has been a huge pain with multiple folks unable to get their payments after thinking everything is settled up." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=a69945b7-d35f-4f7f-bfd2-7ed18b33628e)
- Payment attempts fail with messages that no money will be sent, leaving balances unresolved. (Splitwise): "every attempt I made to pay my shares were met with messages saying that no money would be sent and that the change was only to the balance recorded in the app." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=64ef41c4-4fa6-4aa6-aae1-f4b40498a797)
- No way to settle a debt as forgiven or bad debt, forcing users to record a payment that did not happen. (Splitwise): "there should be an option to settle money owed through "Forgive" or "Bad Debt" - currently only allows recording payment to settle." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=f781689c-27b5-4a6f-a61d-181149c8ba63)
- Currency and smart bifurcation issues make expense tracking confusing and error-prone. (Splitwise): "later found out currency issues, smart bifurcation issues and every day a new debit and credit note in it" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=a4752262-cf01-4a53-837a-1fad8bed6ff1)
- The interface is too complex and unclear on small screens, making it hard to view and work out expenses during an event. (Splitwise): "things are not clearly labelled or set out while an event is going on and trying to get things worked out on a normal phone screen" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=7132a346-9582-4eb3-8c94-9c6e2b5aeb82)
- Recording a payment is hard to find, so users struggle to update balances. (Splitwise): "Record a payment is hard to find. These sorts of things should be intuitive." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=b8bfef4a-c010-4052-a999-cd7467c4d81c)
- Missing expense categories (e.g., accommodation) prevent users from properly tracking trip costs. (Splitwise): "the categories are a joke. no accommodation category???" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=43f5000b-49a5-42a5-b74c-de5447c76fca)

## #5 Users who pay for the premium upgrade are still blocked from premium features and repeatedly prompted to purchase again.

- Combined **59.23** = evidence **59.23** x fit **1.0** (evidence rank 5, top-5 stability 50%)
- Authors 3 / items 3 / platforms 1; flags: low_evidence, single_platform, stale
- Scores: frequency 0.40, emotion 0.67, recency 0.27, payment 1.00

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

- [play_06390b95-cf83-4c27-9b2a-0683804f6f80] "I cannot upload receipts & when I try.. . I get a pop-up stating I need to upgrade to Premium. When I click upgrade to Premium a pop-up states you are already subscribed to Premium. My credit card was charged and I have no access to Piad Premium features." (googleplay, emotion 4/5, payment: current_spend) [source](https://play.google.com/store/apps/details?id=cz.destil.settleup&reviewId=06390b95-cf83-4c27-9b2a-0683804f6f80)
- [play_fa5a5416-5c96-4d60-970b-fac1eb4917dd] "i updated to premium, but can't transfer from free to Premium and no one answered my inquiry. Still don't have what I paid for." (googleplay, emotion 4/5, payment: current_spend) [source](https://play.google.com/store/apps/details?id=cz.destil.settleup&reviewId=fa5a5416-5c96-4d60-970b-fac1eb4917dd)
- [play_2c0296ad-3df5-4ba7-952e-3c4f59ef459a] "I upgraded and it didn't work and kept pushing me to purchase premium when I tried to access charts etc" (googleplay, emotion 3/5, payment: current_spend) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=2c0296ad-3df5-4ba7-952e-3c4f59ef459a)
