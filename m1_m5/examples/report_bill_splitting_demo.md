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

Weight sensitivity (each weight +/-0.1): top-5 unchanged in 5/8 variants, mean Jaccard 0.875.

## #1 Users feel the app's monetization and subscription pricing are too costly and restrictive relative to the value provided.

- Combined **78.44** = evidence **78.44** x fit **1.0** (evidence rank 1, top-5 stability 100%)
- Authors 52 / items 60 / platforms 2; flags: none
- Scores: frequency 1.00, emotion 0.50, recency 0.54, payment 1.00

**Founder fit (M4)**

- Leanest MVP (hypothesis, not evidence): `web_app` - A mobile-friendly web app for NTU hall students to split shared expenses. Core features: create groups, add expenses with amounts and participants, calculate who owes whom, and settle up. Free to use, with an optional 'tip jar' or low-cost premium tier (e.g., $10/year) for advanced features like rec (native needed: No native OS APIs required; web app suffices for expense tracking and group management.)
- Build time: estimated 60 h vs available 80 h (hours/week x 8)

| dimension | score | cited from profile | reasoning |
|---|---|---|---|
| skills | 4/4 | Python, 2 years, built Flask web apps, basic React | Founder has direct experience building Flask web apps and basic React, which are exactly the technologies needed for this MVP. No new learning required. |
| budget | 4/4 | Budget (SGD): 500.0 | MVP can be built with free-tier services (e.g., Heroku free dyno, SQLite) and minimal costs for domain and hosting, well within SGD 500. |
| time | 4/4 | Hours per week: 10.0, Available build time: 80 hours | Estimated 60 hours to build, which fits comfortably within the 80-hour available time (10 hours/week for 8 weeks). |
| channel | 4/4 | Network: NTU hall Telegram groups (~300 students), NTU Fintech Club | Founder has direct access to target users via NTU hall Telegram groups and Fintech Club, enabling immediate distribution and feedback. |

Missing: No explicit mention of UI/UX design skills, but basic React suggests some capability., No prior experience with payment integration, but MVP can launch without monetization initially.

**Evidence (M2/M3)**

- [apple_10633051572] "Pay $60/year for 5 stars A recent update basically rendered this app useless." (appstore, emotion 4/5, payment: current_spend) [source](https://apps.apple.com/sg/app/id458023433?see-all=reviews)
- [play_211ca61a-9388-4fce-b8ca-2814302fff5a] "would've paid for pro, but blocking number entries behind a paywall is gross and sleazy" (googleplay, emotion 4/5, payment: explicit_wtp) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=211ca61a-9388-4fce-b8ca-2814302fff5a)
- [play_4176b473-1ceb-4cd9-aa12-aca8747c6342] "I got ripped off by paying for it. It worked better before I paid for it than after I paid for it." (googleplay, emotion 4/5, payment: current_spend) [source](https://play.google.com/store/apps/details?id=cz.destil.settleup&reviewId=4176b473-1ceb-4cd9-aa12-aca8747c6342)
- [play_c478e353-d3af-4308-8bde-cd0666c05554] "the costs are out of this world. I am generally not one of these "apps should be free forever" type characters but theyre asking too much for an app like this. I would be happy to pay as needed on trips to help break up costs with people I'm traveling with but that's my only use case. Not worth a fu" (googleplay, emotion 4/5, payment: explicit_wtp) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=c478e353-d3af-4308-8bde-cd0666c05554)
- [apple_13221391316] "Not a bad app but wayyyy too expensive. If you made the app and all features available for a year for $10 I would definitely pay for it every year" (appstore, emotion 3/5, payment: explicit_wtp) [source](https://apps.apple.com/sg/app/id458023433?see-all=reviews)
- [play_171b0f6b-5248-4070-8737-81a0de5241db] "This is a nifty app and I want to like it, but it endlessly nags to to subscribe to it. I'd happily pay a small one-time fee, but a monthly subscription for what you can easily replicate in a spreadsheet in 30 seconds?" (googleplay, emotion 3/5, payment: explicit_wtp) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=171b0f6b-5248-4070-8737-81a0de5241db)
- [play_37a18808-9bcc-4dc2-bbea-4c065e213f9d] "but then they put tons of paywalls in the way of it working. if it was such that just one person in a community could pay a yearly amount and then other people who came and went from the community could join for free it would make sense to pay. but if everyone has to pay for it to work it becomes pr" (googleplay, emotion 3/5, payment: explicit_wtp) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=37a18808-9bcc-4dc2-bbea-4c065e213f9d)
- [play_7919a79c-6879-48bb-bbf1-3684f593e7db] "I like the app but in a household of two the price of £20 each is mad. Do I really want to pay that to forgo ads. Not really. Half the price and we've got a deal" (googleplay, emotion 3/5, payment: explicit_wtp) [source](https://play.google.com/store/apps/details?id=cz.destil.settleup&reviewId=7919a79c-6879-48bb-bbf1-3684f593e7db)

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

## #2 Free users face a daily cap on expense entries, blocking normal expense tracking and pushing them toward a paid plan.

- Combined **77.94** = evidence **77.94** x fit **1.0** (evidence rank 2, top-5 stability 100%)
- Authors 138 / items 138 / platforms 3; flags: none
- Scores: frequency 1.00, emotion 0.54, recency 0.47, payment 1.00

**Founder fit (M4)**

- Leanest MVP (hypothesis, not evidence): `telegram_bot` - A Telegram bot for splitting shared expenses with no daily entry cap. Users add expenses via chat commands, bot tracks balances and suggests settlements. Free with optional one-time 'pro' unlock (e.g., receipt photo storage) to align with user willingness to pay once, not subscribe. (native needed: No native OS APIs needed; Telegram bot leverages existing NTU hall Telegram groups for distribution.)
- Build time: estimated 60 h vs available 80 h (hours/week x 8)

| dimension | score | cited from profile | reasoning |
|---|---|---|---|
| skills | 4/4 | Python, 2 years, built Flask web apps, basic React | Telegram bot can be built entirely in Python using python-telegram-bot library; Flask experience transfers directly to webhook handling. No new stack required. |
| budget | 4/4 | Budget (SGD): 500.0 | Bot hosting on free tiers (e.g., Render, Fly.io) and free Telegram API; $500 covers domain and minimal paid tier if needed. No significant capital required. |
| time | 4/4 | Hours per week: 10.0, Available build time: 80 hours | 60-hour estimate fits within 80-hour budget; core bot logic (expense entry, balance tracking, settlement) is straightforward with Python and can be built incrementally. |
| channel | 4/4 | Network: NTU hall Telegram groups (~300 students), NTU Fintech Club | Direct access to target users already on Telegram; can launch bot in existing hall groups and Fintech Club for immediate feedback and organic growth. |

Missing: No explicit mention of database or persistence experience; may need to learn simple SQLite or use free-tier Postgres., No prior experience with Telegram bot APIs; minor learning curve but well-documented.

**Evidence (M2/M3)**

- [play_cbbf29eb-ee54-4701-bfe8-4b82dd65c9ea] "limits of 3-4 a day is a disaster. I wouldn't even mind paying if it had better OCR capabilities for receipts." (googleplay, emotion 4/5, payment: explicit_wtp) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=cbbf29eb-ee54-4701-bfe8-4b82dd65c9ea)
- [apple_10899505696] "but now with the daily limit it’s basically unusable. i’d pay if it was a one-time fee, but asking me to subscribe on an app that’s supposed to help me keep track of a portion of my expenses is just dumb irony." (appstore, emotion 3/5, payment: explicit_wtp) [source](https://apps.apple.com/sg/app/id458023433?see-all=reviews)
- [play_5c37f811-165a-4992-9bf1-ef1030c7c959] "4 expenses per day? Common. I'd be ok with a one time payment. But never a subscription." (googleplay, emotion 3/5, payment: explicit_wtp) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=5c37f811-165a-4992-9bf1-ef1030c7c959)
- [play_88a09d13-b27a-4cc7-b925-9096af0fd592] "can now only add a handful of items a day before the paywall kicks up. Would happily pay a couple $ per trip but a monthly subscription to split a few bills has made this unfortunately unusable for me." (googleplay, emotion 3/5, payment: explicit_wtp) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=88a09d13-b27a-4cc7-b925-9096af0fd592)
- [play_bb8b9b78-1f15-418c-ae4c-079c2f55ccbf] "the free version only let me add 2 receipts and update one other before I was kicked off for the day. I'd happily watch an add to be able to add more, but $40 a year for an app I use two or three times a year on vacations isn't worth that." (googleplay, emotion 3/5, payment: explicit_wtp) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=bb8b9b78-1f15-418c-ae4c-079c2f55ccbf)
- [apple_10549504429] "I will stop using this app because of the 3 expense per day limit. It rendered the app unusable" (appstore, emotion 4/5, payment: switching_intent) [source](https://apps.apple.com/sg/app/id458023433?see-all=reviews)
- [apple_10565531035] "shady update that added a bunch of ads and daily limit to no. of expenses i can add! no thanks!" (appstore, emotion 4/5, payment: switching_intent) [source](https://apps.apple.com/sg/app/id458023433?see-all=reviews)
- [apple_10676437963] "now pushing us all to use Splitwise pro via enabling 3 expenses a day is really bad. Like really really bad, I’m on the hunt for an alternative." (appstore, emotion 4/5, payment: switching_intent) [source](https://apps.apple.com/sg/app/id458023433?see-all=reviews)

**Competitor scan (M5)**: coverage `competitors_found`, direct 4, substitutes 0, sources appstore, googleplay

| competitor | type | price | Offline access | Multi-currency | Expense entry and tracking | Splitting and settlement | Groups and balances | Export and backup | Budgets and analytics | Receipts and attachments | No limits / ad-free | Notifications and activity | source |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Splitwise | direct | Free; in-app purchases $1.48 - $119.99 per item | x | x | x | x | x | x | x | x |  | x | [link](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile) |
| tricount: Split & Settle Bills | direct | 0 SGD | x | x | x | x | x |  |  | x | x |  | [link](https://play.google.com/store/apps/details?id=com.tribab.tricount.android) |
| Splid | direct | Free; in-app purchases $4.49 per item | x | x |  | x | x | x |  |  | x |  | [link](https://play.google.com/store/apps/details?id=splid.teamturtle.com.splid) |
| Trackwallet: Budget & Expenses | direct | Free; in-app purchases $1.49 - $39.99 per item | x | x | x |  |  | x | x |  |  |  | [link](https://play.google.com/store/apps/details?id=pw.ninthfi.myincome) |

Differentiation gaps (from 1-2 star competitor reviews):
- Free users hit a hard daily cap on expense entries, making normal trip/group tracking impossible without paying. (Splitwise): "then after 4 expenses, YOU CAN NO LONGER ADD ANY. There is a daily expense cap of 4. that is crazy. what is this app even for??? you can't use it for vacations with friends with that limit." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=4cf1f1df-7364-4db7-87f2-6c43ce60a59a)
- The daily limit is consumed even when no expense is actually added, wasting the user's quota. (Splitwise): "Daily expense limit is deducted even if you don't add an expense." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=17034d8f-266a-4dc2-a747-b84b4d422694)
- Adding each expense is gated behind a forced 10-second ad for the paid plan, delaying basic use. (Splitwise): "Now can't even add a single expense without an unskiplable 10s Pro ad. On top of that, you can't add more than 4 expenses a day on the free tier." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=7bb9221e-3c3b-40e5-90f2-c2d3b755a5d0)
- Core functionality (adding expenses) is paywalled, leaving the free tier effectively unusable. (Splitwise): "YOU CANNOT PAYWALL BASIC FUNCTIONALITY SUCH AS ADDING EXPENSES!!" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=bfb20b3e-ed5e-4b10-80f9-68a74340603e)
- No reasonable middle-ground pricing; the jump from free to full subscription is too steep for occasional users. (Splitwise): "but your jump from free to pro version is very steep. here's a suggestion. have multiple pricing tier, like lite, basic, everyday user and pro for example." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=8095aa38-a967-49d5-a14b-417f45303c9a)
- Users want an ad-supported free tier instead of a hard entry cap. (Splitwise): "I'm fully fine with ad supported free tier, but basic functionality like adding expenses should not be limited" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=7bc02a6c-997e-45b5-83c2-21a1094055b0)
- Users would accept a one-time payment but are blocked by mandatory subscription. (Splitwise): "I'd be ok with a one time payment. But never a subscription." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=5c37f811-165a-4992-9bf1-ef1030c7c959)
- The cap is so low that users resort to pen and paper instead of the app. (Splitwise): "I am on a trip and I can only put in 3 transactions???? I might as well calculate on a pen and paper and save myself the headache of noting everything down to add later." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=22d79a90-9ec8-4f61-88ad-fba912254c60)
- Free tier is so limited that users abandon the app for alternatives. (Splitwise): "The free version is far too limited. Switched to Sesterce instead." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=6d58aab7-5bac-4585-8e7b-c8e62432306d)
- Aggressive upsell prompts interrupt every page/click, not just expense entry. (Splitwise): "IN EVERY CLICK PAGE GO ON UPDATE PRO VERSION." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=1cbfb0e2-12ba-4a12-ac79-57407d7f0833)

## #3 Users cannot trust the app's expense calculations because balances and amounts owed are computed incorrectly or inconsistently.

- Combined **68.19** = evidence **68.19** x fit **1.0** (evidence rank 3, top-5 stability 100%)
- Authors 30 / items 32 / platforms 2; flags: none
- Scores: frequency 1.00, emotion 0.47, recency 0.70, payment 0.50

**Founder fit (M4)**

- Leanest MVP (hypothesis, not evidence): `telegram_mini_app` - A dead-simple shared-expense ledger for NTU hall groups: create a group, log expenses (payer, amount, who shares), and see a deterministic, auditable balance per person. Every balance shows the exact arithmetic (sum of paid minus sum of owed) so users can verify correctness manually. Built as a Tele (native needed: None — no native OS APIs needed; Telegram Mini App + web stack covers distribution and functionality.)
- Build time: estimated 60 h vs available 80 h (hours/week x 8)

| dimension | score | cited from profile | reasoning |
|---|---|---|---|
| skills | 4/4 | Python, 2 years, built Flask web apps, basic React | Flask backend + basic React frontend maps directly onto a Telegram Mini App; no new core stack required, only Telegram WebApp SDK glue which is lightweight. |
| budget | 4/4 | Budget (SGD): 500.0 | Free-tier hosting (Render/Fly) + free Postgres/SQLite and Telegram Bot API cost ~SGD 0-20/month, well within SGD 500. |
| time | 4/4 | Available build time: 80 hours (hours_per_week * 8 weeks) | ~60h scope (ledger CRUD, deterministic split math, audit view, Telegram auth) fits comfortably under the 80h budget with buffer for testing. |
| channel | 4/4 | NTU hall Telegram groups (~300 students), NTU Fintech Club | Distribution is native to Telegram groups the founder already owns access to; a Mini App can be shared as a link inside those exact chats for instant testing. |

Missing: No explicit mention of database/hosting experience (minor, free-tier managed DB solves it), No stated design/UI skills — basic React may need a simple component library, No prior Telegram Bot/Mini App experience cited, Correctness trust requires a clear audit/verification UX, which needs user testing with hall groups

**Evidence (M2/M3)**

- [play_69e96732-c7bc-4fb6-953b-890affe19415] "After an unknown point it becomes *100% UNRELIABLE* and makes up that you owe when you don't. I had to create a new tricount to show the correct balance because errors kept piling up." (googleplay, emotion 4/5, payment: workaround) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=69e96732-c7bc-4fb6-953b-890affe19415)
- [apple_13811882071] "After calculating manually, I found the total that this app displayed is wrong!" (appstore, emotion 3/5, payment: workaround) [source](https://apps.apple.com/sg/app/id458023433?see-all=reviews)
- [apple_14045133426] "Not accurate, do manual count after u key in." (appstore, emotion 3/5, payment: workaround) [source](https://apps.apple.com/sg/app/id349866256?see-all=reviews)
- [play_ad0e0e66-3d76-4774-82c0-e9c4bee432a7] "Tomorrow i check the app again, it says i owe some more, even though nobody added nothing since i paid my share. Stupid and a waste of time, both times I manually had to check the expenses because the app is not capable of working properly." (googleplay, emotion 3/5, payment: workaround) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=ad0e0e66-3d76-4774-82c0-e9c4bee432a7)
- [play_0613f2dd-d755-4609-8c2f-d49c935414fe] "the app has a problem with synchronization!! it shows very wrong balances! it doesn't split the expenses correctly. it doesn't work." (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=0613f2dd-d755-4609-8c2f-d49c935414fe)
- [play_366692b0-c5cd-4d03-bd04-cf3157ffb287] "A algunos del grupo les dice que X le debe a Y €Z, pero a otros les muestra cosas completamente distintas. Nada hace sentido. Hemos hecho un lío en nuestro grupo de amigos porque la App está pesimamente diseñada" (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=366692b0-c5cd-4d03-bd04-cf3157ffb287)
- [play_d64c4e3b-8e11-49e7-a321-7b9866fa1217] "There is a glitch in this app...wrong calculations of split expenses. dont download it" (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=d64c4e3b-8e11-49e7-a321-7b9866fa1217)
- [play_fb21694e-1362-4ae6-854b-69a5d31338c6] "miscalculations. the one thing this app should do, it does wrong. if the group is big enoug and you use it ling enough, the balances wont sum out to zero. so it does errornous calculations somewhere. lost trust completely. missing Export makes it extra hard to check in excel and do it by hand" (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=fb21694e-1362-4ae6-854b-69a5d31338c6)

**Competitor scan (M5)**: coverage `insufficient_coverage`, direct 3, substitutes 1, sources googleplay

| competitor | type | price | Multi-currency support | Offline mode and sync | Export and backup | Automatic balance calculation | Debt settlement / payments | Flexible expense splitting | Expense history and tracking | Groups and sharing | Recurring transactions | Expense categorization | source |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Splitwise | direct | Free; in-app purchases $1.48 - $119.99 per item | x | x | x | x | x | x | x | x | x | x | [link](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile) |
| WeXpense - Split Bills | direct | Free; in-app purchases $2.49 - $12.99 per item | x | x | x | x | x | x | x | x |  | x | [link](https://play.google.com/store/apps/details?id=com.expensecount.groupExpense) |
| Splid | direct | Free; in-app purchases $4.49 per item | x | x | x | x | x | x |  | x |  |  | [link](https://play.google.com/store/apps/details?id=splid.teamturtle.com.splid) |
| Trackwallet: Budget & Expenses | indirect_substitute | Free; in-app purchases $1.49 - $39.99 per item | x | x | x |  |  |  | x |  | x |  | [link](https://play.google.com/store/apps/details?id=pw.ninthfi.myincome) |

Differentiation gaps (from 1-2 star competitor reviews):
- Balances and amounts owed are displayed incorrectly even when group splits are calculated correctly, so users cannot trust the final settlement figures. (Splitwise): "Recently its calculating the group splits correctly. showing the wrong amount that is owed." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=884c1084-95b5-4381-9cb5-ce4fcaabe0b8)
- Calculations become unreliable after a period of use, with recurring calculation issues that undermine trust in the app's math. (Splitwise): "1 month it was running smoothly after that we are facing lots of issues regarding calculation 🥲..." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=1628cdd8-4b1e-48f3-97b1-919a66e63f11)
- Currency handling and smart bifurcation produce confusing, inconsistent debit/credit entries instead of a simple, trustworthy split. (Splitwise): "later found out currency issues, smart bifurcation issues and every day a new debit and credit note in it" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=a4752262-cf01-4a53-837a-1fad8bed6ff1)
- The app's insistence on specifying who pays what amount creates inconsistency and confusion for families who just want to track bills. (Splitwise): "It keeps trying to ask who is paying what amount and there is too much inconsistency" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=aa2e0ee4-c048-407d-9167-39ebc4b03198)
- Payment attempts report that no money will be sent and only the recorded balance changes, leaving users unsure whether amounts owed are actually settled. (Splitwise): "every attempt I made to pay my shares were met with messages saying that no money would be sent and that the change was only to the balance recorded in the app" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=64ef41c4-4fa6-4aa6-aae1-f4b40498a797)
- Users cannot settle a balance as forgiven or bad debt, so amounts owed remain stuck and cannot be cleared accurately. (Splitwise): "there should be an option to settle money owed through "Forgive" or "Bad Debt" - currently only allows recording payment to settle." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=f781689c-27b5-4a6f-a61d-181149c8ba63)

## #4 Users' recorded and shared expense data unexpectedly disappears or becomes inaccessible, making the app unreliable.

- Combined **53.02** = evidence **53.02** x fit **1.0** (evidence rank 8, top-5 stability 0%)
- Authors 15 / items 15 / platforms 1; flags: low_evidence, single_platform
- Scores: frequency 0.81, emotion 0.55, recency 0.50, payment 0.20

**Founder fit (M4)**

- Leanest MVP (hypothesis, not evidence): `telegram_mini_app` - A dead-simple shared-expense ledger as a Telegram Mini App: create a group trip, add expenses (amount, payer, split), see running balances. Data persisted server-side in SQLite/Postgres with append-only entries and instant local cache so nothing 'disappears'. No sync conflicts, no offline-first comp (native needed: None — Telegram Mini App covers auth, distribution, and UI; no native OS APIs needed.)
- Build time: estimated 60 h vs available 80 h (hours/week x 8)

| dimension | score | cited from profile | reasoning |
|---|---|---|---|
| skills | 4/4 | Python, 2 years, built Flask web apps, basic React | Flask backend + basic React frontend maps directly onto a Telegram Mini App (React webview + Flask API). No new stack to learn; only Telegram WebApp SDK glue, which is light. |
| budget | 4/4 | Budget (SGD): 500.0 | Free-tier hosting (Render/Fly) + free Postgres/SQLite + Telegram Bot API cost ~SGD 0-20/mo. Well within SGD 500; no paid infra or ML needed. |
| time | 4/4 | Hours per week: 10.0; Available build time: 80 hours | ~60h scope vs 80h available. Core CRUD ledger + balance math + Telegram auth is achievable; reliability (append-only, no destructive edits) is simple to implement, not a research problem. |
| channel | 4/4 | Network: NTU hall Telegram groups (~300 students), NTU Fintech Club | Telegram Mini App distributes natively inside the exact Telegram groups the founder already has (~300 students). Zero-friction install; perfect channel-form-factor match. |

Missing: Telegram Bot token / Mini App setup experience (minor, well-documented), Basic auth/user identity mapping within Telegram groups, Simple DB schema design for multi-user shared ledgers, No existing user base outside NTU Telegram groups for validation beyond ~300 students

**Evidence (M2/M3)**

- [play_bf03201e-1638-4e7f-9999-ef464a9edf8e] "there have been a lot of bugs recently with all the data keep deleting itself, so frustrating... I filled so many entries and all of sudden, nothing at all. Happened many times already. Not sure I'll continue using it since the app it is not reliable" (googleplay, emotion 4/5, payment: switching_intent) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=bf03201e-1638-4e7f-9999-ef464a9edf8e)
- [play_161f762f-c749-4f5e-8637-16e1c02d3808] "they wiped all my exspenses because i went into one category and backed without editing or saving. ALLL MY EXSPENSES ARE GONE. I am sharing these exspenses with a friend." (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=161f762f-c749-4f5e-8637-16e1c02d3808)
- [play_796736ad-c045-4e38-a943-19c064ed86e0] "since a recent update, one of the two tricounts that I have keep disappearing and reappearing randomly! it's important notes that I keep here, it's not tolerable to just lose all the data like this or at least have it inaccessible for a while" (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=796736ad-c045-4e38-a943-19c064ed86e0)
- [play_7b4209f4-375c-4026-966d-b23f04ddb602] "It was working pretty well for me until ALL my tricounts were DELETED!!" (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=7b4209f4-375c-4026-966d-b23f04ddb602)
- [play_1698c331-c07d-4465-9144-9df929b94fb6] "Tricounts are randomly disappearing and reappearing, staying unavailable for hours at best or days at worse. My role change without any action 2-3 times a year, so I need to set it back" (googleplay, emotion 3/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=1698c331-c07d-4465-9144-9df929b94fb6)
- [play_18d3c129-d872-4d08-8d9e-c862f30415c3] "my expenses are automatically deleted after refreshing." (googleplay, emotion 3/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=18d3c129-d872-4d08-8d9e-c862f30415c3)
- [play_28648ae3-0984-41a0-8bc5-7e74e4e2ffc1] "The record of purchases is deleted after less than a month. Poor!!" (googleplay, emotion 3/5, payment: none) [source](https://play.google.com/store/apps/details?id=cz.destil.settleup&reviewId=28648ae3-0984-41a0-8bc5-7e74e4e2ffc1)
- [play_5af69b97-5556-4627-8255-1ee6bb1aae34] "All of my data has been deleted automatically." (googleplay, emotion 3/5, payment: none) [source](https://play.google.com/store/apps/details?id=cz.destil.settleup&reviewId=5af69b97-5556-4627-8255-1ee6bb1aae34)

## #5 Users cannot view or analyze their own individual expenses and their impact, only shared balances and debts.

- Combined **52.81** = evidence **52.81** x fit **1.0** (evidence rank 9, top-5 stability 0%)
- Authors 24 / items 25 / platforms 2; flags: stale
- Scores: frequency 0.94, emotion 0.39, recency 0.34, payment 0.33

**Founder fit (M4)**

- Leanest MVP (hypothesis, not evidence): `web_app` - A mobile-friendly web app where users log shared expenses and instantly see a personal dashboard: their own spending breakdown by category and month, plus how each new expense affects their net balance. Built with Flask + React, no native APIs needed. (native needed: No native OS APIs required; web app suffices for expense tracking and visualization.)
- Build time: estimated 60 h vs available 80 h (hours/week x 8)

| dimension | score | cited from profile | reasoning |
|---|---|---|---|
| skills | 4/4 | Python, 2 years, built Flask web apps, basic React | Founder has direct experience with Flask and React, exactly the stack needed for this web app. No new learning required. |
| budget | 4/4 | Budget (SGD): 500.0 | MVP can be built with free-tier hosting (e.g., Render, Vercel) and free database (SQLite/PostgreSQL free tier). $500 covers domain and minor costs. |
| time | 4/4 | Hours per week: 10.0, Available build time: 80 hours | Estimated 60 hours fits within 80-hour budget. Core features (expense entry, personal dashboard, balance impact) are straightforward with existing skills. |
| channel | 4/4 | Network: NTU hall Telegram groups (~300 students), NTU Fintech Club | Direct access to target users (students sharing living costs) via Telegram groups and fintech club for feedback and distribution. |

Missing: No explicit mention of UI/UX design skills, but basic React suffices for MVP, No existing user base for the new app, but Telegram groups provide initial testers

**Evidence (M2/M3)**

- [apple_11468191223] "Took the old version away which I paid premium for, now the features I was using (export) not available." (appstore, emotion 3/5, payment: current_spend) [source](https://apps.apple.com/sg/app/id349866256?see-all=reviews)
- [apple_11484531516] "The new update is a nightmare. The changes are too significant; we can't see only our expenses. The overall feeling is quite bad, and the visualisation without the bar is not good." (appstore, emotion 5/5, payment: none) [source](https://apps.apple.com/sg/app/id349866256?see-all=reviews)
- [play_0684a982-e552-4794-97db-1bc345ca260d] "tricounts mysteriously appear and disappear, it doesnt break down expenses based on the tricount only per month." (googleplay, emotion 3/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=0684a982-e552-4794-97db-1bc345ca260d)
- [play_105ab9ca-82d4-4658-add1-a809f9b7eefa] "they updated their UI in a way that is just confusing. It's much harder now to get an overview of your expenses and balance. The gap between entries is huge, so you have to scroll much more. You also can't visually tell the difference between your and someone else's expense." (googleplay, emotion 3/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=105ab9ca-82d4-4658-add1-a809f9b7eefa)
- [play_2994165f-2461-473e-8c25-198a35b9ed30] "depuis la refonte graphique de Tricount, cette application a perdu des outils précieux qui en faisaient une application complète : Visualisation rapide de l'impact d'une dépense sur soi sans rentrer dans le détail de la dépense, filtrer les dépenses qui nous impactent uniquement, chat du Tricount qu" (googleplay, emotion 3/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=2994165f-2461-473e-8c25-198a35b9ed30)
- [play_76a13ea8-8731-412c-bb5c-339c2bbe3989] "Since the update, the split per category and insights does not work at all. It used to be really helpful to see the total expenses per category." (googleplay, emotion 3/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=76a13ea8-8731-412c-bb5c-339c2bbe3989)
- [play_8c5de4b2-5059-4f93-8a65-082bea0b3b6d] "recent updates removed some very useful features (such as the ability to filter expenses to see only mine)" (googleplay, emotion 3/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=8c5de4b2-5059-4f93-8a65-082bea0b3b6d)
- [play_a5f76af7-75c6-47a9-b9c2-4e3a5dbf8b9e] "recently they changed the ui and I can't even sort the expenses anymore! :( can you please improve this back to allow sortation by category and details showing with summation?" (googleplay, emotion 3/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=a5f76af7-75c6-47a9-b9c2-4e3a5dbf8b9e)

**Competitor scan (M5)**: coverage `competitors_found`, direct 2, substitutes 1, sources appstore, googleplay

| competitor | type | price | Backup and restore | Multi-currency | Reports and statistics | Budgeting | Account and card management | Automatic tracking | Data entry | Categories | Cloud sync | Local data privacy | source |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| zero: offline expense tracker | direct | 0 SGD | x | x | x | x |  |  | x | x |  | x | [link](https://play.google.com/store/apps/details?id=com.anotherwhy.zero) |
| Wallet: Budget Expense Tracker | direct | Free; in-app purchases $0.99 - $199.98 per item | x | x | x | x | x | x |  |  |  |  | [link](https://play.google.com/store/apps/details?id=com.droid4you.application.wallet) |
| Money Manager Expense & Budget | indirect_substitute | Free; US$2.49/month; US$19.99/year | x | x | x | x | x | x | x | x | x |  | [link](https://apps.apple.com/sg/app/money-manager-expense-budget/id560481810?uo=4) |

Differentiation gaps (from 1-2 star competitor reviews):
- Data loss after an update with no way to restore offline data (Wallet: Budget Expense Tracker): "data lost after update. FAQ says can't restore if data lost offline. wth does that even mean?" [source](https://play.google.com/store/apps/details?id=com.droid4you.application.wallet&reviewId=1582c1f1-1710-4b9c-8b63-08d527c37547)
- Unexpected logout and complete loss of stored progress with no recovery (Wallet: Budget Expense Tracker): "I used it again today and all my data is gone and I got logged out. When I logged back in, all my progress has gone missing." [source](https://play.google.com/store/apps/details?id=com.droid4you.application.wallet&reviewId=f17cadac-8a7f-429f-86f8-3de5f64c6468)
- Bank reconnection wipes historical data and requires deleting the whole account (Wallet: Budget Expense Tracker): "Had to delete the whole account and reconnect it. Almost a year's worth of data is lost." [source](https://play.google.com/store/apps/details?id=com.droid4you.application.wallet&reviewId=a735ecdf-b1e8-445b-80eb-693659e32bfc)
- Re-adding a bank account loses all previously assigned transaction categories (Wallet: Budget Expense Tracker): "then it unsyncd my accounts and I had to readd my bank account like it was brand new. This meant I lost all the assigned categories." [source](https://play.google.com/store/apps/details?id=com.droid4you.application.wallet&reviewId=66abaf02-6812-4f4e-8677-a40b5c62588f)
- No backups of the database, so sync errors corrupt balances with no recovery path (Wallet: Budget Expense Tracker): "they have no way of keeping backups of their database, so now I am screwd again" [source](https://play.google.com/store/apps/details?id=com.droid4you.application.wallet&reviewId=8fd59de7-6591-4574-807e-7280904a6d62)
- Login via email link fails, locking users out of years of stored data (Wallet: Budget Expense Tracker): "I've years of data in the app that I'd rather not lose, but at the moment, I can't do anything to" [source](https://play.google.com/store/apps/details?id=com.droid4you.application.wallet&reviewId=fbc03150-d50d-4fe9-b3e5-2d7f161c3932)
- Lifetime purchase does not transfer to a new device, blocking access to stored data (Wallet: Budget Expense Tracker): "I bought lifetime access and had to switch to a new phone. i cant log in in my new device." [source](https://play.google.com/store/apps/details?id=com.droid4you.application.wallet&reviewId=f1942ac3-a678-41b4-a366-ad8915091d0b)
- Currency migration deletes old statistics because there is no conversion option (Wallet: Budget Expense Tracker): "No way to switch my old stats to euro so I had to delete them all." [source](https://play.google.com/store/apps/details?id=com.droid4you.application.wallet&reviewId=5c0907ec-fad3-44e4-99e9-82e102b19053)
