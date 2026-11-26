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

Weight sensitivity (each weight +/-0.1): top-5 unchanged in 2/8 variants, mean Jaccard 0.75.

## #1 The app produces incorrect or inconsistent calculations of shared expenses, balances, and amounts owed.

- Combined **51.17** = evidence **81.87** x fit **0.625** (evidence rank 1, top-5 stability 100%)
- Authors 31 / items 33 / platforms 2; flags: none
- Scores: frequency 1.00, emotion 0.48, recency 0.74, payment 1.00
- Solution concept (hypothesis, not evidence): A web-based expense-splitting app with a verified, auditable calculation engine that ensures consistent balances across all group members.

**Founder fit (M4)**

| dimension | what this MVP needs (hypothesis) | score | cited from profile | reason |
|---|---|---|---|---|
| skills | Build a web app with a correct expense-splitting algorithm, user authentication, and group management; basic React for UI. | 3/4 | Python, 2 years, built Flask web apps, basic React | Has Flask and React experience, but no explicit mention of building financial calculations or authentication; small gap. |
| budget | Cover hosting, domain, and app-store fees for a web app MVP; about S$300 for first year. | 3/4 | Budget (SGD): 500.0 | S$500 likely covers basic hosting and domain, but may be tight if app-store fees or paid services are needed. |
| time | About 120 hours to build and test a minimal expense-splitting web app with correct calculations. | 1/4 | Hours per week: 10.0 | 10 hours/week for 8 weeks gives 80 hours, below the estimated 120 hours; large gap. |
| channel | Access to people who split shared expenses, such as students in shared living or group trips. | 3/4 | NTU hall Telegram groups (~300 students), NTU Fintech Club | NTU hall students likely split expenses, but not all are app users reporting the pain; small gap. |

Missing: No explicit experience with financial calculation algorithms, Insufficient weekly hours to meet 8-week timeline, Limited budget for app-store fees and paid services, No direct access to existing users of expense-splitting apps

**Evidence (M2/M3)**

- [play_69e96732-c7bc-4fb6-953b-890affe19415] "After an unknown point it becomes *100% UNRELIABLE* and makes up that you owe when you don't. I had to create a new tricount to show the correct balance because errors kept piling up." (googleplay, emotion 4/5, payment: workaround) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=69e96732-c7bc-4fb6-953b-890affe19415)
- [apple_13811882071] "After calculating manually, I found the total that this app displayed is wrong!" (appstore, emotion 3/5, payment: workaround) [source](https://apps.apple.com/sg/app/id458023433?see-all=reviews)
- [apple_14045133426] "Not accurate, do manual count after u key in." (appstore, emotion 3/5, payment: workaround) [source](https://apps.apple.com/sg/app/id349866256?see-all=reviews)
- [play_6fcd36e7-f535-4864-9ecd-77f8098d0847] "App has a major bug which is causing different balances to appear for different members of the group, which obviously makes life harder than if we just worked it out manually. Support is 100% AI bots making false promises to fix the app." (googleplay, emotion 3/5, payment: workaround) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=6fcd36e7-f535-4864-9ecd-77f8098d0847)
- [play_ad0e0e66-3d76-4774-82c0-e9c4bee432a7] "Tomorrow i check the app again, it says i owe some more, even though nobody added nothing since i paid my share. Stupid and a waste of time, both times I manually had to check the expenses because the app is not capable of working properly." (googleplay, emotion 3/5, payment: workaround) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=ad0e0e66-3d76-4774-82c0-e9c4bee432a7)
- [play_0613f2dd-d755-4609-8c2f-d49c935414fe] "the app has a problem with synchronization!! it shows very wrong balances! it doesn't split the expenses correctly. it doesn't work." (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=0613f2dd-d755-4609-8c2f-d49c935414fe)
- [play_366692b0-c5cd-4d03-bd04-cf3157ffb287] "A algunos del grupo les dice que X le debe a Y €Z, pero a otros les muestra cosas completamente distintas. Nada hace sentido. Hemos hecho un lío en nuestro grupo de amigos porque la App está pesimamente diseñada" (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=366692b0-c5cd-4d03-bd04-cf3157ffb287)
- [play_3f550f84-372f-4333-a141-389bc0c76f39] "I was in a group where the payment breakdown didn't match between us. After I reinstalled it, it show another amount, still different. I wasted so much time reopening, reinstalling, etc. I give up." (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=3f550f84-372f-4333-a141-389bc0c76f39)

**Competitor scan (M5)**: coverage `competitors_found`, direct 4, substitutes 0, sources appstore, googleplay

| competitor | type | price | Flexible expense splitting | Debt settlement / payments | Multi-currency | Automatic calculations and totals | Offline access | Export and reports | Receipt scanning and entry | Balance overviews | Expense and income tracking | Cloud sync and backup | source |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Splitwise | direct | Free; in-app purchases $1.48 - $119.99 per item | x | x | x | x | x | x | x | x | x | x | [link](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile) |
| Splid – Split group bills | direct | Free; in-app purchases $4.49 per item | x | x | x | x | x | x |  |  |  |  | [link](https://play.google.com/store/apps/details?id=splid.teamturtle.com.splid) |
| tricount: Split & Settle Bills | direct | 0 SGD | x | x | x | x | x |  | x | x |  |  | [link](https://play.google.com/store/apps/details?id=com.tribab.tricount.android) |
| Money Tracker - Expense & Budget | direct | Free; in-app purchases $4.48 - $36.90 per item | x | x | x |  |  | x | x |  | x | x | [link](https://play.google.com/store/apps/details?id=com.freeman.moneymanager) |

Differentiation gaps (from 1-2 star competitor reviews):
- Balances shown as owed are calculated incorrectly even when group splits are correct, with no way to verify or reconcile the discrepancy. (Splitwise): "Recently its calculating the group splits correctly. showing the wrong amount that is owed." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=884c1084-95b5-4381-9cb5-ce4fcaabe0b8)
- Calculations break down after a period of normal use, producing recurring errors users cannot resolve. (Splitwise): "1 month it was running smoothly after that we are facing lots of issues regarding calculation 🥲..." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=1628cdd8-4b1e-48f3-97b1-919a66e63f11)
- Currency handling and smart bifurcation produce confusing, ever-changing debit/credit notes instead of a simple expense-divided-by-people result. (Splitwise): "later found out currency issues, smart bifurcation issues and every day a new debit and credit note in it" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=a4752262-cf01-4a53-837a-1fad8bed6ff1)
- The app forces users to specify who pays what amount, creating inconsistency for families who just want to track shared bills. (Splitwise): "It keeps trying to ask who is paying what amount and there is too much inconsistency" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=aa2e0ee4-c048-407d-9167-39ebc4b03198)
- No way to settle a balance as forgiven or bad debt; only recording an actual payment is supported, so owed amounts can't be cleared correctly. (Splitwise): "there should be an option to settle money owed through "Forgive" or "Bad Debt" - currently only allows recording payment to settle." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=f781689c-27b5-4a6f-a61d-181149c8ba63)
- When only some group members log their spending, the app's totals and per-person shares become misleading and don't reflect actual contributions. (Splitwise): "I only put 25% of the total I spent into the app, same with the other guy, while the person who suggested it put in 100% of the money they spent on the trip." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=3c3e8fb6-d701-43e6-ba9f-48542a680991)
- On small screens during active events, amounts owed are not clearly labelled or laid out, making it hard to work out who owes what. (Splitwise): "things are not clearly labelled or set out while an event is going on and trying to get things worked out on a normal phone screen" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=7132a346-9582-4eb3-8c94-9c6e2b5aeb82)

## #2 The app is unreliable due to frequent bugs causing shared expense data to disappear, fail to sync, or fail to save, blocking core expense tracking.

- Combined **37.12** = evidence **59.39** x fit **0.625** (evidence rank 8, top-5 stability 12%)
- Authors 87 / items 88 / platforms 1; flags: low_evidence, single_platform
- Scores: frequency 1.00, emotion 0.52, recency 0.57, payment 0.20
- Solution concept (hypothesis, not evidence): A lightweight web app for students and housemates to split shared expenses with automatic saving, cross-device sync and backup so entries never disappear.

**Founder fit (M4)**

| dimension | what this MVP needs (hypothesis) | score | cited from profile | reason |
|---|---|---|---|---|
| skills | Build a reliable web/mobile expense-splitting MVP with persistent storage, sync across users, and no data loss (e.g., Flask/React + a managed DB with backups). | 3/4 | Python, 2 years, built Flask web apps, basic React | Flask + React covers a web MVP with a database, but 'basic React' and no stated mobile or sync/offline experience leaves a gap for reliable multi-user sync. |
| budget | About S$300-500 for hosting, managed database with backups, domain, and app-store fees to launch and support first users. | 3/4 | Budget (SGD): 500.0 | S$500 can cover basic hosting, a managed DB and a domain, but is tight if app-store fees and paid reliability tooling are needed. |
| time | ~120-160 hours over 8 weeks (~15-20 hrs/week) to build, test and harden a reliable sync/backup MVP. | 1/4 | Hours per week: 10.0 | 10 hrs/week gives ~80 hours in 8 weeks, well short of the effort needed to build and harden reliable sync and data persistence. |
| channel | Direct access to people who split shared expenses (students/housemates) to recruit beta testers and get feedback. | 3/4 | NTU hall Telegram groups (~300 students), NTU Fintech Club | NTU hall students likely split living costs and are reachable, though the pain evidence comes from Google Play users, not this specific network. |

Missing: no mobile app development experience, no stated experience with offline sync, data persistence or backup reliability, insufficient weekly hours (~10) to deliver a reliable MVP in 8 weeks, budget tight for app-store fees plus paid reliability/hosting tooling, no direct access to the Google Play users who reported the pain

**Evidence (M2/M3)**

- [play_bf03201e-1638-4e7f-9999-ef464a9edf8e] "there have been a lot of bugs recently with all the data keep deleting itself, so frustrating... I filled so many entries and all of sudden, nothing at all. Happened many times already. Not sure I'll continue using it since the app it is not reliable" (googleplay, emotion 4/5, payment: switching_intent) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=bf03201e-1638-4e7f-9999-ef464a9edf8e)
- [play_161f762f-c749-4f5e-8637-16e1c02d3808] "they wiped all my exspenses because i went into one category and backed without editing or saving. ALLL MY EXSPENSES ARE GONE. I am sharing these exspenses with a friend." (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=161f762f-c749-4f5e-8637-16e1c02d3808)
- [play_561255ef-6e11-4ee9-a021-fb9a1775f09e] "tricounts keep disappearing. app is unusable now." (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=561255ef-6e11-4ee9-a021-fb9a1775f09e)
- [play_6c09d74a-dfe2-4c08-ad8c-a17e896f45cd] "The tricount never updates. I do not see spends added by others. Base currency can not be update after account creation. Still a terrible product. Completely unusable" (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=6c09d74a-dfe2-4c08-ad8c-a17e896f45cd)
- [play_74a8fa4c-6ae3-4e79-a5e9-f8778892b488] "app doesn't load on a Sunday evening. Invest in servers. not being able to use the app after a weekend with friends makes the app useless" (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=74a8fa4c-6ae3-4e79-a5e9-f8778892b488)
- [play_796736ad-c045-4e38-a943-19c064ed86e0] "since a recent update, one of the two tricounts that I have keep disappearing and reappearing randomly! it's important notes that I keep here, it's not tolerable to just lose all the data like this or at least have it inaccessible for a while" (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=796736ad-c045-4e38-a943-19c064ed86e0)
- [play_7b4209f4-375c-4026-966d-b23f04ddb602] "It was working pretty well for me until ALL my tricounts were DELETED!!" (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=7b4209f4-375c-4026-966d-b23f04ddb602)
- [play_7d96bfb5-f422-4225-bb06-82f06077346c] "Totally messed up all the transactions. - members account got mixed up - profile pictures got mixed up - transactions hot mixed" (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=7d96bfb5-f422-4225-bb06-82f06077346c)

**Competitor scan (M5)**: coverage `competitors_found`, direct 4, substitutes 0, sources appstore, googleplay

| competitor | type | price | Expense entry & splitting | Offline access & sync | Settlement & debt simplification | Multi-currency support | Expense tracking & categorization | Group & friend management | Export & reporting | Activity feed & notifications | Data backup & restore | Receipt scanning & storage | source |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Splitwise | direct | Free; in-app purchases $1.48 - $119.99 per item | x | x | x | x | x | x | x | x | x | x | [link](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile) |
| Splid | direct | Free; in-app purchases $4.49 per item | x | x | x | x | x | x | x |  |  |  | [link](https://play.google.com/store/apps/details?id=splid.teamturtle.com.splid) |
| tricount | direct | 0 SGD | x | x | x | x | x | x |  |  |  |  | [link](https://play.google.com/store/apps/details?id=com.tribab.tricount.android) |
| GoPals | direct | Free | x |  |  |  |  |  |  | x |  |  | [link](https://apps.apple.com/sg/app/gopals/id6799308615?uo=4) |

Differentiation gaps (from 1-2 star competitor reviews):
- Expense data disappears or fails to save, so users lose records they entered. (Splitwise): "1 month it was running smoothly after that we are facing lots of issues regarding calculation" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=1628cdd8-4b1e-48f3-97b1-919a66e63f11)
- Group split calculations are wrong, showing incorrect amounts owed. (Splitwise): "Recently its calculating the group splits correctly. showing the wrong amount that is owed." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=884c1084-95b5-4381-9cb5-ce4fcaabe0b8)
- Payments fail to sync or complete, leaving users unable to settle balances. (Splitwise): "every attempt I made to pay my shares were met with messages saying that no money would be sent and that the change was only to the balance recorded in the app" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=64ef41c4-4fa6-4aa6-aae1-f4b40498a797)
- Currency and smart bifurcation issues make expense tracking unreliable. (Splitwise): "later found out currency issues, smart bifurcation issues and every day a new debit and credit note in it" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=a4752262-cf01-4a53-837a-1fad8bed6ff1)
- Users cannot settle debts without recording a payment; no forgive/bad-debt option. (Splitwise): "there should be an option to settle money owed through "Forgive" or "Bad Debt" - currently only allows recording payment to settle." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=f781689c-27b5-4a6f-a61d-181149c8ba63)

## #3 The free tier caps the number of expense entries a user can add per day, blocking normal expense tracking.

- Combined **34.08** = evidence **77.9** x fit **0.438** (evidence rank 2, top-5 stability 100%)
- Authors 134 / items 134 / platforms 3; flags: none
- Scores: frequency 1.00, emotion 0.54, recency 0.48, payment 1.00
- Solution concept (hypothesis, not evidence): A no-daily-limit expense-splitting app with a one-time fee and receipt OCR, targeting users frustrated by Splitwise's free-tier caps.

**Founder fit (M4)**

| dimension | what this MVP needs (hypothesis) | score | cited from profile | reason |
|---|---|---|---|---|
| skills | Build a cross-platform mobile expense-splitting app (iOS/Android) with offline entry, sync, and receipt OCR, since pain is reported on app stores by mobile users. | 1/4 | Python, 2 years, built Flask web apps, basic React | Has Flask/React web skills but no mobile (iOS/Android/React Native) or OCR experience; mobile app is a large gap. |
| budget | Cover app-store fees (~S$150), hosting, and a small user-acquisition push for first users; roughly S$300-500. | 3/4 | Budget (SGD): 500.0 | S$500 roughly covers store fees and basic hosting, but leaves little for OCR APIs or marketing. |
| time | ~120-160 hours to ship a mobile MVP with offline sync and OCR in about 8 weeks (~15-20 hrs/week). | 1/4 | Hours per week: 10.0 | 10 hrs/week gives ~80 hours in 8 weeks, well short of a mobile MVP with OCR. |
| channel | Reach expense-splitting app users (Splitwise refugees) on app stores and communities to recruit first users. | 2/4 | Network: NTU hall Telegram groups (~300 students), NTU Fintech Club | Has student communities who may split costs, but no direct access to app-store reviewers or Splitwise users. |

Missing: no mobile app development experience (iOS/Android/React Native), no OCR/receipt-scanning experience, insufficient weekly hours for an 8-week mobile MVP, no direct channel to app-store expense-splitting users, budget too thin for OCR APIs and user acquisition

**Evidence (M2/M3)**

- [play_cbbf29eb-ee54-4701-bfe8-4b82dd65c9ea] "limits of 3-4 a day is a disaster. I wouldn't even mind paying if it had better OCR capabilities for receipts." (googleplay, emotion 4/5, payment: explicit_wtp) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=cbbf29eb-ee54-4701-bfe8-4b82dd65c9ea)
- [apple_10899505696] "but now with the daily limit it’s basically unusable. i’d pay if it was a one-time fee, but asking me to subscribe on an app that’s supposed to help me keep track of a portion of my expenses is just dumb irony." (appstore, emotion 3/5, payment: explicit_wtp) [source](https://apps.apple.com/sg/app/id458023433?see-all=reviews)
- [play_5c37f811-165a-4992-9bf1-ef1030c7c959] "4 expenses per day? Common. I'd be ok with a one time payment. But never a subscription." (googleplay, emotion 3/5, payment: explicit_wtp) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=5c37f811-165a-4992-9bf1-ef1030c7c959)
- [apple_10549504429] "I will stop using this app because of the 3 expense per day limit. It rendered the app unusable" (appstore, emotion 4/5, payment: switching_intent) [source](https://apps.apple.com/sg/app/id458023433?see-all=reviews)
- [apple_10676437963] "now pushing us all to use Splitwise pro via enabling 3 expenses a day is really bad. Like really really bad, I’m on the hunt for an alternative." (appstore, emotion 4/5, payment: switching_intent) [source](https://apps.apple.com/sg/app/id458023433?see-all=reviews)
- [apple_10678453036] "The free tier is unusable now after they implemented a limit of 3 items that can be added on top of getting ads. Uninstall and use other split group apps." (appstore, emotion 4/5, payment: switching_intent) [source](https://apps.apple.com/sg/app/id458023433?see-all=reviews)
- [apple_10813980958] "Changed the limit to only 4 a day, will stop using." (appstore, emotion 4/5, payment: switching_intent) [source](https://apps.apple.com/sg/app/id458023433?see-all=reviews)
- [apple_11842968398] "Seriously just 3 expenses a day??? Need to find an alternative… this is very aggressive monetisation. How do you expect everyone from your trip to subscribe just to add expenses??" (appstore, emotion 4/5, payment: switching_intent) [source](https://apps.apple.com/sg/app/id458023433?see-all=reviews)

**Competitor scan (M5)**: coverage `competitors_found`, direct 4, substitutes 0, sources appstore, googleplay

| competitor | type | price | Expense splitting | Unlimited expense entry | Offline entry and sync | Multi-currency support | Debt settlement | Export and reporting | Group collaboration | Expense categorization | Receipt scanning and storage | Recurring bills | source |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Splitwise | direct | Free; in-app purchases $1.48 - $119.99 per item | x | x | x | x | x | x | x | x | x | x | [link](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile) |
| Splid | direct | Free; in-app purchases $4.49 per item | x |  | x | x | x | x | x |  |  |  | [link](https://play.google.com/store/apps/details?id=splid.teamturtle.com.splid) |
| tricount | direct | 0 SGD | x | x | x | x | x |  |  |  | x |  | [link](https://play.google.com/store/apps/details?id=com.tribab.tricount.android) |
| TravelAll Packing List | direct | Free | x | x |  |  |  | x | x | x |  |  | [link](https://apps.apple.com/sg/app/travelall-packing-list/id1558316832?uo=4) |

Differentiation gaps (from 1-2 star competitor reviews):
- Free tier hard-caps daily expense entries, making normal trip or month-end tracking impossible without paying. (Splitwise): "then after 4 expenses, YOU CAN NO LONGER ADD ANY. There is a daily expense cap of 4. that is crazy. what is this app even for??? you can't use it for vacations with friends with that limit." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=4cf1f1df-7364-4db7-87f2-6c43ce60a59a)
- Daily entry limit is consumed even when no expense is actually added, wasting the user's quota. (Splitwise): "Daily expense limit is deducted even if you don't add an expense." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=17034d8f-266a-4dc2-a747-b84b4d422694)
- Adding an expense is gated behind an unskippable 10-second ad for the paid tier, delaying basic entry. (Splitwise): "Now can't even add a single expense without an unskiplable 10s Pro ad. On top of that, you can't add more than 4 expenses a day on the free tier." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=7bb9221e-3c3b-40e5-90f2-c2d3b755a5d0)
- Core functionality (adding expenses) is paywalled rather than only premium extras, making the free app useless. (Splitwise): "YOU CANNOT PAYWALL BASIC FUNCTIONALITY SUCH AS ADDING EXPENSES!! If you want premium features such as auto sync whatever sure, the MAIN point is to add expenses." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=bfb20b3e-ed5e-4b10-80f9-68a74340603e)
- No middle-ground pricing tier for occasional users like vacation-only users; only a steep jump to full subscription. (Splitwise): "your jump from free to pro version is very steep. here's a suggestion. have multiple pricing tier, like lite, basic, everyday user and pro for example." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=8095aa38-a967-49d5-a14b-417f45303c9a)
- Users want an ad-supported free tier with unlimited basic expense entry instead of a hard cap. (Splitwise): "I'm fully fine with ad supported free tier, but basic functionality like adding expenses should not be limited" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=7bc02a6c-997e-45b5-83c2-21a1094055b0)
- Users would accept a one-time payment but are unwilling to accept a recurring subscription for basic tracking. (Splitwise): "I'd be ok with a one time payment. But never a subscription." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=5c37f811-165a-4992-9bf1-ef1030c7c959)
- The daily cap is so low that users resort to pen and paper instead of the app during trips. (Splitwise): "Works fine but has such a tiny daily limit to put in expenses. I am on a trip and I can only put in 3 transactions???? I might as well calculate on a pen and paper" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=22d79a90-9ec8-4f61-88ad-fba912254c60)

## #4 Core functionality that users expect to be free is restricted behind a paywall.

- Combined **32.03** = evidence **64.06** x fit **0.5** (evidence rank 4, top-5 stability 88%)
- Authors 8 / items 8 / platforms 1; flags: low_evidence, single_platform
- Scores: frequency 0.64, emotion 0.53, recency 0.66, payment 0.73
- Solution concept (hypothesis, not evidence): A free expense-splitting mobile app for students that keeps core features like adding expenses and splitting bills completely free, with optional premium features for advanced sync or analytics.

**Founder fit (M4)**

| dimension | what this MVP needs (hypothesis) | score | cited from profile | reason |
|---|---|---|---|---|
| skills | Build a mobile expense-splitting app with core free features (add expenses, split, sync) for Android, likely using cross-platform or native mobile development. | 2/4 | Python, 2 years, built Flask web apps, basic React | Has web development skills but no mobile development experience; would need to learn mobile frameworks or build a web app, which may not meet user expectations for a mobile app. |
| budget | Cover app store fees (S$25 one-time for Google Play), hosting (e.g., S$10-20/month), and initial user acquisition costs (e.g., ads or promotions) for first users. | 2/4 | Budget (SGD): 500.0 | S$500 covers basic fees and some hosting, but may be tight for user acquisition; however, with organic reach via network, it could suffice for MVP. |
| time | Approximately 120 hours to build and launch a minimal expense-splitting app with core features in about 8 weeks. | 1/4 | Hours per week: 10.0 | 10 hours/week over 8 weeks gives 80 hours, which is likely insufficient for a mobile app MVP, especially without mobile experience. |
| channel | Access to expense-splitting app users, particularly those who split shared expenses after trips or with friends, to reach early adopters. | 3/4 | Network: NTU hall Telegram groups (~300 students), NTU Fintech Club | NTU students are likely to split expenses (e.g., shared living, trips), providing a relevant initial user base, though not specifically users who reported the pain. |

Missing: no mobile development experience, insufficient weekly hours to build MVP in 8 weeks, limited budget for user acquisition beyond organic reach

**Evidence (M2/M3)**

- [play_211ca61a-9388-4fce-b8ca-2814302fff5a] "would've paid for pro, but blocking number entries behind a paywall is gross and sleazy" (googleplay, emotion 4/5, payment: explicit_wtp) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=211ca61a-9388-4fce-b8ca-2814302fff5a)
- [play_c0b5e01c-33f4-44ab-bd52-d8c8b788e56f] "decent functionality advertised as free, but mostly locked behind a paywall as per a recent update. probably going to move to one of the many free competitors." (googleplay, emotion 3/5, payment: switching_intent) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=c0b5e01c-33f4-44ab-bd52-d8c8b788e56f)
- [play_4da7671a-1d2d-42d4-84b0-3ed5044e0b71] "Can still get the job done but basic features are behind a paywall. Plenty of other apps that do the same thing for free." (googleplay, emotion 2/5, payment: switching_intent) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=4da7671a-1d2d-42d4-84b0-3ed5044e0b71)
- [play_bfb20b3e-ed5e-4b10-80f9-68a74340603e] "YOU CANNOT PAYWALL BASIC FUNCTIONALITY SUCH AS ADDING EXPENSES!! If you want premium features such as auto sync whatever sure, the MAIN point is to add expenses." (googleplay, emotion 5/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=bfb20b3e-ed5e-4b10-80f9-68a74340603e)
- [play_7bc02a6c-997e-45b5-83c2-21a1094055b0] "App started to limit functionality in favor of their premium subscription, I'm fully fine with ad supported free tier, but basic functionality like adding expenses should not be limited" (googleplay, emotion 3/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=7bc02a6c-997e-45b5-83c2-21a1094055b0)
- [play_85560863-3611-4d14-9dcb-4e6f7430f6ed] "Used to be good but more and more is locked behind paywalls" (googleplay, emotion 3/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=85560863-3611-4d14-9dcb-4e6f7430f6ed)
- [play_c441797f-2e9f-4763-a118-a0016143d1fb] "The absolute most basic functionality is now behind a paywall, great job 👏" (googleplay, emotion 3/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=c441797f-2e9f-4763-a118-a0016143d1fb)
- [play_6459edab-b422-47b8-a3f2-14dfd652d7c4] "Requires to buy premium version to select categories and upload the receipt." (googleplay, emotion 2/5, payment: none) [source](https://play.google.com/store/apps/details?id=cz.destil.settleup&reviewId=6459edab-b422-47b8-a3f2-14dfd652d7c4)

## #5 Core functionality is gated behind a required payment, making the app unusable without paying.

- Combined **30.82** = evidence **61.64** x fit **0.5** (evidence rank 7, top-5 stability 12%)
- Authors 6 / items 6 / platforms 2; flags: none
- Scores: frequency 0.57, emotion 0.54, recency 0.64, payment 0.73
- Solution concept (hypothesis, not evidence): A free-core shared-expense splitting app for students and flatmates where adding expenses, groups, and balances are never paywalled, with an optional paid tier only for extras like receipt OCR or multi-currency.

**Founder fit (M4)**

| dimension | what this MVP needs (hypothesis) | score | cited from profile | reason |
|---|---|---|---|---|
| skills | Build a mobile expense-splitting app (iOS/Android) with group expense tracking, balances, and a free core flow; needs mobile dev or cross-platform framework plus backend. | 2/4 | Python, 2 years, built Flask web apps, basic React | Flask backend and basic React are usable, but no mobile development experience; would need React Native/Flutter learning or a web-only MVP, leaving a clear gap. |
| budget | Cover app-store fees (~S$150 one-time for Apple/Google), hosting, domain, and small user-acquisition spend; roughly S$300-500 minimum. | 2/4 | Budget (SGD): 500.0 | S$500 barely covers store fees and basic hosting; little left for marketing or paid tools, so a clear gap for reaching first users. |
| time | ~120-160 hours to build and launch a minimal splitting app in 8 weeks, i.e. 15-20 hrs/week. | 1/4 | Hours per week: 10.0 | 10 hrs/week gives ~80 hours in 8 weeks, well short of the ~120+ needed, especially while learning mobile development. |
| channel | Direct access to people who split shared expenses (students, flatmates, community organizers) to recruit beta users and gather feedback. | 3/4 | NTU hall Telegram groups (~300 students), NTU Fintech Club | NTU hall students and fintech club are exactly people splitting shared living costs; small gap in reaching non-student community organizers. |

Missing: no mobile app development experience (iOS/Android or React Native/Flutter), budget too thin for store fees plus user acquisition, weekly hours insufficient for 8-week MVP while learning mobile stack, no access to non-student community organizers who also report the pain

**Evidence (M2/M3)**

- [play_37a18808-9bcc-4dc2-bbea-4c065e213f9d] "but then they put tons of paywalls in the way of it working. if it was such that just one person in a community could pay a yearly amount and then other people who came and went from the community could join for free it would make sense to pay. but if everyone has to pay for it to work it becomes pr" (googleplay, emotion 3/5, payment: explicit_wtp) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=37a18808-9bcc-4dc2-bbea-4c065e213f9d)
- [apple_10629801384] "Forcing you to go pro to add expenses. Extremely disappointing experience. Will look for alternatives." (appstore, emotion 4/5, payment: switching_intent) [source](https://apps.apple.com/sg/app/id458023433?see-all=reviews)
- [play_96b03ad0-91ab-4bbd-b2ad-f5f775ae95cb] "Does not do it's main job without premium. There are way better options." (googleplay, emotion 3/5, payment: switching_intent) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=96b03ad0-91ab-4bbd-b2ad-f5f775ae95cb)
- [play_8da16577-ae5e-4848-9094-47a3108dde99] "You got one feature that people use this app for and its behind a paywall. Straight up useless app now." (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=8da16577-ae5e-4848-9094-47a3108dde99)
- [apple_10537833325] "Paywalled everything I can’t even add multiple expenses" (appstore, emotion 3/5, payment: none) [source](https://apps.apple.com/sg/app/id458023433?see-all=reviews)
- [play_9d961ee4-e697-4be1-8053-960797d389a4] "The app is unusable without paying for it." (googleplay, emotion 2/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=9d961ee4-e697-4be1-8053-960797d389a4)
