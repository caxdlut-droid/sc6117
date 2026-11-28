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

- Combined **51.02** = evidence **81.64** x fit **0.625** (evidence rank 1, top-5 stability 100%)
- Authors 30 / items 32 / platforms 2; flags: none
- Scores: frequency 1.00, emotion 0.48, recency 0.73, payment 1.00
- Solution concept (hypothesis, not evidence): A minimal expense-splitting web app with a deterministic, auditable ledger and per-member balance view that guarantees every member sees the same correct total.

**Founder fit (M4)**

| dimension | what this MVP needs (hypothesis) | score | cited from profile | reason |
|---|---|---|---|---|
| skills | Build a web/mobile expense-splitting app with a correct, auditable balance engine (deterministic split math, per-member ledgers, rounding handling) plus basic UI. | 3/4 | Python, 2 years, built Flask web apps, basic React | Flask + React covers a web MVP and the core challenge is correct ledger math, which Python suits; no mobile-native experience though the pain is reported on app stores. |
| budget | Cover hosting, domain, and app-store fees (~S$150-250) plus small user-acquisition spend for first users. | 3/4 | Budget (SGD): 500.0 | S$500 covers cheap hosting and one store fee, but leaves little for both iOS and Android stores plus marketing. |
| time | ~100-150 hours to build and test a correct split engine and UI within ~8 weeks. | 1/4 | Hours per week: 10.0 | 10 hrs/week gives ~80 hours in 8 weeks, below the ~100-150 needed for a trustworthy, well-tested balance engine. |
| channel | Direct access to people who split shared expenses (students/housemates) to test and seed the app. | 3/4 | NTU hall Telegram groups (~300 students), NTU Fintech Club | Hall Telegram groups are exactly students splitting living costs, a strong seed channel; Fintech Club adds reach but is less directly the pain group. |

Missing: no mobile app development experience (pain reported on Google Play/App Store), insufficient weekly hours to build and test a reliable ledger in 8 weeks, budget tight for both app-store fees and user acquisition, no evidence of QA/testing experience for financial correctness

**Evidence (M2/M3)**

- [play_69e96732-c7bc-4fb6-953b-890affe19415] "After an unknown point it becomes *100% UNRELIABLE* and makes up that you owe when you don't. I had to create a new tricount to show the correct balance because errors kept piling up." (googleplay, emotion 4/5, payment: workaround) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=69e96732-c7bc-4fb6-953b-890affe19415)
- [apple_13811882071] "After calculating manually, I found the total that this app displayed is wrong!" (appstore, emotion 3/5, payment: workaround) [source](https://apps.apple.com/sg/app/id458023433?see-all=reviews)
- [apple_14045133426] "Not accurate, do manual count after u key in." (appstore, emotion 3/5, payment: workaround) [source](https://apps.apple.com/sg/app/id349866256?see-all=reviews)
- [play_6fcd36e7-f535-4864-9ecd-77f8098d0847] "App has a major bug which is causing different balances to appear for different members of the group, which obviously makes life harder than if we just worked it out manually. Support is 100% AI bots making false promises to fix the app." (googleplay, emotion 3/5, payment: workaround) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=6fcd36e7-f535-4864-9ecd-77f8098d0847)
- [play_ad0e0e66-3d76-4774-82c0-e9c4bee432a7] "Tomorrow i check the app again, it says i owe some more, even though nobody added nothing since i paid my share. Stupid and a waste of time, both times I manually had to check the expenses because the app is not capable of working properly." (googleplay, emotion 3/5, payment: workaround) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=ad0e0e66-3d76-4774-82c0-e9c4bee432a7)
- [play_0613f2dd-d755-4609-8c2f-d49c935414fe] "the app has a problem with synchronization!! it shows very wrong balances! it doesn't split the expenses correctly. it doesn't work." (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=0613f2dd-d755-4609-8c2f-d49c935414fe)
- [play_366692b0-c5cd-4d03-bd04-cf3157ffb287] "A algunos del grupo les dice que X le debe a Y €Z, pero a otros les muestra cosas completamente distintas. Nada hace sentido. Hemos hecho un lío en nuestro grupo de amigos porque la App está pesimamente diseñada" (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=366692b0-c5cd-4d03-bd04-cf3157ffb287)
- [play_3f550f84-372f-4333-a141-389bc0c76f39] "I was in a group where the payment breakdown didn't match between us. After I reinstalled it, it show another amount, still different. I wasted so much time reopening, reinstalling, etc. I give up." (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=3f550f84-372f-4333-a141-389bc0c76f39)

**Competitor scan (M5)**: coverage `competitors_found`, direct 3, substitutes 1, sources appstore, googleplay

| competitor | type | price | Balance overviews | Multi-currency | Offline and sync | Expense splitting and calculations | Debt settlement and payments | Groups and shared accounts | Expense tracking and categorization | Recurring bills and subscriptions | Informal debts and IOUs | Audit trail and history | source |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Splitwise | direct | Free; in-app purchases $1.48 - $119.99 per item | x | x | x | x | x | x | x | x | x | x | [link](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile) |
| tricount: Split & Settle Bills | direct | 0 SGD | x | x | x | x | x |  | x |  |  |  | [link](https://play.google.com/store/apps/details?id=com.tribab.tricount.android) |
| Splid | direct | Free; in-app purchases $4.49 per item | x | x | x | x | x | x |  |  |  |  | [link](https://play.google.com/store/apps/details?id=splid.teamturtle.com.splid) |
| Wallet: Budget Expense Tracker | indirect_substitute | Free; in-app purchases $0.99 - $199.98 per item | x | x | x |  |  | x | x | x |  |  | [link](https://play.google.com/store/apps/details?id=com.droid4you.application.wallet) |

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

- Combined **46.57** = evidence **74.51** x fit **0.625** (evidence rank 4, top-5 stability 100%)
- Authors 19 / items 19 / platforms 2; flags: none
- Scores: frequency 0.87, emotion 0.46, recency 0.59, payment 1.00
- Solution concept (hypothesis, not evidence): A no-subscription expense-splitting web app for students and flatmates with a single one-time lifetime payment for basic features.

**Founder fit (M4)**

| dimension | what this MVP needs (hypothesis) | score | cited from profile | reason |
|---|---|---|---|---|
| skills | Build a simple expense-splitting web/mobile app with one-time payment and basic sync, using Python/Flask plus a light frontend. | 3/4 | Python, 2 years, built Flask web apps, basic React | Flask and basic React cover a web MVP; mobile app-store build and payments integration are gaps but a web-first MVP is feasible. |
| budget | Cover hosting, domain, payment processing fees and app-store fees (~S$150-300) plus small user-acquisition spend. | 3/4 | Budget (SGD): 500.0 | S$500 covers hosting, domain and one app-store fee; tight if both stores and paid marketing are needed. |
| time | ~100-150 hours to ship a minimal splitting app with one-time payment in about 8 weeks. | 1/4 | Hours per week: 10.0 | 10 hrs/week gives ~80 hours in 8 weeks, below the ~100-150 needed; scope must be cut sharply. |
| channel | Reach expense-splitting app users (students, flatmates, trip groups) who resent subscriptions. | 3/4 | NTU hall Telegram groups (~300 students), NTU Fintech Club | Students and flatmates splitting costs are directly reachable via hall Telegram groups and the fintech club, though app-store reviewers are not. |

Missing: no mobile app development experience, no payment/subscription integration experience, limited hours (10/week) for an 8-week MVP, no direct access to app-store reviewers who reported the pain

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

| competitor | type | price | Expense splitting | Debt settlement / payments | Multi-currency | Offline access | Expense tracking and totals | Export and backup | Group and friend management | Recurring bills | Multiple payers | No subscriptions / free core | source |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Splitwise | direct | Free; in-app purchases $1.48 - $119.99 per item | x | x | x | x | x | x | x | x | x |  | [link](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile) |
| Splid | direct | Free; in-app purchases $4.49 per item | x | x | x | x | x | x |  |  |  |  | [link](https://play.google.com/store/apps/details?id=splid.teamturtle.com.splid) |
| tricount | direct | 0 SGD | x | x | x | x | x |  |  |  |  | x | [link](https://play.google.com/store/apps/details?id=com.tribab.tricount.android) |
| Splitwise | direct | 0 SGD | x | x | x | x | x | x | x | x | x |  | [link](https://play.google.com/store/apps/details?id=None) |

Differentiation gaps (from 1-2 star competitor reviews):
- No affordable one-time-purchase or pay-as-you-use option; users who only need occasional expense splitting are forced into recurring subscriptions. (Splitwise): "I'd happily pay a small one-time fee, but a monthly subscription for what you can easily replicate in a spreadsheet in 30 seconds?" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=171b0f6b-5248-4070-8737-81a0de5241db)
- No tiered pricing for infrequent/vacation-only users; the jump from free to full pro is too steep. (Splitwise): "have multiple pricing tier, like lite, basic, everyday user and pro for example. price it so it makes sense for people with different needs. have an option for those who only use this adhoc for vacations." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=8095aa38-a967-49d5-a14b-417f45303c9a)
- Annual-only subscription model alienates users who want to pay only when they actually use the app. (Splitwise): "instead of a "pay as you use", annual subscription has made me stop using it." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=0661d3d0-21da-42d5-ab63-af088c6fdae8)
- Free tier is so restricted that the core function (adding expenses) is unusable without paying, with no middle ground. (Splitwise): "I'm fully fine with ad supported free tier, but basic functionality like adding expenses should not be limited" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=7bc02a6c-997e-45b5-83c2-21a1094055b0)
- Paid pro tier delivers no perceived benefit over free, so the subscription feels unjustified even after purchase. (Splitwise): "pro did not provide any benefits. ..stick with the free plan" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=cc44a8b5-3e45-474a-bfd8-ea232aa54854)
- No reminder before subscription renewal/expiry, leading to surprise charges users consider unjustified. (Splitwise): "They refuse a refund after charging for a premium membership without any reminder about the expiry" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=e9d7be4b-95ca-48b1-85bb-eb57830dec5f)

## #3 Expense data fails to save, sync, or load reliably, causing long delays, endless loading, and inaccessible records.

- Combined **36.16** = evidence **64.28** x fit **0.562** (evidence rank 5, top-5 stability 75%)
- Authors 108 / items 113 / platforms 1; flags: low_evidence, single_platform
- Scores: frequency 1.00, emotion 0.52, recency 0.56, payment 0.40
- Solution concept (hypothesis, not evidence): A student-focused shared-expense web app with reliable cloud persistence, automatic sync, and recoverable history so entries never vanish.

**Founder fit (M4)**

| dimension | what this MVP needs (hypothesis) | score | cited from profile | reason |
|---|---|---|---|---|
| skills | Build a reliable expense-splitting web/mobile app with persistent storage, sync across devices, and account recovery — needs backend, database, and sync logic. | 2/4 | Python, 2 years, built Flask web apps, basic React | Flask and Python can cover a backend with a database, but 'basic React' and no stated mobile or sync/offline experience leaves a clear gap for reliable multi-device sync. |
| budget | About S$300-500 for hosting, database, domain, and app-store fees to launch and support first users. | 3/4 | Budget (SGD): 500.0 | S$500 can cover basic hosting, a managed database, and one app-store fee, though it is tight for both stores and paid tooling. |
| time | ~120-160 hours to build a reliable syncing expense app with auth, storage, and recovery in about 8 weeks. | 1/4 | Hours per week: 10.0 | 10 hours/week over 8 weeks is only ~80 hours, well short of the ~120-160 hours needed for a robust sync-and-recovery MVP. |
| channel | Direct access to people who split shared expenses (students, flatmates, travellers) to recruit testers and early users. | 3/4 | NTU hall Telegram groups (~300 students), NTU Fintech Club | Hall Telegram groups and a fintech club give direct reach to students who split shared living costs, a strong match, though not to the broader traveller segment. |

Missing: no mobile app development experience, no stated experience with sync, offline storage, or data reliability engineering, budget too small for both app-store fees plus paid infrastructure, only ~80 hours available vs ~120-160 needed, no access to traveller segment of the pain reporters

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

## #4 Users find the redesigned interface confusing and cumbersome, making common tasks harder and reducing visibility of expense summaries and history.

- Combined **28.44** = evidence **75.85** x fit **0.375** (evidence rank 3, top-5 stability 100%)
- Authors 25 / items 53 / platforms 2; flags: none
- Scores: frequency 0.95, emotion 0.51, recency 0.48, payment 1.00
- Solution concept (hypothesis, not evidence): A simple mobile expense-splitting app with a clean, intuitive interface and prominent expense summaries and history, targeting frustrated users of cluttered incumbents like Splitwise.

**Founder fit (M4)**

| dimension | what this MVP needs (hypothesis) | score | cited from profile | reason |
|---|---|---|---|---|
| skills | Build a mobile expense-splitting app (iOS/Android) with clear expense summaries and history, requiring mobile UI development beyond basic web skills. | 1/4 | Python, 2 years, built Flask web apps, basic React | Has backend Python/Flask and basic React, but no mobile (iOS/Android) development experience, which is core to replacing a mobile app users complain about. |
| budget | Cover app-store fees (~S$150), hosting, and initial user acquisition for a consumer mobile app, likely S$300-500 minimum. | 2/4 | Budget (SGD): 500.0 | S$500 can cover store fees and basic hosting but leaves little for design, testing devices, or marketing to reach paying users. |
| time | ~120-160 hours to build a usable mobile MVP with expense summaries and history in about 8 weeks. | 1/4 | Hours per week: 10.0 | 10 hrs/week over 8 weeks is ~80 hours, well short of the ~120-160 hours a mobile MVP needs, especially without mobile experience. |
| channel | Reach existing users of expense-splitting apps (Splitwise/Tricount users) who report UI pain, e.g. via app communities or shared-expense groups. | 2/4 | Network: NTU hall Telegram groups (~300 students), NTU Fintech Club | NTU students likely split shared living costs, giving some access to the pain group, but not direct reach to the paying app users quoted on app stores. |

Missing: no mobile (iOS/Android) development experience, insufficient budget for design, devices and user acquisition, too few weekly hours to ship a mobile MVP in 8 weeks, no direct channel to existing paying users of the incumbent app

**Evidence (M2/M3)**

- [apple_10633051572] "Pay $60/year for 5 stars A recent update basically rendered this app useless." (appstore, emotion 4/5, payment: current_spend) [source](https://apps.apple.com/sg/app/id458023433?see-all=reviews)
- [play_38973e49-4bcf-4634-b8e4-40f8fe00c0e6] "I already paid for previous "legacy" app and I am not happy with this business model, when you scam your former users." (googleplay, emotion 4/5, payment: current_spend) [source](https://play.google.com/store/apps/details?id=cz.destil.settleup&reviewId=38973e49-4bcf-4634-b8e4-40f8fe00c0e6)
- [play_3e03195d-de4b-47ed-a487-3215e3c67fcc] "Used to be the best. Now hating it for the same reasons described everywhere. On to Tricount." (googleplay, emotion 5/5, payment: switching_intent) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=3e03195d-de4b-47ed-a487-3215e3c67fcc)
- [play_f0d38c73-ab9f-4fa3-9a0b-39b538ba50da] "switched from Splitwise. UI is unintuitive and confusing." (googleplay, emotion 3/5, payment: switching_intent) [source](https://play.google.com/store/apps/details?id=cz.destil.settleup&reviewId=f0d38c73-ab9f-4fa3-9a0b-39b538ba50da)
- [play_fae41aa6-8533-4982-841b-20d00d1c0d7c] "Not like it at all, I will use another ap which is easy to use" (googleplay, emotion 3/5, payment: switching_intent) [source](https://play.google.com/store/apps/details?id=cz.destil.settleup&reviewId=fae41aa6-8533-4982-841b-20d00d1c0d7c)
- [play_3e6a5994-7c01-40f1-b31f-d2ab43dccc86] "The user interface and design is trash, and does not do a good job of showing who owes who what. It attempts to, but it is not clear" (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=cz.destil.settleup&reviewId=3e6a5994-7c01-40f1-b31f-d2ab43dccc86)
- [play_7132a346-9582-4eb3-8c94-9c6e2b5aeb82] "As soon as things are on a small screen and things start getting busy, this turns into the worst app in the world. things are not clearly labelled or set out while an event is going on and trying to get things worked out on a normal phone screen, (Pixel9), is no longer possible." (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=7132a346-9582-4eb3-8c94-9c6e2b5aeb82)
- [play_9df01076-6708-4945-a99b-007b8581d6cf] "How on God's green Earth do you use this thing?!!? Super annoyed!!!!" (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=cz.destil.settleup&reviewId=9df01076-6708-4945-a99b-007b8581d6cf)

**Competitor scan (M5)**: coverage `competitors_found`, direct 3, substitutes 1, sources appstore, googleplay

| competitor | type | price | Balance overviews | Multi-currency | Offline and sync | Expense splitting and calculations | Debt settlement and payments | Groups and shared accounts | Expense tracking and categorization | Recurring bills and subscriptions | Informal debts and IOUs | Audit trail and history | source |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Splitwise | direct | Free; in-app purchases $1.48 - $119.99 per item | x | x | x | x | x | x | x | x | x | x | [link](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile) |
| tricount: Split & Settle Bills | direct | 0 SGD | x | x | x | x | x |  | x |  |  |  | [link](https://play.google.com/store/apps/details?id=com.tribab.tricount.android) |
| Splid | direct | Free; in-app purchases $4.49 per item | x | x | x | x | x | x |  |  |  |  | [link](https://play.google.com/store/apps/details?id=splid.teamturtle.com.splid) |
| Wallet: Budget Expense Tracker | indirect_substitute | Free; in-app purchases $0.99 - $199.98 per item | x | x | x |  |  | x | x | x |  |  | [link](https://play.google.com/store/apps/details?id=com.droid4you.application.wallet) |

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

## #5 The app mishandles currency conversion and currency selection, producing incorrect or confusing amounts.

- Combined **26.02** = evidence **52.04** x fit **0.5** (evidence rank 9, top-5 stability 0%)
- Authors 4 / items 4 / platforms 2; flags: low_evidence
- Scores: frequency 0.47, emotion 0.62, recency 0.70, payment 0.33
- Solution concept (hypothesis, not evidence): A web-first expense-splitting app for students and travellers that locks each expense to its original currency, pulls transparent FX rates, and shows consistent converted totals across overview and reimbursement views.

**Founder fit (M4)**

| dimension | what this MVP needs (hypothesis) | score | cited from profile | reason |
|---|---|---|---|---|
| skills | Build a web/mobile expense-splitting MVP with reliable multi-currency conversion and currency selection (FX rate API integration, per-expense currency handling, correct totals). | 3/4 | Python, 2 years, built Flask web apps, basic React | Flask + React can deliver a web MVP with FX API integration; mobile apps and robust FX edge-case handling are a stretch but feasible for a web-first version. |
| budget | Cover FX rate API subscription, hosting, domain and app-store fees plus a small user-acquisition budget, roughly S$300-600. | 2/4 | Budget (SGD): 500.0 | S$500 covers hosting, domain and a basic FX API, but leaves little for app-store fees and marketing to reach users. |
| time | About 120-160 hours to build and test a multi-currency splitting MVP in ~8 weeks. | 1/4 | Hours per week: 10.0 | 10 hrs/week gives ~80 hours in 8 weeks, well short of the ~120-160 hours needed, especially for FX correctness testing. |
| channel | Reach people who split expenses across currencies - e.g. students on exchange, travellers, international flatmates. | 2/4 | Network: NTU hall Telegram groups (~300 students), NTU Fintech Club | NTU students include exchange and international students who split costs across currencies, but the network is not specifically travel/foreign-currency users. |

Missing: no mobile app development experience (React Native/Swift/Kotlin), insufficient weekly hours to hit an 8-week MVP, no direct access to travellers or cross-currency expense splitters, limited budget for app-store fees and user acquisition, no demonstrated FX/currency-conversion domain experience

**Evidence (M2/M3)**

- [apple_14104226172] "My splitwise record become weird after I use conversion currency feature. I regret to subscribe to your service" (appstore, emotion 4/5, payment: current_spend) [source](https://apps.apple.com/sg/app/id458023433?see-all=reviews)
- [play_cec8bfef-1e81-48a5-8622-4716d35e59dc] "This is a great app but I dont know where its pulling the excahnge rates from. They are COMPLETELY wrong for EU-AUS - I assume all the others are wrong too. Unfortunately this MAJOR bug prevents me from using it" (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=cec8bfef-1e81-48a5-8622-4716d35e59dc)
- [play_3fc9dc5d-e691-4828-9ab2-c3f8ba2ffa1c] "Not good for foreign currency I used the app in USD but when you look at the suggested reimbursement page or the overview it is all in £s. If you click into each entry aswell it is confused whether it is USD or converted to gbp. It's just a mess." (googleplay, emotion 3/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=3fc9dc5d-e691-4828-9ab2-c3f8ba2ffa1c)
- [play_f9a97648-2935-420a-999a-38d347d26577] "currency randomly switches to USD as a default when all I've ever used is AUD is the only currency showing in the recently used list. Gets really annoying." (googleplay, emotion 3/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=f9a97648-2935-420a-999a-38d347d26577)

**Competitor scan (M5)**: coverage `competitors_found`, direct 4, substitutes 0, sources appstore, googleplay

| competitor | type | price | Offline and sync | Multi-currency | Expense entry and splitting | Settlement and balances | Groups and shared finances | Export and backup | Receipt and AI entry | Categorization and budgeting | Recurring and scheduled bills | Integrated payments | source |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Splitwise | direct | Free; in-app purchases $1.48 - $119.99 per item | x | x | x | x | x | x | x | x | x | x | [link](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile) |
| tricount: Split & Settle Bills | direct | 0 SGD | x | x | x | x |  |  | x |  |  |  | [link](https://play.google.com/store/apps/details?id=com.tribab.tricount.android) |
| Splid | direct | Free; in-app purchases $4.49 per item | x | x | x | x | x | x |  |  |  |  | [link](https://play.google.com/store/apps/details?id=splid.teamturtle.com.splid) |
| Money Tracker - Expense & Budget | direct | Free; in-app purchases $4.48 - $36.90 per item | x | x |  |  | x | x | x | x | x |  | [link](https://play.google.com/store/apps/details?id=com.freeman.moneymanager) |

Differentiation gaps (from 1-2 star competitor reviews):
- Free tier caps daily expense entries, making the app unusable for trips or ongoing tracking. (Splitwise): "then after 4 expenses, YOU CAN NO LONGER ADD ANY. There is a daily expense cap of 4." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=4cf1f1df-7364-4db7-87f2-6c43ce60a59a)
- Core expense-adding is paywalled, so the free version cannot perform its main purpose. (Splitwise): "YOU CANNOT PAYWALL BASIC FUNCTIONALITY SUCH AS ADDING EXPENSES!!" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=bfb20b3e-ed5e-4b10-80f9-68a74340603e)
- Unskippable 10-second pro ads delay every expense entry. (Splitwise): "Now can't even add a single expense without an unskiplable 10s Pro ad." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=7bb9221e-3c3b-40e5-90f2-c2d3b755a5d0)
- Daily limit is consumed even when no expense is actually added. (Splitwise): "Daily expense limit is deducted even if you don't add an expense." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=17034d8f-266a-4dc2-a747-b84b4d422694)
- No reasonable middle pricing tier between free and full pro for occasional users. (Splitwise): "have multiple pricing tier, like lite, basic, everyday user and pro for example." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=8095aa38-a967-49d5-a14b-417f45303c9a)
- Users want a one-time payment option instead of a recurring subscription. (Splitwise): "I'd happily pay a small one-time fee, but a monthly subscription for what you can easily replicate in a spreadsheet in 30 seconds?" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=171b0f6b-5248-4070-8737-81a0de5241db)
- Free tier is so limited that users switch to competing apps. (Splitwise): "The free version is far too limited. Switched to Sesterce instead." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=6d58aab7-5bac-4585-8e7b-c8e62432306d)
- Aggressive pro upsell prompts interrupt normal app usage. (Splitwise): "Really annoying how they push the Pro version on you, not letting you use the app." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=966271a4-f46a-449a-9d8e-0d3f02e19fb4)
- Free tier blocks the app entirely after a short trial period. (Splitwise): "requires payment just after 2 days and whole application blocked" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=b8163043-e400-4c7c-8087-c5c30efa883a)
- Ad-supported free tier is acceptable but basic functionality should remain unlimited. (Splitwise): "I'm fully fine with ad supported free tier, but basic functionality like adding expenses should not be limited" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=7bc02a6c-997e-45b5-83c2-21a1094055b0)
