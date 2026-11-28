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

## #2 The app crashes or fails to open, preventing or disrupting use.

- Combined **57.64** = evidence **57.64** x fit **1.0** (evidence rank 6, top-5 stability 12%)
- Authors 18 / items 19 / platforms 1; flags: low_evidence, single_platform
- Scores: frequency 0.86, emotion 0.50, recency 0.72, payment 0.20

**Founder fit (M4)**

- Leanest MVP (hypothesis, not evidence): `telegram_mini_app` - A lightweight Telegram Mini App for NTU hall students to split shared living costs (rent, utilities, groceries). Built with Flask backend + React frontend served as a Telegram Web App, using Telegram login for identity. Core features: create a group, add expenses, auto-calculate who owes whom, and s (native needed: None — Telegram Mini App covers identity, distribution, and notifications without native OS APIs.)
- Build time: estimated 60 h vs available 80 h (hours/week x 8)

| dimension | score | cited from profile | reasoning |
|---|---|---|---|
| skills | 4/4 | Python, 2 years, built Flask web apps, basic React | Flask backend + React frontend is exactly the founder's existing stack. Telegram Mini App is a web page loaded in Telegram's webview, so no new language or framework needed. |
| budget | 4/4 | Budget (SGD): 500.0 | Free-tier hosting (Render/Fly.io), free Telegram Bot API, and free-tier Postgres/SQLite keep costs near zero. SGD 500 is more than enough for domain and minor hosting. |
| time | 4/4 | Hours per week: 10.0; Available build time: 80 hours | Estimated 60 hours fits comfortably within the 80-hour budget. Scope is a simple CRUD ledger with balance calculation — no OCR, real-time sync, or complex ML. |
| channel | 4/4 | Network: NTU hall Telegram groups (~300 students), NTU Fintech Club | The MVP is a Telegram Mini App, so distribution is native to the founder's existing Telegram hall groups. Directly reachable ~300 students with zero acquisition cost. |

Missing: Telegram Bot token setup and Mini App registration (quick, free), Simple auth/user identity mapping via Telegram initData, Basic UI polish for mobile webview responsiveness, A plan to migrate users from the crashing incumbent app (e.g., import/export or manual re-entry)

**Evidence (M2/M3)**

- [play_058392e4-1fac-43ec-a56f-f70849cda772] "latest version is completely unusable. Please try triucount app instead" (googleplay, emotion 4/5, payment: switching_intent) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=058392e4-1fac-43ec-a56f-f70849cda772)
- [play_88a01d69-f4cc-407d-9d82-9e154ff129e6] "There is a new update that renders the app impossible to use now. Screens to ages to load/never load. Opening the app from a link seems to put you in a weird mode where you can't navigate around the app properly (going 'back' exits completely)" (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=cz.destil.settleup&reviewId=88a01d69-f4cc-407d-9d82-9e154ff129e6)
- [play_fa8d62a7-5060-42e1-9845-48da2b8bfd74] "Unusable! It loops through "oops something went wrong" and refreshing. I cannot do anything!" (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=fa8d62a7-5060-42e1-9845-48da2b8bfd74)
- [play_10391a05-0d5c-4a26-a352-4075cbb01526] "after update I can't use it, always crushing" (googleplay, emotion 3/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=10391a05-0d5c-4a26-a352-4075cbb01526)
- [play_11521a96-3865-4ce9-9441-c57c3438cc35] "經下載後，不停地閃退，完全未能打開app 刪除再重新下載，用另一手機去下載都未能成功使用" (googleplay, emotion 3/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=11521a96-3865-4ce9-9441-c57c3438cc35)
- [play_349882f0-c6f9-4804-af90-066c16319608] "with the latest release i can't open the app anymore. it keeps crashing. can you please revert the to previous stable release. I'm on android latest version amd i already tried uninstalling and installing the app." (googleplay, emotion 3/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=349882f0-c6f9-4804-af90-066c16319608)
- [play_3ffaf7de-4c62-4481-813b-e74693ad493f] "Crashing while opening, unable to even open the app." (googleplay, emotion 3/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=3ffaf7de-4c62-4481-813b-e74693ad493f)
- [play_6050f740-59bf-4ef1-a552-0a57963976ca] "Was good but they vibe-coded it into an infinite crash-loop" (googleplay, emotion 3/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=6050f740-59bf-4ef1-a552-0a57963976ca)

**Competitor scan (M5)**: coverage `competitors_found`, direct 1, substitutes 0, sources appstore, googleplay

| competitor | type | price | 100+ currencies | 7+ supported languages | activity feed and push notifications | add expenses, ious, or informal debts in any currency | calculate group totals | comment on expenses | create groups or private friendships | edit history | expense categorization | export to csv | source |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Splitwise | direct | Free; in-app purchases $1.48 - $119.99 per item | x | x | x | x | x | x | x | x | x | x | [link](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile) |

Differentiation gaps (from 1-2 star competitor reviews):
- App becomes unusable after a small number of daily expense entries, blocking core use. (Splitwise): "this has become unusable. After two expenses, you need to wait 10 seconds after hitting add expense before you can add another." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=4cf1f1df-7364-4db7-87f2-6c43ce60a59a)
- Unskippable 10-second ad delay before each expense entry disrupts use. (Splitwise): "Now can't even add a single expense without an unskiplable 10s Pro ad." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=7bb9221e-3c3b-40e5-90f2-c2d3b755a5d0)
- Free tier is so limited that the app cannot be used for real trips or group tracking. (Splitwise): "Works fine but has such a tiny daily limit to put in expenses. I am on a trip and I can only put in 3 transactions????" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=22d79a90-9ec8-4f61-88ad-fba912254c60)
- App blocks all further use after a few days unless paid, effectively locking users out. (Splitwise): "very bad application.. requires payment just after 2 days and whole application blocked..." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=b8163043-e400-4c7c-8087-c5c30efa883a)
- Core expense-adding functionality is paywalled, making the app useless for its main purpose. (Splitwise): "YOU CANNOT PAYWALL BASIC FUNCTIONALITY SUCH AS ADDING EXPENSES!!" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=bfb20b3e-ed5e-4b10-80f9-68a74340603e)
- App is described as literally unplayable, indicating it fails to open or function. (Splitwise): "literally unplayable" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=79c0bce6-92fc-4185-92ba-b3f1514fe16e)
- Latest version is completely unusable, forcing users to seek alternatives. (Splitwise): "latest version is completely unusable. Please try triucount app instead" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=058392e4-1fac-43ec-a56f-f70849cda772)
- App becomes unusable for non-subscribers due to daily limits. (Splitwise): "It's become unusable if you are not willing to do a subsceiption Having a daily limit is just silly." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=233c238b-61f5-452f-8b84-56aedffe4387)
- App completely blocks adding transactions after the daily cap. (Splitwise): "you can only add 4 transaction per day until app completely blocks you." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=7f22c05b-0f67-4deb-a1db-da612c626bba)
- Basic features paywalled with delay and daily limit make the app no longer usable. (Splitwise): "basic features are now paywalled, with a 10 second delay to add expenses and a daily expense limit. this app is no longer useable" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=e65545ee-dcee-4c5b-a262-6521e7afc80f)
- App's core functionality does not work on the free tier. (Splitwise): "Depending on how you use it, the app's core functionality doesn't work on the free tier." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=7bb9221e-3c3b-40e5-90f2-c2d3b755a5d0)
- Forced 10-second wait before adding an expense disrupts workflow. (Splitwise): "Really? going to make me wait 10 seconds to add an expense?" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=34af87a5-bc15-4b69-8877-3340bb48db94)
- Free version is so limited it is worse than useless. (Splitwise): "Free tier is worse than useless." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=f781689c-27b5-4a6f-a61d-181149c8ba63)
- App is unusable unless you buy the pro version. (Splitwise): "this app is not useful unless you buy the pro version." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=a2646cf6-f28c-4303-ba91-50c5b8a23e79)
- Free version no longer usable due to limits. (Splitwise): "the free version is no longer usable as it is." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=8095aa38-a967-49d5-a14b-417f45303c9a)
- App is unusable for free users due to paywalling of the one feature people use. (Splitwise): "You got one feature that people use this app for and its behind a paywall. Straight up useless app now." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=8da16577-ae5e-4848-9094-47a3108dde99)
- App becomes unusable after a few free splits. (Splitwise): "works good for 5 seconds then you run out of free splits" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=464af458-5c06-4713-a9a7-90362a2f0f8a)
- Free tier is unusable. (Splitwise): "Mediocre at what it does with an unusable free tier" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=b7a26d76-443c-4c1d-98bb-f29b5cbbc1d1)
- App is now unusable due to daily expense cap. (Splitwise): "then after 4 expenses, YOU CAN NO LONGER ADD ANY." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=4cf1f1df-7364-4db7-87f2-6c43ce60a59a)
- App is now unusable for tallying trip expenses. (Splitwise): "THIS APP IS NOW UNUSEABLE." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=bfb20b3e-ed5e-4b10-80f9-68a74340603e)

## #3 Users unexpectedly lose access to their previously stored data or groups, making their information inaccessible.

- Combined **54.76** = evidence **54.76** x fit **1.0** (evidence rank 9, top-5 stability 0%)
- Authors 14 / items 15 / platforms 1; flags: low_evidence, single_platform
- Scores: frequency 0.79, emotion 0.61, recency 0.55, payment 0.20

**Founder fit (M4)**

- Leanest MVP (hypothesis, not evidence): `telegram_mini_app` - A Telegram Mini App for shared expense tracking with local-first storage (IndexedDB) and optional encrypted cloud backup. Users create groups, add expenses, and data persists locally; backup/restore via Telegram CloudStorage or simple export/import. No account login required. (native needed: Not required; Telegram Mini App leverages existing Telegram groups and web tech (React) for mobile-friendly access.)
- Build time: estimated 60 h vs available 80 h (hours/week x 8)

| dimension | score | cited from profile | reasoning |
|---|---|---|---|
| skills | 4/4 | Python, 2 years, built Flask web apps, basic React | Founder has Flask and React experience, directly applicable to building a Telegram Mini App with web frontend and simple backend (if needed). |
| budget | 4/4 | Budget (SGD): 500.0 | MVP can be built with free tiers (Telegram Bot API, static hosting, IndexedDB) and minimal costs, well within SGD 500. |
| time | 4/4 | Available build time: 80 hours (hours_per_week * 8 weeks) | Estimated 60 hours to build, leaving buffer within 80-hour budget; founder can execute within 8 weeks at 10 hrs/week. |
| channel | 4/4 | Network: NTU hall Telegram groups (~300 students), NTU Fintech Club | Direct access to Telegram groups enables immediate distribution and user testing of a Telegram Mini App. |

Missing: No prior experience with Telegram Mini Apps or Bot API, Limited UI/UX design experience for mobile-friendly interfaces

**Evidence (M2/M3)**

- [play_4c563861-490c-4300-bf93-fd52ef7c54a2] "After archiving the file it is not getting restored, it is a very useless app, I will have to enter all the entries again, I will download some other app." (googleplay, emotion 4/5, payment: switching_intent) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=4c563861-490c-4300-bf93-fd52ef7c54a2)
- [play_f811a9c1-cb89-4e29-a5e7-9126c847a2bc] "I had to log in again. Trips are visible but all expenses disappeared. This app cannot be trusted and is completely useless. Just a total loss of time." (googleplay, emotion 5/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=f811a9c1-cb89-4e29-a5e7-9126c847a2bc)
- [play_10591d76-5c3f-44f5-a449-b01f774fb964] "Expenses were out of sync in my device, so I logged out and in to force refresh it. now it is completely empty and only my partner can see the expenses. unusable." (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=10591d76-5c3f-44f5-a449-b01f774fb964)
- [play_af23f9a1-6ab7-478d-932d-64e3bc25eb95] "should have let it be with the local only storage. Lost all my tts just now." (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=af23f9a1-6ab7-478d-932d-64e3bc25eb95)
- [play_fe501e3f-43ce-43a7-b870-724abee07606] "App suddenly deleted my groups and stop working, my data is now nowhere to be found" (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=cz.destil.settleup&reviewId=fe501e3f-43ce-43a7-b870-724abee07606)
- [play_006510f0-70a0-4416-b738-13a13d13ebd4] "Didn't log in in the old version and lost all my data with the update. I liked the old app because I explicitly had the option not to keep all my data in the cloud" (googleplay, emotion 3/5, payment: none) [source](https://play.google.com/store/apps/details?id=cz.destil.settleup&reviewId=006510f0-70a0-4416-b738-13a13d13ebd4)
- [play_26bffe48-69df-410f-97c6-a84998018626] "Active group frequently disappears at random. I still get notifications but group is gone." (googleplay, emotion 3/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=26bffe48-69df-410f-97c6-a84998018626)
- [play_349c1acd-6d73-4f9b-87af-ffa2674dfa75] "Whole trips disappear even after logging out and back and reinstalling the application." (googleplay, emotion 3/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=349c1acd-6d73-4f9b-87af-ffa2674dfa75)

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

## #4 Expense data syncs unreliably, with slow or endless loading that prevents records from appearing or refreshing.

- Combined **54.35** = evidence **54.35** x fit **1.0** (evidence rank 10, top-5 stability 0%)
- Authors 87 / items 89 / platforms 1; flags: low_evidence, single_platform, no_payment_signal
- Scores: frequency 1.00, emotion 0.51, recency 0.57, payment 0.00

**Founder fit (M4)**

- Leanest MVP (hypothesis, not evidence): `web_app` - A mobile-friendly web app for NTU hall students to create shared expense groups, add expenses, and see real-time balances. Uses Flask backend with SQLite, React frontend, and simple polling for updates. No native app required. (native needed: No native OS APIs needed; web app suffices for expense tracking and sync.)
- Build time: estimated 60 h vs available 80 h (hours/week x 8)

| dimension | score | cited from profile | reasoning |
|---|---|---|---|
| skills | 4/4 | Python, 2 years, built Flask web apps, basic React | Founder has direct experience with Flask and React, exactly matching the proposed stack. No new learning required. |
| budget | 4/4 | Budget (SGD): 500.0 | MVP can be built with free tiers (e.g., Heroku free dyno, SQLite) and minimal costs for domain, well within SGD 500. |
| time | 4/4 | Hours per week: 10.0, Available build time: 80 hours | Estimated 60 hours is within the 80-hour budget, leaving buffer for testing and iteration. |
| channel | 4/4 | Network: NTU hall Telegram groups (~300 students), NTU Fintech Club | Direct access to target users via Telegram groups and fintech club enables immediate distribution and feedback. |

Missing: No explicit mention of database or hosting experience, but Flask implies some backend knowledge., No prior experience with real-time sync, but polling is sufficient for MVP.

**Evidence (M2/M3)**

- [play_396289d2-e3e7-4876-8acd-5a77d4594244] "terrible software architecture, the app loading times are horrendous, I was kicked out from random accounts for no reason, no security checks when a user is removed (and can't be added back) making the whole account unusable anymore since you don't know who owns to whom" (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=396289d2-e3e7-4876-8acd-5a77d4594244)
- [play_561255ef-6e11-4ee9-a021-fb9a1775f09e] "tricounts keep disappearing. app is unusable now." (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=561255ef-6e11-4ee9-a021-fb9a1775f09e)
- [play_6c09d74a-dfe2-4c08-ad8c-a17e896f45cd] "The tricount never updates. I do not see spends added by others. Base currency can not be update after account creation. Still a terrible product. Completely unusable" (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=6c09d74a-dfe2-4c08-ad8c-a17e896f45cd)
- [play_796736ad-c045-4e38-a943-19c064ed86e0] "since a recent update, one of the two tricounts that I have keep disappearing and reappearing randomly! it's important notes that I keep here, it's not tolerable to just lose all the data like this or at least have it inaccessible for a while" (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=796736ad-c045-4e38-a943-19c064ed86e0)
- [play_7d96bfb5-f422-4225-bb06-82f06077346c] "Totally messed up all the transactions. - members account got mixed up - profile pictures got mixed up - transactions hot mixed" (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=7d96bfb5-f422-4225-bb06-82f06077346c)
- [play_80f4f6af-cee2-4507-9dd6-4d427373e802] "Random deletion of groupsthat had me lose all data. one of the groups just disappeared and now no one knows how much money each owes the other. this is the second time it happened." (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=80f4f6af-cee2-4507-9dd6-4d427373e802)
- [play_93fe4ea3-dbcb-45cf-bcbe-431837519a01] "Tricounts and expenses keep disappearing which makes the app basically useless (and very frustrating too)..." (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=93fe4ea3-dbcb-45cf-bcbe-431837519a01)
- [play_96c891c9-001f-47e2-9efd-0f67b92a6e85] "The last three weeks have been a constant synchronization disaster. Expenses and tricounts disappear and reappear." (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=96c891c9-001f-47e2-9efd-0f67b92a6e85)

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

- Combined **51.55** = evidence **51.55** x fit **1.0** (evidence rank 12, top-5 stability 0%)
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
