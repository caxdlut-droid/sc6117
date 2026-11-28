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

- Raw posts: 984; status counts: {'accepted': 867, 'not_pain_point': 20, 'not_complaint': 96, 'quote_not_in_source': 1}
- Pain claims with a quote: 868; unsupported (quote not in source, dropped): 1 (0.1%)
- M3 annotations downgraded (evidence phrase not in quote): 3
- M4 fit scores reset (no citation in profile): 0
- M5 prices not verifiable: 0; not published: 0
- Outputs that failed the schema twice (manual review): 0

Weight sensitivity (each weight +/-0.1): top-5 unchanged in 6/8 variants, mean Jaccard 0.9167.

## #1 Incorrect or inconsistent balance and expense-split calculations make the app unreliable and untrustworthy.

- Combined **81.64** = evidence **81.64** x fit **1.0** (evidence rank 1, top-5 stability 100%)
- Authors 30 / items 32 / platforms 2; flags: none
- Scores: frequency 1.00, emotion 0.48, recency 0.73, payment 1.00

**Founder fit (M4)**

- Leanest MVP (hypothesis, not evidence): `telegram_mini_app` - A Telegram Mini App for NTU hall groups to track shared expenses with a deterministic, auditable ledger. Users add expenses, split equally or by custom shares, and see a consistent balance for all members. Includes a 'recalculate' button that recomputes from raw entries to ensure accuracy, and a sim (native needed: No native APIs required; Telegram Mini App leverages existing Telegram groups and web skills.)
- Build time: estimated 60 h vs available 80 h (hours/week x 8)

| dimension | score | cited from profile | reasoning |
|---|---|---|---|
| skills | 4/4 | Python, 2 years, built Flask web apps, basic React | Flask backend and React frontend directly apply; Telegram Mini App uses web tech, so no new stack needed. |
| budget | 4/4 | Budget (SGD): 500.0 | MVP can be built with free tiers (Heroku/Fly.io, SQLite/Postgres free tier) and minimal Telegram bot costs, well under SGD 500. |
| time | 4/4 | Available build time: 80 hours (hours_per_week * 8 weeks) | Estimated 60 hours fits within 80-hour budget, leaving buffer for testing and iteration. |
| channel | 4/4 | Network: NTU hall Telegram groups (~300 students), NTU Fintech Club | Direct access to target users via Telegram groups; Mini App can be shared and used within existing chats. |

Missing: Telegram bot token and Mini App setup, User authentication and group management, Data persistence layer (database), Basic UI/UX design for expense entry and balance display

**Evidence (M2/M3)**

- [play_69e96732-c7bc-4fb6-953b-890affe19415] "After an unknown point it becomes *100% UNRELIABLE* and makes up that you owe when you don't. I had to create a new tricount to show the correct balance because errors kept piling up." (googleplay, emotion 4/5, payment: workaround) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=69e96732-c7bc-4fb6-953b-890affe19415)
- [apple_13811882071] "After calculating manually, I found the total that this app displayed is wrong!" (appstore, emotion 3/5, payment: workaround) [source](https://apps.apple.com/sg/app/id458023433?see-all=reviews)
- [apple_14045133426] "Not accurate, do manual count after u key in." (appstore, emotion 3/5, payment: workaround) [source](https://apps.apple.com/sg/app/id349866256?see-all=reviews)
- [play_6fcd36e7-f535-4864-9ecd-77f8098d0847] "App has a major bug which is causing different balances to appear for different members of the group, which obviously makes life harder than if we just worked it out manually. Support is 100% AI bots making false promises to fix the app." (googleplay, emotion 3/5, payment: workaround) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=6fcd36e7-f535-4864-9ecd-77f8098d0847)
- [play_ad0e0e66-3d76-4774-82c0-e9c4bee432a7] "Tomorrow i check the app again, it says i owe some more, even though nobody added nothing since i paid my share. Stupid and a waste of time, both times I manually had to check the expenses because the app is not capable of working properly." (googleplay, emotion 3/5, payment: workaround) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=ad0e0e66-3d76-4774-82c0-e9c4bee432a7)
- [play_0613f2dd-d755-4609-8c2f-d49c935414fe] "the app has a problem with synchronization!! it shows very wrong balances! it doesn't split the expenses correctly. it doesn't work." (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=0613f2dd-d755-4609-8c2f-d49c935414fe)
- [play_366692b0-c5cd-4d03-bd04-cf3157ffb287] "A algunos del grupo les dice que X le debe a Y €Z, pero a otros les muestra cosas completamente distintas. Nada hace sentido. Hemos hecho un lío en nuestro grupo de amigos porque la App está pesimamente diseñada" (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=366692b0-c5cd-4d03-bd04-cf3157ffb287)
- [play_3f550f84-372f-4333-a141-389bc0c76f39] "I was in a group where the payment breakdown didn't match between us. After I reinstalled it, it show another amount, still different. I wasted so much time reopening, reinstalling, etc. I give up." (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=3f550f84-372f-4333-a141-389bc0c76f39)

**Competitor scan (M5)**: coverage `competitors_found`, direct 3, substitutes 0, sources appstore, googleplay

| competitor | type | price | Expense splitting | Balance calculation | Debt settlement | Multi-currency | Offline access | Recurring bills | Informal debts / IOUs | Expense tracking | Expense categorization | Edit history | source |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Splitwise | direct | Free; in-app purchases $1.48 - $119.99 per item | x | x | x | x | x | x | x |  | x | x | [link](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile) |
| tricount: Split & Settle Bills | direct | 0 SGD | x | x | x | x | x |  |  | x |  |  | [link](https://play.google.com/store/apps/details?id=com.tribab.tricount.android) |
| Splid | direct | Free; in-app purchases $4.49 per item | x | x | x | x | x |  |  |  |  |  | [link](https://play.google.com/store/apps/details?id=splid.teamturtle.com.splid) |

Differentiation gaps (from 1-2 star competitor reviews):
- Balance/split calculations are reported as wrong or inconsistent, showing incorrect amounts owed, with no reliable way to verify or correct the math. (Splitwise): "Recently its calculating the group splits correctly. showing the wrong amount that is owed." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=884c1084-95b5-4381-9cb5-ce4fcaabe0b8)
- Calculations break down after a period of use, causing ongoing errors users cannot resolve. (Splitwise): "1 month it was running smoothly after that we are facing lots of issues regarding calculation 🥲..." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=1628cdd8-4b1e-48f3-97b1-919a66e63f11)
- Split logic is overly complex (currency issues, smart bifurcation, daily debit/credit notes) instead of a simple expense-divided-by-people calculation. (Splitwise): "later found out currency issues, smart bifurcation issues and every day a new debit and credit note in it...bhai saab, make it simple....expense divided by number of people." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=a4752262-cf01-4a53-837a-1fad8bed6ff1)
- The app's who-pays-what flow is inconsistent and confusing for families just tracking bills. (Splitwise): "It keeps trying to ask who is paying what amount and there is too much inconsistency" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=aa2e0ee4-c048-407d-9167-39ebc4b03198)
- No way to settle a balance as forgiven/bad debt, forcing users to record a fake payment to zero out an owed amount. (Splitwise): "there should be an option to settle money owed through "Forgive" or "Bad Debt" - currently only allows recording payment to settle." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=f781689c-27b5-4a6f-a61d-181149c8ba63)
- Partial contributions by group members are not reflected correctly, so the recorded split does not match what people actually spent. (Splitwise): "I only put 25% of the total I spent into the app, same with the other guy, while the person who suggested it put in 100% of the money they spent on the trip." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=3c3e8fb6-d701-43e6-ba9f-48542a680991)
- Settlement/payment status is unreliable, leaving users thinking everything is settled when payments never arrive. (Splitwise): "Splitwise Pay has been a huge pain with multiple folks unable to get their payments after thinking everything is settled up." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=a69945b7-d35f-4f7f-bfd2-7ed18b33628e)
- Payment attempts silently fail and only adjust the in-app balance without actually sending money, undermining trust in balances. (Splitwise): "every attempt I made to pay my shares were met with messages saying that no money would be sent and that the change was only to the balance recorded in the app." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=64ef41c4-4fa6-4aa6-aae1-f4b40498a797)
- The interface becomes confusing and unclear on small screens during active events, making it hard to work out who owes what. (Splitwise): "things are not clearly labelled or set out while an event is going on and trying to get things worked out on a normal phone screen, (Pixel9), is no longer poss" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=7132a346-9582-4eb3-8c94-9c6e2b5aeb82)
- Updates made the app confusing and broke previously simple expense tracking. (Splitwise): "it us s to be simple but some update fkedup everything and made confusing. deleted and not coming back again." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=bd57b250-266f-46dd-bb0b-648efa450350)

## #2 Users object to paying recurring subscription fees for limited or infrequently used basic functionality, finding the cost unjustified.

- Combined **74.51** = evidence **74.51** x fit **1.0** (evidence rank 4, top-5 stability 100%)
- Authors 19 / items 19 / platforms 2; flags: none
- Scores: frequency 0.87, emotion 0.46, recency 0.59, payment 1.00

**Founder fit (M4)**

- Leanest MVP (hypothesis, not evidence): `web_app` - Mobile-friendly Flask web app for splitting shared expenses among NTU hall mates. Users create groups, add expenses, and see who owes whom. No subscription—free with optional one-time 'pro' unlock (e.g., export to CSV). Deployed on free tier (Render/Fly.io) with SQLite. (native needed: No native OS APIs needed; web app suffices for expense tracking and works across devices via browser.)
- Build time: estimated 60 h vs available 80 h (hours/week x 8)

| dimension | score | cited from profile | reasoning |
|---|---|---|---|
| skills | 4/4 | Python, 2 years, built Flask web apps, basic React | Founder has direct experience building Flask web apps; basic React can enhance UI but not required. Core stack matches exactly. |
| budget | 4/4 | Budget (SGD): 500.0 | MVP can be built with free tiers (Render, SQLite) and minimal costs (domain ~SGD 15/year). Well within SGD 500. |
| time | 4/4 | Hours per week: 10.0, Available build time: 80 hours | Estimated 60 hours fits within 80-hour budget, leaving buffer for testing and deployment. |
| channel | 4/4 | Network: NTU hall Telegram groups (~300 students), NTU Fintech Club | Direct access to target users (students splitting expenses) via Telegram groups; can launch and gather feedback immediately. |

Missing: No explicit validation of willingness to pay one-time fee vs. free with optional paid features, No details on required features (e.g., multiple currencies, receipt scanning) that could increase scope

**Evidence (M2/M3)**

- [apple_13221391316] "Not a bad app but wayyyy too expensive. If you made the app and all features available for a year for $10 I would definitely pay for it every year" (appstore, emotion 3/5, payment: explicit_wtp) [source](https://apps.apple.com/sg/app/id458023433?see-all=reviews)
- [play_171b0f6b-5248-4070-8737-81a0de5241db] "This is a nifty app and I want to like it, but it endlessly nags to to subscribe to it. I'd happily pay a small one-time fee, but a monthly subscription for what you can easily replicate in a spreadsheet in 30 seconds?" (googleplay, emotion 3/5, payment: explicit_wtp) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=171b0f6b-5248-4070-8737-81a0de5241db)
- [play_570a1bf0-f66a-41d9-b6fa-fd03c4cea969] "please give me an option to pay once for a lifetime and be done with it. I don't use the app so often to pay a recurring subscription fee." (googleplay, emotion 3/5, payment: explicit_wtp) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=570a1bf0-f66a-41d9-b6fa-fd03c4cea969)
- [play_7923c2b3-3854-4f2d-ac67-09e9729ecfed] "I'm debating on leaving because I don't want a subscription, I'd rather pay a one time fee to use the app for the basic features. I'm looking around for equivalents because of the restrictions made enforcing a subscription splitwise. the limits on entry are 😑" (googleplay, emotion 3/5, payment: explicit_wtp) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=7923c2b3-3854-4f2d-ac67-09e9729ecfed)
- [play_f242e6d1-9427-4c7c-acec-de58c640f4f6] "good except I prefer a one time payment option instead of milking me forever." (googleplay, emotion 3/5, payment: explicit_wtp) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=f242e6d1-9427-4c7c-acec-de58c640f4f6)
- [play_7aadb763-7465-4f7c-803a-bd97b6ee3b80] "Now it is becoming a bit complex in the free version. I would like to opt for a one time purchase if it's reasonable. But having a subscription for trips I go once In a while is a question." (googleplay, emotion 2/5, payment: explicit_wtp) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=7aadb763-7465-4f7c-803a-bd97b6ee3b80)
- [play_e0e08442-15df-44bb-a742-0bc0976b9239] "The app is great but I don't want to pay every month for this kind of app. A down payment would be ok." (googleplay, emotion 2/5, payment: explicit_wtp) [source](https://play.google.com/store/apps/details?id=cz.destil.settleup&reviewId=e0e08442-15df-44bb-a742-0bc0976b9239)
- [play_431f7aad-dc3c-47b0-9a21-8ac72a592347] "they only want to make money, try with some other free app" (googleplay, emotion 3/5, payment: switching_intent) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=431f7aad-dc3c-47b0-9a21-8ac72a592347)

**Competitor scan (M5)**: coverage `competitors_found`, direct 4, substitutes 0, sources appstore, googleplay

| competitor | type | price | Flexible bill splitting | Multi-currency | Debt settlement / payments | Offline access | Expense tracking & totals | Export & backup | Budgeting & categorization | Recurring bills & alerts | No subscription / unlimited use | Receipt scanning (OCR) | source |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Splitwise | direct | Free; in-app purchases $1.48 - $119.99 per item | x | x | x | x | x | x | x | x |  | x | [link](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile) |
| Splid | direct | Free; in-app purchases $4.49 per item | x | x | x | x | x | x |  |  |  |  | [link](https://play.google.com/store/apps/details?id=splid.teamturtle.com.splid) |
| tricount | direct | 0 SGD | x | x | x | x | x |  |  |  | x |  | [link](https://play.google.com/store/apps/details?id=com.tribab.tricount.android) |
| SubShare: Subscription Manager | direct | Free | x |  |  |  |  |  | x | x |  |  | [link](https://apps.apple.com/sg/app/subshare-subscription-manager/id6794603046?uo=4) |

Differentiation gaps (from 1-2 star competitor reviews):
- No affordable one-time-purchase or pay-as-you-use option; users who only need occasional expense splitting are forced into recurring subscriptions. (Splitwise): "I'd happily pay a small one-time fee, but a monthly subscription for what you can easily replicate in a spreadsheet in 30 seconds?" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=171b0f6b-5248-4070-8737-81a0de5241db)
- No tiered pricing for infrequent/vacation-only users; the jump from free to full pro is too steep. (Splitwise): "have multiple pricing tier, like lite, basic, everyday user and pro for example. price it so it makes sense for people with different needs. have an option for those who only use this adhoc for vacations." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=8095aa38-a967-49d5-a14b-417f45303c9a)
- Annual-only subscription model alienates users who want to pay only when they actually use the app. (Splitwise): "instead of a "pay as you use", annual subscription has made me stop using it." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=0661d3d0-21da-42d5-ab63-af088c6fdae8)
- Free tier is so restricted that the core function (adding expenses) is unusable without paying, with no middle ground. (Splitwise): "I'm fully fine with ad supported free tier, but basic functionality like adding expenses should not be limited" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=7bc02a6c-997e-45b5-83c2-21a1094055b0)
- Paid pro tier delivers no perceived benefit over free, so the subscription feels unjustified even after purchase. (Splitwise): "pro did not provide any benefits. ..stick with the free plan" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=cc44a8b5-3e45-474a-bfd8-ea232aa54854)
- No reminder before subscription renewal/expiry, leading to surprise charges users consider unjustified. (Splitwise): "They refuse a refund after charging for a premium membership without any reminder about the expiry" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=e9d7be4b-95ca-48b1-85bb-eb57830dec5f)

## #3 Users find the redesigned interface confusing and cumbersome, making common tasks harder and reducing visibility of expense summaries and history.

- Combined **71.11** = evidence **75.85** x fit **0.938** (evidence rank 3, top-5 stability 100%)
- Authors 25 / items 53 / platforms 2; flags: none
- Scores: frequency 0.95, emotion 0.51, recency 0.48, payment 1.00

**Founder fit (M4)**

- Leanest MVP (hypothesis, not evidence): `telegram_mini_app` - A dead-simple shared-expense ledger for NTU hall groups: create a group, add members, log expenses with payer/split, and see a clear per-person balance summary and history. No accounts, no paywall, no redesign churn. Launched inside the NTU hall Telegram groups the founder already has access to. (native needed: None — core flows (ledger, balances, history) are pure CRUD; Telegram Mini App gives distribution via existing groups without app-store friction.)
- Build time: estimated 60 h vs available 80 h (hours/week x 8)

| dimension | score | cited from profile | reasoning |
|---|---|---|---|
| skills | 4/4 | Python, 2 years, built Flask web apps, basic React | Flask backend + React frontend maps directly onto a Telegram Mini App (web view). No new language or framework needed; only Telegram WebApp SDK glue, which is minor. |
| budget | 4/4 | Budget (SGD): 500.0 | Free-tier hosting (e.g., Render/Fly) plus free Postgres/SQLite and a free Telegram bot covers this well under SGD 500; no paid APIs or app-store fees required. |
| time | 3/4 | Hours per week: 10.0; Available build time: 80 hours | ~60h scope fits within the 80h budget with ~20h buffer. Minor gap: learning Telegram Mini App SDK and auth adds a few hours, but no new stack. |
| channel | 4/4 | Network: NTU hall Telegram groups (~300 students), NTU Fintech Club | The MVP ships as a Telegram Mini App, so it can be dropped directly into the ~300-student hall groups the founder already belongs to — zero acquisition cost and instant feedback loop. |

Missing: Telegram bot token / Mini App setup experience, Simple auth/user identity mapping within Telegram, Basic responsive UI polish for in-chat webview, Lightweight DB schema for groups, expenses, splits, balances

**Evidence (M2/M3)**

- [apple_10633051572] "Pay $60/year for 5 stars A recent update basically rendered this app useless." (appstore, emotion 4/5, payment: current_spend) [source](https://apps.apple.com/sg/app/id458023433?see-all=reviews)
- [play_38973e49-4bcf-4634-b8e4-40f8fe00c0e6] "I already paid for previous "legacy" app and I am not happy with this business model, when you scam your former users." (googleplay, emotion 4/5, payment: current_spend) [source](https://play.google.com/store/apps/details?id=cz.destil.settleup&reviewId=38973e49-4bcf-4634-b8e4-40f8fe00c0e6)
- [play_3e03195d-de4b-47ed-a487-3215e3c67fcc] "Used to be the best. Now hating it for the same reasons described everywhere. On to Tricount." (googleplay, emotion 5/5, payment: switching_intent) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=3e03195d-de4b-47ed-a487-3215e3c67fcc)
- [play_f0d38c73-ab9f-4fa3-9a0b-39b538ba50da] "switched from Splitwise. UI is unintuitive and confusing." (googleplay, emotion 3/5, payment: switching_intent) [source](https://play.google.com/store/apps/details?id=cz.destil.settleup&reviewId=f0d38c73-ab9f-4fa3-9a0b-39b538ba50da)
- [play_fae41aa6-8533-4982-841b-20d00d1c0d7c] "Not like it at all, I will use another ap which is easy to use" (googleplay, emotion 3/5, payment: switching_intent) [source](https://play.google.com/store/apps/details?id=cz.destil.settleup&reviewId=fae41aa6-8533-4982-841b-20d00d1c0d7c)
- [play_3e6a5994-7c01-40f1-b31f-d2ab43dccc86] "The user interface and design is trash, and does not do a good job of showing who owes who what. It attempts to, but it is not clear" (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=cz.destil.settleup&reviewId=3e6a5994-7c01-40f1-b31f-d2ab43dccc86)
- [play_7132a346-9582-4eb3-8c94-9c6e2b5aeb82] "As soon as things are on a small screen and things start getting busy, this turns into the worst app in the world. things are not clearly labelled or set out while an event is going on and trying to get things worked out on a normal phone screen, (Pixel9), is no longer possible." (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=7132a346-9582-4eb3-8c94-9c6e2b5aeb82)
- [play_9df01076-6708-4945-a99b-007b8581d6cf] "How on God's green Earth do you use this thing?!!? Super annoyed!!!!" (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=cz.destil.settleup&reviewId=9df01076-6708-4945-a99b-007b8581d6cf)

**Competitor scan (M5)**: coverage `competitors_found`, direct 4, substitutes 0, sources appstore, googleplay

| competitor | type | price | Expense history and summaries | Debt settlement / payments | Multi-currency | Offline and sync | Flexible splitting | Export and backup | Groups and sharing | Receipts and photos | Recurring and income | Integrated payments | source |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Splitwise | direct | Free; in-app purchases $1.48 - $119.99 per item | x | x | x | x | x | x | x | x | x | x | [link](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile) |
| Splid | direct | Free; in-app purchases $4.49 per item | x | x | x | x |  | x | x |  |  |  | [link](https://play.google.com/store/apps/details?id=splid.teamturtle.com.splid) |
| tricount: Split & Settle Bills | direct | 0 SGD | x | x | x | x | x |  |  | x |  |  | [link](https://play.google.com/store/apps/details?id=com.tribab.tricount.android) |
| Settle Up – Group Expenses | direct | Free; in-app purchases $1.21 - $209.98 per item | x | x | x | x | x | x | x | x | x |  | [link](https://play.google.com/store/apps/details?id=cz.destil.settleup) |

Differentiation gaps (from 1-2 star competitor reviews):
- Redesigned interface is confusing and unintuitive, making the app harder to use than before. (Splitwise): "it us s to be simple but some update fkedup everything and made confusing. deleted and not coming back again." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=bd57b250-266f-46dd-bb0b-648efa450350)
- App has become complicated and non-intuitive, requiring excessive data entry. (Splitwise): "aplikacja zrobiła się skomplikowana i nieintuicyjna, ale za to każe sobie podawać dużo danych i płacić już jak uda ci się wpisać pierwszy wydatek. brawo!" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=22db2b13-7dcf-4617-8e28-5f61eae9d32a)
- On small phone screens with busy groups, labels and layout are unclear, making it hard to track what is owed. (Splitwise): "things are not clearly labelled or set out while an event is going on and trying to get things worked out on a normal phone screen, (Pixel9), is no longer poss" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=7132a346-9582-4eb3-8c94-9c6e2b5aeb82)
- Core actions like recording a payment are hard to find and not intuitive. (Splitwise): "Poorly constructed, e.g. Record a payment is hard to find. These sorts of things should be intuitive." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=b8bfef4a-c010-4052-a999-cd7467c4d81c)
- App is too convoluted and over-engineered for simple expense tracking needs. (Splitwise): "Too convoluted for my needs. The app wants to hook too deep." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=e10531c8-c2e3-4a6a-bda8-7b37fd68ad5d)
- Steep learning curve and slow operation make setup and use cumbersome. (Splitwise): "slow operation and. huge learning curve to set up and work ...latest free version" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=afce49a6-6ed5-450d-89a8-04596a1be119)
- Complex split logic creates inconsistency and confusion for families just tracking bills. (Splitwise): "Not user friendly for families that just want to track bills. It keeps trying to ask who is paying what amount and there is too much inconsistency" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=aa2e0ee4-c048-407d-9167-39ebc4b03198)
- Users want a simpler model (expense divided by number of people) instead of complex bifurcation and daily debit/credit notes. (Splitwise): "later found out currency issues, smart bifurcation issues and every day a new debit and credit note in it...bhai saab, make it simple....expense divided by number of people." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=a4752262-cf01-4a53-837a-1fad8bed6ff1)
- Split calculations show wrong amounts owed, reducing trust in expense summaries. (Splitwise): "Recently its calculating the group splits correctly. showing the wrong amount that is owed." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=884c1084-95b5-4381-9cb5-ce4fcaabe0b8)
- Calculation issues appear after a month of use, undermining expense history accuracy. (Splitwise): "1 month it was running smoothly after that we are facing lots of issues regarding calculation 🥲..." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=1628cdd8-4b1e-48f3-97b1-919a66e63f11)
- Missing basic categories like accommodation make expense entry and summaries harder. (Splitwise): "the categories are a joke. no accommodation category???" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=43f5000b-49a5-42a5-b74c-de5447c76fca)
- No option to settle owed money via Forgive or Bad Debt, limiting how users can close out balances. (Splitwise): "and there should be an option to settle money owed through "Forgive" or "Bad Debt" - currently only allows recording payment to settle." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=f781689c-27b5-4a6f-a61d-181149c8ba63)

## #4 Expense data fails to save, sync, or load reliably, causing long delays, endless loading, and inaccessible records.

- Combined **56.25** = evidence **64.28** x fit **0.875** (evidence rank 5, top-5 stability 75%)
- Authors 108 / items 113 / platforms 1; flags: low_evidence, single_platform
- Scores: frequency 1.00, emotion 0.52, recency 0.56, payment 0.40

**Founder fit (M4)**

- Leanest MVP (hypothesis, not evidence): `telegram_mini_app` - A Telegram Mini App for shared expense tracking with reliable local-first storage (IndexedDB) and optional cloud sync via Telegram CloudStorage. Users create groups, add expenses, and view balances. Data persists locally and syncs across devices when online, with conflict resolution. Built with Pyth (native needed: No native OS APIs required; Telegram Mini App provides sufficient access to Telegram user identity and cloud storage.)
- Build time: estimated 70 h vs available 80 h (hours/week x 8)

| dimension | score | cited from profile | reasoning |
|---|---|---|---|
| skills | 3/4 | Python, 2 years, built Flask web apps, basic React | Founder has Flask and basic React experience, but Telegram Mini App requires learning Telegram Web Apps API and IndexedDB for local-first sync. Minor learning gap, doable within 8 weeks. |
| budget | 4/4 | Budget (SGD): 500.0 | MVP can be built with free tiers: Telegram Bot API, Flask on free hosting (e.g., Render), and client-side storage. No additional capital needed. |
| time | 3/4 | Hours per week: 10.0, Available build time: 80 hours | Estimated 70 hours fits within 80-hour budget, but requires efficient learning of Telegram Mini App APIs and sync logic. Tight but feasible. |
| channel | 4/4 | Network: NTU hall Telegram groups (~300 students), NTU Fintech Club | Direct access to target users via Telegram groups enables immediate distribution and feedback. Telegram Mini App aligns perfectly with existing channel. |

Missing: Experience with Telegram Mini App development, Knowledge of local-first sync and conflict resolution, Backend hosting and database setup (free tier)

**Evidence (M2/M3)**

- [play_4c563861-490c-4300-bf93-fd52ef7c54a2] "After archiving the file it is not getting restored, it is a very useless app, I will have to enter all the entries again, I will download some other app." (googleplay, emotion 4/5, payment: switching_intent) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=4c563861-490c-4300-bf93-fd52ef7c54a2)
- [play_bf03201e-1638-4e7f-9999-ef464a9edf8e] "there have been a lot of bugs recently with all the data keep deleting itself, so frustrating... I filled so many entries and all of sudden, nothing at all. Happened many times already. Not sure I'll continue using it since the app it is not reliable" (googleplay, emotion 4/5, payment: switching_intent) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=bf03201e-1638-4e7f-9999-ef464a9edf8e)
- [play_f811a9c1-cb89-4e29-a5e7-9126c847a2bc] "I had to log in again. Trips are visible but all expenses disappeared. This app cannot be trusted and is completely useless. Just a total loss of time." (googleplay, emotion 5/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=f811a9c1-cb89-4e29-a5e7-9126c847a2bc)
- [play_10591d76-5c3f-44f5-a449-b01f774fb964] "Expenses were out of sync in my device, so I logged out and in to force refresh it. now it is completely empty and only my partner can see the expenses. unusable." (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=10591d76-5c3f-44f5-a449-b01f774fb964)
- [play_161f762f-c749-4f5e-8637-16e1c02d3808] "they wiped all my exspenses because i went into one category and backed without editing or saving. ALLL MY EXSPENSES ARE GONE. I am sharing these exspenses with a friend." (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=161f762f-c749-4f5e-8637-16e1c02d3808)
- [play_561255ef-6e11-4ee9-a021-fb9a1775f09e] "tricounts keep disappearing. app is unusable now." (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=561255ef-6e11-4ee9-a021-fb9a1775f09e)
- [play_6c09d74a-dfe2-4c08-ad8c-a17e896f45cd] "The tricount never updates. I do not see spends added by others. Base currency can not be update after account creation. Still a terrible product. Completely unusable" (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=6c09d74a-dfe2-4c08-ad8c-a17e896f45cd)
- [play_74a8fa4c-6ae3-4e79-a5e9-f8778892b488] "app doesn't load on a Sunday evening. Invest in servers. not being able to use the app after a weekend with friends makes the app useless" (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=74a8fa4c-6ae3-4e79-a5e9-f8778892b488)

**Competitor scan (M5)**: coverage `competitors_found`, direct 4, substitutes 0, sources appstore, googleplay

| competitor | type | price | Multi-currency | Budgets and reports | Cloud sync and backup | Expense and income logging | Accounts and wallets | Recurring transactions | Export options | Bill and subscription tracking | Offline access | Bank connection and import | source |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Trackwallet: Budget & Expenses | direct | Free; in-app purchases $1.49 - $39.99 per item | x | x |  | x | x | x | x |  | x |  | [link](https://play.google.com/store/apps/details?id=pw.ninthfi.myincome) |
| Wallet: Budget Expense Tracker | direct | Free; in-app purchases $0.99 - $199.98 per item | x | x | x |  |  |  |  | x |  | x | [link](https://play.google.com/store/apps/details?id=com.droid4you.application.wallet) |
| Money Tracker - Expense & Budget | direct | Free; in-app purchases $4.48 - $36.90 per item | x | x | x | x | x |  | x | x |  |  | [link](https://play.google.com/store/apps/details?id=com.freeman.moneymanager) |
| Money Manager Expense & Budget | direct | Free; subscription US$2.49/month, US$19.99/year | x | x | x | x | x | x |  |  |  |  | [link](https://apps.apple.com/sg/app/money-manager-expense-budget/id560481810?uo=4) |

Differentiation gaps (from 1-2 star competitor reviews):
- No way to downgrade to a stable older version when the latest update breaks the app, trapping users with years of data. (Trackwallet: Budget & Expenses): "latest 2 or 3 versions has bug, crashes alot, this one 6.3.1 stuck alwàys 8 out of 10 times. you cant even type. if there is any way to downgrade to older versions pls help? i have nearly 2yrs of data so i cant use onother app" [source](https://play.google.com/store/apps/details?id=pw.ninthfi.myincome&reviewId=9e3f8073-3f8b-4490-8491-c0e1be1d6e2a)
- CSV backups cannot actually be restored, so exported data is a dead end. (Trackwallet: Budget & Expenses): "used export function and was told I could restore backups with premium but you cannot restore CSV backups. USELESS *AVOID*" [source](https://play.google.com/store/apps/details?id=pw.ninthfi.myincome&reviewId=44de825f-a655-4439-8357-5e083228aa3e)
- No free backup option, so users lose years of records with no recovery path. (Trackwallet: Budget & Expenses): "no backup on the free version, id lost 3 years from statistics..." [source](https://play.google.com/store/apps/details?id=pw.ninthfi.myincome&reviewId=a88d549c-23aa-4b4b-89eb-dec2a321abc9)
- Automatic backup silently turns itself off, leaving users unprotected without warning. (Trackwallet: Budget & Expenses): "automatic backup setting keeps getting turned off on its own" [source](https://play.google.com/store/apps/details?id=pw.ninthfi.myincome&reviewId=0f1d90fa-c8b5-40dd-8121-307022505b8d)
- Restore button does not work, so paid users cannot recover their data. (Trackwallet: Budget & Expenses): "Does the restore button work?" [source](https://play.google.com/store/apps/details?id=pw.ninthfi.myincome&reviewId=151791fb-01e2-4127-988e-a57110d97654)
- Restore fails when logging in from a second device, blocking cross-device access to records. (Trackwallet: Budget & Expenses): "How to login from second device, restore doesn't work" [source](https://play.google.com/store/apps/details?id=pw.ninthfi.myincome&reviewId=0ad17cb4-4329-4e30-9dc9-63f6214452fd)
- Restore option does not work after a lifetime purchase, leaving paid users without their data. (Trackwallet: Budget & Expenses): "I subscribed to Lifetime option by paying Rs 1349.00 but payment is not updated yet. There is a restore option is their but it doesn't working..Pl fix the Issue." [source](https://play.google.com/store/apps/details?id=pw.ninthfi.myincome&reviewId=a036fa9c-d798-4861-9efb-858625dbc213)
- Data is lost after changing phones even though the user paid for backups. (Trackwallet: Budget & Expenses): "Changed my phone and lost all data even though I paid to have backups" [source](https://play.google.com/store/apps/details?id=pw.ninthfi.myincome&reviewId=8e8b909c-f57f-41d6-ab03-82e590bba3f3)
- No import function, so users cannot transfer existing expense data into the app. (Trackwallet: Budget & Expenses): "the lack of an import function means I can't transfer my data, which is a major downside" [source](https://play.google.com/store/apps/details?id=pw.ninthfi.myincome&reviewId=c3814178-af62-4af6-90d0-19860f834c4e)
- Premium users still cannot sync data across multiple devices. (Trackwallet: Budget & Expenses): "Pay and get premium but can't even have it synced across multiple device." [source](https://play.google.com/store/apps/details?id=pw.ninthfi.myincome&reviewId=8caef968-d0f9-4621-90ae-a9b7b13a25d7)
- Cloud backup sync across devices does not work even after purchase. (Trackwallet: Budget & Expenses): "Cloud backup sync across devices... Not working.. Pls help... I've made a purchase.." [source](https://play.google.com/store/apps/details?id=pw.ninthfi.myincome&reviewId=43f14a20-60a8-4950-882e-73148113db1a)
- Login sync gets stuck, making the app non-functional and records inaccessible. (Wallet: Budget Expense Tracker): "when I try to login it tries to sync my data but it gets stuck in this process , it's basically non functional" [source](https://play.google.com/store/apps/details?id=com.droid4you.application.wallet&reviewId=9aa76c57-43d1-485a-bb9c-74f92e3b788f)
- All data disappears and the user is logged out, with no recovery of records. (Wallet: Budget Expense Tracker): "I used it again today and all my data is gone and I got logged out. When I logged back in, all my progress has gone missing." [source](https://play.google.com/store/apps/details?id=com.droid4you.application.wallet&reviewId=f17cadac-8a7f-429f-86f8-3de5f64c6468)
- Lifetime purchase does not reflect in the app, blocking access to paid backup/sync features. (Wallet: Budget Expense Tracker): "i already paid lifetime subscription and it deducted on my e wallet, but it does not reflect on the app" [source](https://play.google.com/store/apps/details?id=com.droid4you.application.wallet&reviewId=ca200447-04a4-47dd-af51-5500336f43c1)
- Cannot log in on a new device after buying lifetime access, so records are inaccessible. (Wallet: Budget Expense Tracker): "I bought lifetime access and had to switch to a new phone. i cant log in in my new device." [source](https://play.google.com/store/apps/details?id=com.droid4you.application.wallet&reviewId=f1942ac3-a678-41b4-a366-ad8915091d0b)
- Premium payment only sometimes records the transaction, causing unreliable expense data. (Wallet: Budget Expense Tracker): "paid for premium and only sometimes record the payment made" [source](https://play.google.com/store/apps/details?id=com.droid4you.application.wallet&reviewId=8ac51c57-4d73-4e95-bab0-5af0c8e21d87)
- Budget feature hangs the app, preventing reliable saving/loading of budget data. (Trackwallet: Budget & Expenses): "Budgets feature has a bug. App hangs everytime I try to use it. I could create a couple of budgets and view them, but can't use them. This isssue has persisted for over a yeaf despite the team claiming to fix it." [source](https://play.google.com/store/apps/details?id=pw.ninthfi.myincome&reviewId=760e1aa2-f4e2-4046-bcec-675cf8595e2d)
- Balances become inaccurate after entry, forcing users to manually double-check and edit records. (Trackwallet: Budget & Expenses): "if i have 1000 on my cash and i spend 650 in one day my cash should be 350 but when you check the remaining" [source](https://play.google.com/store/apps/details?id=pw.ninthfi.myincome&reviewId=70f2bd88-6c15-4bab-9fde-df52e0e83b56)
- Frequent crashes interrupt saving and loading of expense data. (Wallet: Budget Expense Tracker): "crashes way to often" [source](https://play.google.com/store/apps/details?id=com.droid4you.application.wallet&reviewId=e82a7622-db4d-445d-a58c-762e7b673315)

## #5 Charged for premium membership without expiry reminder, and refund refused.

- Combined **51.55** = evidence **51.55** x fit **1.0** (evidence rank 10, top-5 stability 0%)
- Authors 1 / items 1 / platforms 1; flags: low_evidence, single_platform
- Scores: frequency 0.20, emotion 0.75, recency 0.92, payment 0.33

**Founder fit (M4)**

- Leanest MVP (hypothesis, not evidence): `telegram_bot` - A Telegram bot for NTU hall groups that lets students log shared expenses (e.g., groceries, utilities) and automatically tracks who owes whom. It sends reminders for upcoming subscription expiries (e.g., premium memberships) to avoid surprise charges, and provides a simple ledger with balances. Buil (native needed: No native APIs required; Telegram bot leverages existing group channels and founder's Python skills.)
- Build time: estimated 60 h vs available 80 h (hours/week x 8)

| dimension | score | cited from profile | reasoning |
|---|---|---|---|
| skills | 4/4 | Python, 2 years, built Flask web apps, basic React | Python experience directly applies to Telegram bot development; Flask knowledge helps with any web components; no new major skills needed. |
| budget | 4/4 | Budget (SGD): 500.0 | MVP can be built with free tiers (Telegram API, SQLite, free hosting) and minimal costs, well within SGD 500. |
| time | 4/4 | Available build time: 80 hours (hours_per_week * 8 weeks) | Estimated 60 hours to build, leaving buffer within 80-hour window; founder can execute within 8 weeks at 10 hrs/week. |
| channel | 4/4 | Network: NTU hall Telegram groups (~300 students), NTU Fintech Club | Direct access to target users via existing Telegram groups; bot can be deployed and promoted immediately within these channels. |

Missing: No existing bot or ledger prototype, Limited validation beyond one user quote, No clear monetization strategy

**Evidence (M2/M3)**

- [play_e9d7be4b-95ca-48b1-85bb-eb57830dec5f] "They refuse a refund after charging for a premium membership without any reminder about the expiry" (googleplay, emotion 4/5, payment: current_spend) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=e9d7be4b-95ca-48b1-85bb-eb57830dec5f)
