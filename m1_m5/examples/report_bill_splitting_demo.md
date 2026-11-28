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
- M5 prices not verifiable: 0; not published: 1
- Outputs that failed the schema twice (manual review): 0

Weight sensitivity (each weight +/-0.1): top-5 unchanged in 2/8 variants, mean Jaccard 0.75.

## #1 The subscription price is too high because the paid version offers little value or additional features over the free version.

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

## #2 The app shows incorrect balances and expense splits, so users cannot trust who owes whom and must verify manually.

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

| competitor | type | price | Flexible expense splitting | Debt settlement / payments | Multi-currency | Balance overviews | Offline mode | Export options | Expense tracking and categorization | Cloud sync and backup | Recurring and scheduled bills | Multiple payers | source |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Splitwise | direct | Free; in-app purchases $1.48 - $119.99 per item | x | x | x | x | x | x | x | x | x | x | [link](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile) |
| Splid | direct | Free; in-app purchases $4.49 per item | x | x | x | x | x | x |  |  |  |  | [link](https://play.google.com/store/apps/details?id=splid.teamturtle.com.splid) |
| tricount: Split & Settle Bills | direct | 0 SGD | x | x | x | x | x |  | x |  |  |  | [link](https://play.google.com/store/apps/details?id=com.tribab.tricount.android) |
| Money Tracker - Expense & Budget | direct | Free; in-app purchases $4.48 - $36.90 per item | x | x | x |  |  | x | x | x | x |  | [link](https://play.google.com/store/apps/details?id=com.freeman.moneymanager) |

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

## #3 Expenses and tricounts fail to appear, sync, or remain accessible, so users cannot reliably view or track their data.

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

## #4 The app's interface is confusing and unintuitive, making navigation and task completion difficult for users.

- Combined **56.4** = evidence **56.4** x fit **1.0** (evidence rank 7, top-5 stability 0%)
- Authors 15 / items 35 / platforms 2; flags: none
- Scores: frequency 0.81, emotion 0.52, recency 0.46, payment 0.40

**Founder fit (M4)**

- Leanest MVP (hypothesis, not evidence): `telegram_mini_app` - A dead-simple shared-expense ledger for NTU hall groups: create a group, add members, log expenses with one tap, and see a single clear 'who owes who' settlement line. No accounts, no clutter — launched inside the Telegram groups the founder already owns. Mobile-friendly, minimal UI focused on clari (native needed: None — no native OS APIs needed; Telegram Mini App + web backend covers all functionality.)
- Build time: estimated 60 h vs available 80 h (hours/week x 8)

| dimension | score | cited from profile | reasoning |
|---|---|---|---|
| skills | 4/4 | Python, 2 years, built Flask web apps, basic React | Flask backend + basic React frontend maps directly onto a Telegram Mini App (web view). No new stack required; only minor Telegram WebApp SDK wiring. |
| budget | 4/4 | Budget (SGD): 500.0 | Free-tier hosting (Render/Fly) + free Postgres/SQLite + Telegram Bot API cost ~SGD 0-20. Well within SGD 500. |
| time | 4/4 | Available build time: 80 hours (hours_per_week * 8 weeks) | Lean ledger scope (~60h) fits comfortably under the 80h budget, leaving buffer for Telegram SDK and UI polish. |
| channel | 4/4 | Network: NTU hall Telegram groups (~300 students), NTU Fintech Club | Distribution is native to the product: launch the bot directly in the ~300-student hall Telegram groups and demo at NTU Fintech Club for feedback and referrals. |

Missing: Telegram Bot token / Mini App setup experience (minor, well-documented), Simple auth/user identity mapping within Telegram groups, Basic settlement algorithm (debt simplification) design, Free-tier DB choice and persistence plan

**Evidence (M2/M3)**

- [play_f06298fc-de57-4b3e-8421-54aa572487b9] "Like many many others I liked the app before the UI was changed. It's really super annoying. Uninstalling this now and switching to other cost split app..." (googleplay, emotion 3/5, payment: switching_intent) [source](https://play.google.com/store/apps/details?id=cz.destil.settleup&reviewId=f06298fc-de57-4b3e-8421-54aa572487b9)
- [play_f0d38c73-ab9f-4fa3-9a0b-39b538ba50da] "switched from Splitwise. UI is unintuitive and confusing." (googleplay, emotion 3/5, payment: switching_intent) [source](https://play.google.com/store/apps/details?id=cz.destil.settleup&reviewId=f0d38c73-ab9f-4fa3-9a0b-39b538ba50da)
- [play_3e6a5994-7c01-40f1-b31f-d2ab43dccc86] "The user interface and design is trash, and does not do a good job of showing who owes who what. It attempts to, but it is not clear" (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=cz.destil.settleup&reviewId=3e6a5994-7c01-40f1-b31f-d2ab43dccc86)
- [play_6c8a8f5a-8208-4150-ae8a-edc47b785b96] "too difficult to maneuver around the app for seniors. I couldn't figure how to pay with Venmo and had to use my bank account which is defeating the purpose of using Venmo. Now, I'm pissed." (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=6c8a8f5a-8208-4150-ae8a-edc47b785b96)
- [play_7132a346-9582-4eb3-8c94-9c6e2b5aeb82] "As soon as things are on a small screen and things start getting busy, this turns into the worst app in the world. things are not clearly labelled or set out while an event is going on and trying to get things worked out on a normal phone screen, (Pixel9), is no longer possible." (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=7132a346-9582-4eb3-8c94-9c6e2b5aeb82)
- [play_9df01076-6708-4945-a99b-007b8581d6cf] "How on God's green Earth do you use this thing?!!? Super annoyed!!!!" (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=cz.destil.settleup&reviewId=9df01076-6708-4945-a99b-007b8581d6cf)
- [play_bd57b250-266f-46dd-bb0b-648efa450350] "it us s to be simple but some update fkedup everything and made confusing. deleted and not coming back again." (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=bd57b250-266f-46dd-bb0b-648efa450350)
- [apple_13526484904] "But the UI is not well designed. There's no effective visual hierarchy and just creates a lot of clutter and confusion." (appstore, emotion 3/5, payment: none) [source](https://apps.apple.com/sg/app/id458023433?see-all=reviews)

**Competitor scan (M5)**: coverage `competitors_found`, direct 4, substitutes 0, sources appstore, googleplay

| competitor | type | price | Flexible expense splitting | Multi-currency support | Debt settlement / payments | Data export | Offline access | Group sharing and access | Expense tracking and categorization | Premium subscription features | Backup and sync | Notifications and activity | source |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Splid | direct | Free; in-app purchases $4.49 per item | x | x | x | x | x | x | x |  |  |  | [link](https://play.google.com/store/apps/details?id=splid.teamturtle.com.splid) |
| Splitwise | direct | Free; in-app purchases $1.48 - $119.99 per item | x | x | x | x | x |  | x | x | x | x | [link](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile) |
| Settle Up – Group Expenses | direct | Free; in-app purchases $1.21 - $209.98 per item | x | x | x | x | x | x | x | x | x | x | [link](https://play.google.com/store/apps/details?id=cz.destil.settleup) |
| Split Bills | direct | Free; in-app purchases $1.98 - $1.99 per item | x |  |  |  |  | x |  |  |  |  | [link](https://play.google.com/store/apps/details?id=com.jwang123.splitbills) |

Differentiation gaps (from 1-2 star competitor reviews):
- Paid Plus subscription does not deliver the promised export-to-Excel feature, and support is unresponsive (Splid): "I paid the fee to get the export to Excel feature, but after the payment, there is no option in the app to export the expenses to Excel." [source](https://play.google.com/store/apps/details?id=splid.teamturtle.com.splid&reviewId=1e8ef788-3653-4b29-a755-c3b06b0282da)
- Export option disappeared after paying for Plus, making the paid tier feel like a scam (Splid): "When I paid for plus Subscription the features to export expenses vanished somehow and I am not able to find it anywhere." [source](https://play.google.com/store/apps/details?id=splid.teamturtle.com.splid&reviewId=dd7d8025-27c5-4ae1-a16f-307ec77145a8)
- Free tier is too restrictive: only two groups allowed, forcing payment for basic use (Splid): "You can only create two groups. It should have been the first thing they should write about. Waste of time!" [source](https://play.google.com/store/apps/details?id=splid.teamturtle.com.splid&reviewId=7e861520-ff1a-4792-b234-7d8d04225162)
- Group members must each buy a license to collaborate, making the paid model costly for a group (Splid): "you can not create more than one group properly, even if group member has already purchased Splid license for a year. That is frustrating. That means everyone has to purchase license." [source](https://play.google.com/store/apps/details?id=splid.teamturtle.com.splid&reviewId=0ea51c29-b07c-4e34-ad48-cb3344c94448)
- Users cannot keep old groups on the free version, forcing payment just to retain past data (Splid): "really it would be nice to be able to keep old groups with the free version, just to remember our times with our gf trip. but noooo we have to pay.. this is cheap man:(" [source](https://play.google.com/store/apps/details?id=splid.teamturtle.com.splid&reviewId=beb77edf-3075-47d5-b0e3-cff2dd77054b)
- Paid users still lack export to PDF/Excel, so the subscription value is not delivered (Splid): "Export to pdf or excel option seems to be missing even with splid plus now. pls fix this." [source](https://play.google.com/store/apps/details?id=splid.teamturtle.com.splid&reviewId=35e2162f-d43c-4433-b18c-cf748e61dd25)
- Paid account cannot be restored on a new phone, so paying users lose access and data (Splid): "can not login to the same paid account, when I change my phone. And no replies from feedback team. So dont buy the paid version." [source](https://play.google.com/store/apps/details?id=splid.teamturtle.com.splid&reviewId=434cd9b5-81c1-41f5-98f5-77a246eb532b)
- No response from support after paying, leaving paid users unable to use purchased features (Splid): "I need support to export my data to Excel. i paid for the plus option and it is not providing that option. I have emailed customer support twice, but have not received feedback." [source](https://play.google.com/store/apps/details?id=splid.teamturtle.com.splid&reviewId=94b2c8f1-58b1-4469-bf2a-14440f3e2884)
- Pro subscription does not unlock the advertised export and other features (Splid): "Even after taking the pro subscription it doesn't show option to export to excel and other features" [source](https://play.google.com/store/apps/details?id=splid.teamturtle.com.splid&reviewId=30f5e28f-d5fd-4b2f-8885-31b5e049f03c)
- Export option was removed from the paid Plus tier (Splid): "Export option was removed from splid plus." [source](https://play.google.com/store/apps/details?id=splid.teamturtle.com.splid&reviewId=a36f3cc5-603b-4226-8d1c-26c67e49be5b)
- Users question why a fee is charged at all given the app's limited value (Splid): "why have fee" [source](https://play.google.com/store/apps/details?id=splid.teamturtle.com.splid&reviewId=280758dc-9e9b-47ae-bd85-d65b93dbfe22)
- Paid export feature unavailable and support ignores emails, pushing users to competitors (Splid): "Even after paying additional features like exporting to excel is not available. I dropped an email to owner for support no response at all. I suggest to use other apps.." [source](https://play.google.com/store/apps/details?id=splid.teamturtle.com.splid&reviewId=ab748e46-5f4f-4377-ad35-f5da233b20d1)
- Paid user cannot find the export feature they paid for and wants a refund (Splid): "I have been using this app for awhile, and decided to purchase it to download Excel files. I don't see any way of actually doing that and developer does not respond to emails." [source](https://play.google.com/store/apps/details?id=splid.teamturtle.com.splid&reviewId=1165e659-58df-4253-9078-ee2b38be2300)
- Export option no longer available, undermining the paid subscription (Splid): "why is the export option not available anymore." [source](https://play.google.com/store/apps/details?id=splid.teamturtle.com.splid&reviewId=ace8d818-9e2f-4b1a-b564-1a4b849697b9)
- Free group limit is lower than competing apps, making the paid restriction feel unfair (Splid): "I can only create 2 groups without paying. Other apps allow more." [source](https://play.google.com/store/apps/details?id=splid.teamturtle.com.splid&reviewId=daaa5827-278a-4efa-8a02-4aaecf0cc37f)
- Free version's two-group cap blocks importing existing groups, forcing payment (Splid): "I like it a lot.. but 2 groups is :/ kinda sad, I can't import 5 different groups i had previously cause it wouldn't let me in free version." [source](https://play.google.com/store/apps/details?id=splid.teamturtle.com.splid&reviewId=feadba36-4b18-4656-af5c-181bac4016ec)
- Paid export feature missing and support unresponsive, eroding trust in the subscription (Splid): "Where are share and export options? Previously, I had 5 star review but since developer is not responding, have changed it to 2 stars." [source](https://play.google.com/store/apps/details?id=splid.teamturtle.com.splid&reviewId=bdf83d7b-6a59-4a0a-8c84-898cf9c36c0d)

## #5 The app requires a recurring subscription instead of offering a one-time payment option.

- Combined **51.67** = evidence **51.67** x fit **1.0** (evidence rank 10, top-5 stability 12%)
- Authors 3 / items 3 / platforms 1; flags: low_evidence, single_platform, stale
- Scores: frequency 0.40, emotion 0.33, recency 0.31, payment 1.00

**Founder fit (M4)**

- Leanest MVP (hypothesis, not evidence): `web_app` - A simple web app for splitting shared living expenses among NTU hall students. Users create a group, add expenses, and the app calculates who owes whom. One-time payment (e.g., SGD 5) unlocks unlimited groups and export. Built with Flask + React, mobile-friendly, no subscription. (native needed: No native APIs needed; web app suffices for expense tracking and group management.)
- Build time: estimated 60 h vs available 80 h (hours/week x 8)

| dimension | score | cited from profile | reasoning |
|---|---|---|---|
| skills | 4/4 | Python, 2 years, built Flask web apps, basic React | Founder has direct experience with Flask and React, exactly the stack needed for this web app. No new learning required. |
| budget | 4/4 | Budget (SGD): 500.0 | MVP can be built with free tiers (Heroku/Fly.io, SQLite/Postgres free tier) and minimal costs for domain (~SGD 15/year). Well within SGD 500. |
| time | 4/4 | Hours per week: 10.0, Available build time: 80 hours | Estimated 60 hours fits comfortably within 80-hour budget, leaving buffer for testing and iteration. |
| channel | 4/4 | Network: NTU hall Telegram groups (~300 students), NTU Fintech Club | Direct access to target users (NTU hall students) via Telegram groups and fintech club for early adoption and feedback. |

Missing: Payment processing integration (e.g., Stripe) for one-time purchase, User authentication and group invitation system, Basic UI/UX design for mobile-friendly experience

**Evidence (M2/M3)**

- [play_f242e6d1-9427-4c7c-acec-de58c640f4f6] "good except I prefer a one time payment option instead of milking me forever." (googleplay, emotion 3/5, payment: explicit_wtp) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=f242e6d1-9427-4c7c-acec-de58c640f4f6)
- [play_7aadb763-7465-4f7c-803a-bd97b6ee3b80] "Now it is becoming a bit complex in the free version. I would like to opt for a one time purchase if it's reasonable. But having a subscription for trips I go once In a while is a question." (googleplay, emotion 2/5, payment: explicit_wtp) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=7aadb763-7465-4f7c-803a-bd97b6ee3b80)
- [play_e0e08442-15df-44bb-a742-0bc0976b9239] "The app is great but I don't want to pay every month for this kind of app. A down payment would be ok." (googleplay, emotion 2/5, payment: explicit_wtp) [source](https://play.google.com/store/apps/details?id=cz.destil.settleup&reviewId=e0e08442-15df-44bb-a742-0bc0976b9239)
