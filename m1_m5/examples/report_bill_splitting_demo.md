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
- M5 prices not verifiable: 0; not published: 0
- Outputs that failed the schema twice (manual review): 0

Weight sensitivity (each weight +/-0.1): top-5 unchanged in 7/8 variants, mean Jaccard 0.9583.

## #1 Free users face aggressive ads and a low daily entry cap that restrict basic use and push them toward a paid plan.

- Combined **77.54** = evidence **77.54** x fit **1.0** (evidence rank 1, top-5 stability 100%)
- Authors 225 / items 232 / platforms 3; flags: none
- Scores: frequency 1.00, emotion 0.51, recency 0.48, payment 1.00

**Founder fit (M4)**

- Leanest MVP (hypothesis, not evidence): `web_app` - A mobile-friendly web app for splitting shared expenses with no ads, no daily entry caps, and a simple one-time payment option. Users create groups, add expenses, and see who owes whom. Built with Flask and React, deployed on free-tier hosting. (native needed: No native OS APIs required; web app suffices for core functionality.)
- Build time: estimated 60 h vs available 80 h (hours/week x 8)

| dimension | score | cited from profile | reasoning |
|---|---|---|---|
| skills | 4/4 | Python, 2 years, built Flask web apps, basic React | Founder has direct experience with Flask and React, exactly matching the proposed stack. No new learning needed. |
| budget | 4/4 | Budget (SGD): 500.0 | MVP can be built and hosted on free tiers (e.g., Render, Vercel, Supabase). Budget is more than sufficient. |
| time | 4/4 | Hours per week: 10.0, Available build time: 80 hours | Estimated 60 hours is within the 80-hour available time, leaving buffer for testing and iteration. |
| channel | 4/4 | Network: NTU hall Telegram groups (~300 students), NTU Fintech Club | Direct access to target users (students splitting expenses) via Telegram groups and fintech club for feedback and distribution. |

Missing: No explicit mention of payment integration experience, but can use Stripe or PayPal with minimal learning., No mention of UI/UX design skills, but basic React knowledge suffices for simple interface.

**Evidence (M2/M3)**

- [play_211ca61a-9388-4fce-b8ca-2814302fff5a] "would've paid for pro, but blocking number entries behind a paywall is gross and sleazy" (googleplay, emotion 4/5, payment: explicit_wtp) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=211ca61a-9388-4fce-b8ca-2814302fff5a)
- [play_4176b473-1ceb-4cd9-aa12-aca8747c6342] "I got ripped off by paying for it. It worked better before I paid for it than after I paid for it." (googleplay, emotion 4/5, payment: current_spend) [source](https://play.google.com/store/apps/details?id=cz.destil.settleup&reviewId=4176b473-1ceb-4cd9-aa12-aca8747c6342)
- [play_c478e353-d3af-4308-8bde-cd0666c05554] "the costs are out of this world. I am generally not one of these "apps should be free forever" type characters but theyre asking too much for an app like this. I would be happy to pay as needed on trips to help break up costs with people I'm traveling with but that's my only use case. Not worth a fu" (googleplay, emotion 4/5, payment: explicit_wtp) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=c478e353-d3af-4308-8bde-cd0666c05554)
- [play_cbbf29eb-ee54-4701-bfe8-4b82dd65c9ea] "limits of 3-4 a day is a disaster. I wouldn't even mind paying if it had better OCR capabilities for receipts." (googleplay, emotion 4/5, payment: explicit_wtp) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=cbbf29eb-ee54-4701-bfe8-4b82dd65c9ea)
- [apple_10899505696] "but now with the daily limit it’s basically unusable. i’d pay if it was a one-time fee, but asking me to subscribe on an app that’s supposed to help me keep track of a portion of my expenses is just dumb irony." (appstore, emotion 3/5, payment: explicit_wtp) [source](https://apps.apple.com/sg/app/id458023433?see-all=reviews)
- [apple_11468191223] "Took the old version away which I paid premium for, now the features I was using (export) not available." (appstore, emotion 3/5, payment: current_spend) [source](https://apps.apple.com/sg/app/id349866256?see-all=reviews)
- [apple_13221391316] "Not a bad app but wayyyy too expensive. If you made the app and all features available for a year for $10 I would definitely pay for it every year" (appstore, emotion 3/5, payment: explicit_wtp) [source](https://apps.apple.com/sg/app/id458023433?see-all=reviews)
- [play_08809afe-d436-4f73-9d66-fab30b5b136a] "I just switched to the pro version and I'm not seeing many upgrades. It's basically the same app features, with unlimited transactions and 2 charts, not worth the money." (googleplay, emotion 3/5, payment: current_spend) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=08809afe-d436-4f73-9d66-fab30b5b136a)

**Competitor scan (M5)**: coverage `insufficient_coverage`, direct 4, substitutes 0, sources googleplay

| competitor | type | price | Offline entry and mode | Expense splitting and payers | Debt settlement / payments | Multi-currency | Expense tracking and totals | Export and reports | Receipt scanning | Groups and sharing | Spend analytics and budgeting | Backup and sync | source |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Splitwise | direct | Free; in-app purchases $1.48 - $119.99 per item | x | x | x | x | x | x | x | x | x | x | [link](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile) |
| Splid | direct | Free; in-app purchases $4.49 per item | x | x | x | x | x | x |  | x |  |  | [link](https://play.google.com/store/apps/details?id=splid.teamturtle.com.splid) |
| tricount: Split & Settle Bills | direct | 0 SGD | x | x | x | x | x |  |  |  |  |  | [link](https://play.google.com/store/apps/details?id=com.tribab.tricount.android) |
| Zoho Expense | direct | 0 SGD | x |  |  |  |  | x | x |  | x |  | [link](https://play.google.com/store/apps/details?id=com.zoho.expense) |

Differentiation gaps (from 1-2 star competitor reviews):
- No way to remove or skip the forced 10-second ad before each expense entry on the free tier. (Splitwise): "2 of those you have to sit for 10 seconds while they advertise their paid service" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=6438bde3-d353-459e-a435-2554e36beddc)
- Free users cannot add more than a few expenses per day, making the app unusable for trips or month-end splitting. (Splitwise): "There is a daily expense cap of 4. that is crazy. what is this app even for??? you can't use it for vacations with friends with that limit." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=4cf1f1df-7364-4db7-87f2-6c43ce60a59a)
- No affordable one-time payment or tiered pricing option for occasional/vacation-only users. (Splitwise): "have multiple pricing tier, like lite, basic, everyday user and pro for example. price it so it makes sense for people with different needs. have an option for those who only use this adhoc for vacations." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=8095aa38-a967-49d5-a14b-417f45303c9a)
- Daily limit is consumed even when no expense is actually added. (Splitwise): "Daily expense limit is deducted even if you don't add an expense." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=17034d8f-266a-4dc2-a747-b84b4d422694)
- No option to settle a balance via 'Forgive' or 'Bad Debt' rather than only recording a payment. (Splitwise): "there should be an option to settle money owed through "Forgive" or "Bad Debt" - currently only allows recording payment to settle." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=f781689c-27b5-4a6f-a61d-181149c8ba63)
- Push notifications are used for debt-servicing ads with no way to opt out of promotional pushes. (Splitwise): "Recently they have started pushing debt servicing advertisements in push notifications." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=ea7db410-ad29-4d69-ad52-c75ef2246103)
- No way to avoid the constant nagging/upsell screens pushing the Pro version on every page. (Splitwise): "IN EVERY CLICK PAGE GO ON UPDATE PRO VERSION." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=1cbfb0e2-12ba-4a12-ac79-57407d7f0833)

## #2 Users cannot understand or verify how balances and debt calculations are derived, leading to distrust and confusion.

- Combined **61.18** = evidence **65.26** x fit **0.938** (evidence rank 4, top-5 stability 100%)
- Authors 50 / items 52 / platforms 2; flags: none
- Scores: frequency 1.00, emotion 0.42, recency 0.61, payment 0.50

**Founder fit (M4)**

- Leanest MVP (hypothesis, not evidence): `telegram_mini_app` - A Telegram Mini App for NTU hall groups that logs shared expenses and shows a transparent, step-by-step ledger: every balance is broken down into 'who paid what, who owes whom, and why' with a visible calculation trail. Users can tap any balance to see the exact arithmetic. Built with Flask backend  (native needed: No native OS APIs required; Telegram Mini App runs inside the existing Telegram channel where the ~300 NTU hall students already coordinate.)
- Build time: estimated 70 h vs available 80 h (hours/week x 8)

| dimension | score | cited from profile | reasoning |
|---|---|---|---|
| skills | 4/4 | Python, 2 years, built Flask web apps, basic React | Flask backend + React frontend is exactly the stack needed for a Telegram Mini App; founder can build the ledger and transparent calculation UI immediately with no new learning. |
| budget | 4/4 | Budget (SGD): 500.0 | A Flask app on free-tier hosting (Render/Fly) plus a free-tier Postgres/SQLite and Telegram Bot API costs near zero; SGD 500 comfortably covers domain and minor hosting. |
| time | 3/4 | Available build time: 80 hours (hours_per_week * 8 weeks) | Estimated ~70 hours fits within the 80-hour budget, but Telegram Mini App init-data validation and the transparent ledger UI add minor scope; tight but feasible with basic React skills. |
| channel | 4/4 | Network: NTU hall Telegram groups (~300 students), NTU Fintech Club | Direct access to ~300 NTU hall students already using Telegram for shared-cost coordination; a Telegram Mini App deploys straight into that channel with zero acquisition cost. |

Missing: Telegram Bot token setup and Mini App init-data validation experience, Simple auth/user identity mapping within Telegram groups, Basic responsive UI polish for the ledger breakdown view

**Evidence (M2/M3)**

- [play_69e96732-c7bc-4fb6-953b-890affe19415] "After an unknown point it becomes *100% UNRELIABLE* and makes up that you owe when you don't. I had to create a new tricount to show the correct balance because errors kept piling up." (googleplay, emotion 4/5, payment: workaround) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=69e96732-c7bc-4fb6-953b-890affe19415)
- [apple_13811882071] "After calculating manually, I found the total that this app displayed is wrong!" (appstore, emotion 3/5, payment: workaround) [source](https://apps.apple.com/sg/app/id458023433?see-all=reviews)
- [apple_14045133426] "Not accurate, do manual count after u key in." (appstore, emotion 3/5, payment: workaround) [source](https://apps.apple.com/sg/app/id349866256?see-all=reviews)
- [play_ad0e0e66-3d76-4774-82c0-e9c4bee432a7] "Tomorrow i check the app again, it says i owe some more, even though nobody added nothing since i paid my share. Stupid and a waste of time, both times I manually had to check the expenses because the app is not capable of working properly." (googleplay, emotion 3/5, payment: workaround) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=ad0e0e66-3d76-4774-82c0-e9c4bee432a7)
- [play_0613f2dd-d755-4609-8c2f-d49c935414fe] "the app has a problem with synchronization!! it shows very wrong balances! it doesn't split the expenses correctly. it doesn't work." (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=0613f2dd-d755-4609-8c2f-d49c935414fe)
- [play_366692b0-c5cd-4d03-bd04-cf3157ffb287] "A algunos del grupo les dice que X le debe a Y €Z, pero a otros les muestra cosas completamente distintas. Nada hace sentido. Hemos hecho un lío en nuestro grupo de amigos porque la App está pesimamente diseñada" (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=366692b0-c5cd-4d03-bd04-cf3157ffb287)
- [play_d64c4e3b-8e11-49e7-a321-7b9866fa1217] "There is a glitch in this app...wrong calculations of split expenses. dont download it" (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=d64c4e3b-8e11-49e7-a321-7b9866fa1217)
- [play_f249d7b8-ff76-4d1b-bd9e-e9968b1a0a26] "soooo freaking complicated. invites arguments and inequality, then makes it impossible to get paid. not super cool" (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=f249d7b8-ff76-4d1b-bd9e-e9968b1a0a26)

**Competitor scan (M5)**: coverage `competitors_found`, direct 4, substitutes 0, sources appstore, googleplay

| competitor | type | price | Balance calculation & overview | Debt settlement / payments | Expense splitting | Multi-currency | Export & backup | Offline access | Group sharing & collaboration | Expense record & history | Recurring bills | Expense categorization | source |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Splitwise | direct | Free; in-app purchases $1.48 - $119.99 per item | x | x | x | x | x | x | x | x | x | x | [link](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile) |
| Splid | direct | Free; in-app purchases $4.49 per item | x | x | x | x | x | x | x |  |  |  | [link](https://play.google.com/store/apps/details?id=splid.teamturtle.com.splid) |
| tricount | direct | 0 SGD | x | x | x | x |  | x |  |  |  |  | [link](https://play.google.com/store/apps/details?id=com.tribab.tricount.android) |
| Banana Split - Bill & Expenses | direct | Free (Premium subscription available; price shown in app) | x | x | x | x | x |  | x | x | x | x | [link](https://apps.apple.com/sg/app/banana-split-bill-expenses/id497258676?uo=4) |

Differentiation gaps (from 1-2 star competitor reviews):
- Users cannot see how a group split was calculated when the app shows a wrong amount owed, with no breakdown to verify the math. (Splitwise): "Recently its calculating the group splits correctly. showing the wrong amount that is owed." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=884c1084-95b5-4381-9cb5-ce4fcaabe0b8)
- Users face unexplained calculation errors after a period of use with no way to audit or trace where the numbers went wrong. (Splitwise): "1 month it was running smoothly after that we are facing lots of issues regarding calculation 🥲..." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=1628cdd8-4b1e-48f3-97b1-919a66e63f11)
- Users want a simple, transparent split (expense divided by number of people) instead of opaque smart bifurcation and daily debit/credit notes they cannot verify. (Splitwise): "later found out currency issues, smart bifurcation issues and every day a new debit and credit note in it...bhai saab, make it simple....expense divided by number of people." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=a4752262-cf01-4a53-837a-1fad8bed6ff1)
- Users cannot reconcile what they entered versus what the app records, leaving them unable to understand how their share of the total was derived. (Splitwise): "BUT, I only put 25% of the total I spent into the app, same with the other guy, while the person who suggested it put in 100% of the money they spent on the trip. So what does that all m" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=3c3e8fb6-d701-43e6-ba9f-48542a680991)
- Users are confused by inconsistent prompts about who pays what amount, with no clear explanation of how balances are assigned. (Splitwise): "It keeps trying to ask who is paying what amount and there is too much inconsistency" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=aa2e0ee4-c048-407d-9167-39ebc4b03198)
- Users cannot tell whether a payment actually settled the balance, as the app only changes the recorded balance without explaining the outcome. (Splitwise): "every attempt I made to pay my shares were met with messages saying that no money would be sent and that the change was only to the balance recorded in the app." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=64ef41c4-4fa6-4aa6-aae1-f4b40498a797)
- Users cannot verify settlement status because payments appear settled in-app while recipients never actually receive the money. (Splitwise): "Splitwise Pay has been a huge pain with multiple folks unable to get their payments after thinking everything is settled up." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=a69945b7-d35f-4f7f-bfd2-7ed18b33628e)
- Users lack a way to record forgiven or uncollectible debt, forcing them to fake a payment to settle a balance. (Splitwise): "there should be an option to settle money owed through "Forgive" or "Bad Debt" - currently only allows recording payment to settle." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=f781689c-27b5-4a6f-a61d-181149c8ba63)
- Users on small screens cannot clearly see labels or work out what is owed during an active event, making balances hard to follow. (Splitwise): "things are not clearly labelled or set out while an event is going on and trying to get things worked out on a normal phone screen, (Pixel9), is no longer poss" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=7132a346-9582-4eb3-8c94-9c6e2b5aeb82)
- Users find the app's complexity and data demands make it unclear how their inputs translate into balances. (Splitwise): "aplikacja zrobiła się skomplikowana i nieintuicyjna, ale za to każe sobie podawać dużo danych i płacić już jak uda ci się wpisać pierwszy wydatek. brawo!" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=22db2b13-7dcf-4617-8e28-5f61eae9d32a)

## #3 Shared group and expense data intermittently disappears or becomes inaccessible, leaving users unable to access or recover their records.

- Combined **58.93** = evidence **67.35** x fit **0.875** (evidence rank 3, top-5 stability 100%)
- Authors 131 / items 137 / platforms 1; flags: low_evidence, single_platform
- Scores: frequency 1.00, emotion 0.52, recency 0.59, payment 0.50

**Founder fit (M4)**

- Leanest MVP (hypothesis, not evidence): `telegram_mini_app` - A Telegram Mini App for shared expense tracking with offline-first local storage and automatic cloud sync. Users create groups, add expenses, and see real-time balances. Data is stored locally and synced to a free-tier backend (e.g., Supabase) with conflict resolution, ensuring no data loss even if  (native needed: No native OS APIs required; Telegram Mini App leverages existing Telegram groups for distribution and provides a web-based UI.)
- Build time: estimated 70 h vs available 80 h (hours/week x 8)

| dimension | score | cited from profile | reasoning |
|---|---|---|---|
| skills | 3/4 | Python, 2 years, built Flask web apps, basic React | Founder has Python/Flask and basic React skills, which are sufficient for a Telegram Mini App (React frontend + Flask backend). Minor gap: needs to learn Telegram Mini App SDK and offline-first sync patterns, but doable within 80 hours. |
| budget | 4/4 | Budget (SGD): 500.0 | MVP can be built with free tiers: Telegram Bot API (free), Supabase free tier for database/auth, and free hosting (e.g., Vercel/Netlify for frontend, Render for Flask). Total cost near $0, well within SGD 500. |
| time | 3/4 | Available build time: 80 hours (hours_per_week * 8 weeks) | Estimated 70 hours fits within 80-hour budget. Requires learning Telegram Mini App SDK and sync logic, but founder's existing stack reduces ramp-up. Tight but feasible. |
| channel | 4/4 | Network: NTU hall Telegram groups (~300 students), NTU Fintech Club | Direct access to NTU hall Telegram groups (~300 students) enables immediate distribution via Telegram Mini App. Fintech Club provides feedback and early adopters. No new channel building needed. |

Missing: Experience with Telegram Mini App SDK, Knowledge of offline-first sync and conflict resolution, Familiarity with Supabase or similar backend-as-a-service

**Evidence (M2/M3)**

- [play_058392e4-1fac-43ec-a56f-f70849cda772] "latest version is completely unusable. Please try triucount app instead" (googleplay, emotion 4/5, payment: switching_intent) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=058392e4-1fac-43ec-a56f-f70849cda772)
- [play_bf03201e-1638-4e7f-9999-ef464a9edf8e] "there have been a lot of bugs recently with all the data keep deleting itself, so frustrating... I filled so many entries and all of sudden, nothing at all. Happened many times already. Not sure I'll continue using it since the app it is not reliable" (googleplay, emotion 4/5, payment: switching_intent) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=bf03201e-1638-4e7f-9999-ef464a9edf8e)
- [play_a36baed9-f450-4def-92ea-61707b75058a] "not trustfull. use it 2 months and decided to move to other app. Poor sinchronisation with other users who are in common group of bills and other problems..." (googleplay, emotion 3/5, payment: switching_intent) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=a36baed9-f450-4def-92ea-61707b75058a)
- [play_f811a9c1-cb89-4e29-a5e7-9126c847a2bc] "I had to log in again. Trips are visible but all expenses disappeared. This app cannot be trusted and is completely useless. Just a total loss of time." (googleplay, emotion 5/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=f811a9c1-cb89-4e29-a5e7-9126c847a2bc)
- [play_10591d76-5c3f-44f5-a449-b01f774fb964] "Expenses were out of sync in my device, so I logged out and in to force refresh it. now it is completely empty and only my partner can see the expenses. unusable." (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=10591d76-5c3f-44f5-a449-b01f774fb964)
- [play_161f762f-c749-4f5e-8637-16e1c02d3808] "they wiped all my exspenses because i went into one category and backed without editing or saving. ALLL MY EXSPENSES ARE GONE. I am sharing these exspenses with a friend." (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=161f762f-c749-4f5e-8637-16e1c02d3808)
- [play_396289d2-e3e7-4876-8acd-5a77d4594244] "terrible software architecture, the app loading times are horrendous, I was kicked out from random accounts for no reason, no security checks when a user is removed (and can't be added back) making the whole account unusable anymore since you don't know who owns to whom" (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=396289d2-e3e7-4876-8acd-5a77d4594244)
- [play_561255ef-6e11-4ee9-a021-fb9a1775f09e] "tricounts keep disappearing. app is unusable now." (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=561255ef-6e11-4ee9-a021-fb9a1775f09e)

**Competitor scan (M5)**: coverage `competitors_found`, direct 3, substitutes 1, sources appstore, googleplay

| competitor | type | price | Offline access and sync | Expense history and search | Backup and restore | Data export | Expense logging | Group and shared expenses | Cloud storage | Recurring bills | Lending and debt tracking | Notion integration | source |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Sync Spend: Daily Expense Log | direct | Free; in-app purchases $5.49 - $109.99 per item | x | x |  | x | x |  |  |  |  | x | [link](https://play.google.com/store/apps/details?id=com.appylab.syncspend) |
| Offline Expense Tracker | indirect_substitute | 0 SGD | x | x |  |  | x |  |  |  |  |  | [link](https://play.google.com/store/apps/details?id=com.bhautik.offlineexpensetracker) |
| Expense Tracker Offline | direct | Free; in-app purchases $2.98 per item | x |  | x |  |  |  |  |  | x |  | [link](https://play.google.com/store/apps/details?id=studio.veerdev.offlineexpensetracker) |
| Splitwise | direct | Free; in-app purchases $1.48 - $119.99 per item | x | x | x | x |  | x | x | x |  |  | [link](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile) |

Differentiation gaps (from 1-2 star competitor reviews):
- none verified

## #4 The app mishandles currency conversion and currency selection, producing incorrect or confusing amounts.

- Combined **52.04** = evidence **52.04** x fit **1.0** (evidence rank 7, top-5 stability 0%)
- Authors 4 / items 4 / platforms 2; flags: low_evidence
- Scores: frequency 0.47, emotion 0.62, recency 0.70, payment 0.33

**Founder fit (M4)**

- Leanest MVP (hypothesis, not evidence): `web_app` - A mobile-friendly Flask web app for NTU hall students to split shared expenses with explicit multi-currency support: users pick a base currency, add expenses in any currency with a manually entered or fetched daily rate, and the app shows a clear per-person reimbursement summary in the base currency (native needed: No native OS APIs required; currency conversion and ledger logic are pure web.)
- Build time: estimated 60 h vs available 80 h (hours/week x 8)

| dimension | score | cited from profile | reasoning |
|---|---|---|---|
| skills | 4/4 | Python, 2 years, built Flask web apps, basic React | Flask backend and basic React frontend directly cover the MVP; currency conversion is simple arithmetic plus a free exchange-rate API call. |
| budget | 4/4 | Budget (SGD): 500.0 | Free-tier hosting (e.g., Render/Fly.io) and a free exchange-rate API (e.g., exchangerate.host) fit well within SGD 500; no paid infrastructure needed. |
| time | 4/4 | Hours per week: 10.0, Available build time: 80 hours (hours_per_week * 8 weeks) | Estimated 60 hours is under the 80-hour budget; founder can build incrementally over 8 weeks with buffer for testing. |
| channel | 4/4 | Network: NTU hall Telegram groups (~300 students), NTU Fintech Club | Direct access to ~300 students in Telegram groups enables immediate distribution and feedback; Fintech Club adds credibility for finance-focused tool. |

Missing: No explicit validation that NTU hall students specifically suffer from multi-currency splitting pain (evidence is from app store reviews, not founder's network), No mention of existing competitors (Splitwise, Tricount) adoption within NTU halls, No plan for user acquisition beyond Telegram groups

**Evidence (M2/M3)**

- [apple_14104226172] "My splitwise record become weird after I use conversion currency feature. I regret to subscribe to your service" (appstore, emotion 4/5, payment: current_spend) [source](https://apps.apple.com/sg/app/id458023433?see-all=reviews)
- [play_cec8bfef-1e81-48a5-8622-4716d35e59dc] "This is a great app but I dont know where its pulling the excahnge rates from. They are COMPLETELY wrong for EU-AUS - I assume all the others are wrong too. Unfortunately this MAJOR bug prevents me from using it" (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=cec8bfef-1e81-48a5-8622-4716d35e59dc)
- [play_3fc9dc5d-e691-4828-9ab2-c3f8ba2ffa1c] "Not good for foreign currency I used the app in USD but when you look at the suggested reimbursement page or the overview it is all in £s. If you click into each entry aswell it is confused whether it is USD or converted to gbp. It's just a mess." (googleplay, emotion 3/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=3fc9dc5d-e691-4828-9ab2-c3f8ba2ffa1c)
- [play_f9a97648-2935-420a-999a-38d347d26577] "currency randomly switches to USD as a default when all I've ever used is AUD is the only currency showing in the recently used list. Gets really annoying." (googleplay, emotion 3/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=f9a97648-2935-420a-999a-38d347d26577)

## #5 Charged for premium membership without expiry reminder, and refund refused.

- Combined **51.54** = evidence **51.54** x fit **1.0** (evidence rank 8, top-5 stability 0%)
- Authors 1 / items 1 / platforms 1; flags: low_evidence, single_platform
- Scores: frequency 0.20, emotion 0.75, recency 0.92, payment 0.33

**Founder fit (M4)**

- Leanest MVP (hypothesis, not evidence): `telegram_bot` - Telegram bot for NTU hall groups that tracks shared living costs (utilities, groceries, subscriptions) and sends automatic expiry/charge reminders before recurring payments hit. Members log expenses via bot commands; bot splits costs and pings the group before renewal dates. Built with Python (pytho (native needed: None — Telegram Bot API covers messaging, reminders, and group interaction; no native OS APIs needed.)
- Build time: estimated 55 h vs available 80 h (hours/week x 8)

| dimension | score | cited from profile | reasoning |
|---|---|---|---|
| skills | 4/4 | Python, 2 years, built Flask web apps, basic React | Python is the core language for python-telegram-bot; founder can build the bot logic, SQLite ledger, and reminder scheduler immediately with zero new learning. |
| budget | 4/4 | Budget (SGD): 500.0 | Free-tier hosting (e.g., Railway/Render), free Telegram Bot API, and SQLite mean total cost well under SGD 50; budget is more than sufficient. |
| time | 4/4 | Hours per week: 10.0; Available build time: 80 hours | Estimated ~55 hours fits comfortably within the 80-hour window; bot commands, split logic, and reminder cron are simple and incremental. |
| channel | 4/4 | Network: NTU hall Telegram groups (~300 students), NTU Fintech Club | Direct access to ~300 students already in Telegram groups — the exact channel where the bot lives; zero-cost distribution and instant feedback loop. |

Missing: No evidence of willingness to pay for a cost-tracking/reminder tool (pain quote is about refunds, not subscription management), Single data point (1 author, 1 platform) — cluster is thin; validate with hall group members before building, No clear monetization path within SGD 500 budget, Founder has no stated experience with Telegram Bot API or payment/reminder scheduling

**Evidence (M2/M3)**

- [play_e9d7be4b-95ca-48b1-85bb-eb57830dec5f] "They refuse a refund after charging for a premium membership without any reminder about the expiry" (googleplay, emotion 4/5, payment: current_spend) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=e9d7be4b-95ca-48b1-85bb-eb57830dec5f)
