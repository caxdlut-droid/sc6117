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

Weight sensitivity (each weight +/-0.1): top-5 unchanged in 3/8 variants, mean Jaccard 0.7917.

## #1 Paid tier is overpriced and offers little added value while the free tier is too limited, making the app less usable than before.

- Combined **73.92** = evidence **78.85** x fit **0.938** (evidence rank 1, top-5 stability 100%)
- Authors 32 / items 36 / platforms 2; flags: none
- Scores: frequency 1.00, emotion 0.51, recency 0.56, payment 1.00

**Founder fit (M4)**

- Leanest MVP (hypothesis, not evidence): `telegram_mini_app` - A free, no-paywall shared-expense splitter for NTU hall groups: create a group, log shared costs (rent, utilities, groceries), auto-calculate who owes whom, and export a simple CSV/summary. Distributed via existing NTU hall Telegram groups; no premium tier, no feature gating. (native needed: None — core flows (ledger, split math, export) are pure web; Telegram Mini App gives distribution and identity without native OS APIs.)
- Build time: estimated 60 h vs available 80 h (hours/week x 8)

| dimension | score | cited from profile | reasoning |
|---|---|---|---|
| skills | 4/4 | Python, 2 years, built Flask web apps, basic React | Flask backend + basic React frontend maps directly to a Telegram Mini App (web view). No new stack needed; only light Telegram WebApp SDK wiring. |
| budget | 4/4 | Budget (SGD): 500.0 | Free-tier hosting (e.g., Render/Fly) + free Postgres/SQLite and Telegram Bot API cost ~SGD 0-20/mo, well within SGD 500 for 8 weeks. |
| time | 3/4 | Hours per week: 10.0; Available build time: 80 hours | ~60h scope fits the 80h budget with buffer, but Telegram Mini App SDK + auth is a minor new learning curve; feasible in 8 weeks at 10h/wk. |
| channel | 4/4 | Network: NTU hall Telegram groups (~300 students), NTU Fintech Club | Direct access to ~300 students already in Telegram groups — the exact distribution channel for a Telegram Mini App; zero acquisition cost for first users. |

Missing: Telegram Bot API / Mini App SDK familiarity (minor, learnable), Free-tier DB choice and data persistence plan, Simple onboarding/UX copy to counter 'paywall fatigue' trust gap, Basic analytics to track activation in hall groups

**Evidence (M2/M3)**

- [play_211ca61a-9388-4fce-b8ca-2814302fff5a] "would've paid for pro, but blocking number entries behind a paywall is gross and sleazy" (googleplay, emotion 4/5, payment: explicit_wtp) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=211ca61a-9388-4fce-b8ca-2814302fff5a)
- [play_4176b473-1ceb-4cd9-aa12-aca8747c6342] "I got ripped off by paying for it. It worked better before I paid for it than after I paid for it." (googleplay, emotion 4/5, payment: current_spend) [source](https://play.google.com/store/apps/details?id=cz.destil.settleup&reviewId=4176b473-1ceb-4cd9-aa12-aca8747c6342)
- [apple_11468191223] "Took the old version away which I paid premium for, now the features I was using (export) not available." (appstore, emotion 3/5, payment: current_spend) [source](https://apps.apple.com/sg/app/id349866256?see-all=reviews)
- [play_08809afe-d436-4f73-9d66-fab30b5b136a] "I just switched to the pro version and I'm not seeing many upgrades. It's basically the same app features, with unlimited transactions and 2 charts, not worth the money." (googleplay, emotion 3/5, payment: current_spend) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=08809afe-d436-4f73-9d66-fab30b5b136a)
- [play_160fa648-39ff-469a-b26d-5dc033f04e23] "But some years ago they started making it unusable for free. I know very well the amount of work it goes into developing and operating an app like this. It's non negligible, but not worth €50 per year. Bought it last year as a token of appreciation for so many great years, it was useless." (googleplay, emotion 3/5, payment: current_spend) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=160fa648-39ff-469a-b26d-5dc033f04e23)
- [play_37a18808-9bcc-4dc2-bbea-4c065e213f9d] "but then they put tons of paywalls in the way of it working. if it was such that just one person in a community could pay a yearly amount and then other people who came and went from the community could join for free it would make sense to pay. but if everyone has to pay for it to work it becomes pr" (googleplay, emotion 3/5, payment: explicit_wtp) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=37a18808-9bcc-4dc2-bbea-4c065e213f9d)
- [apple_10629801384] "Forcing you to go pro to add expenses. Extremely disappointing experience. Will look for alternatives." (appstore, emotion 4/5, payment: switching_intent) [source](https://apps.apple.com/sg/app/id458023433?see-all=reviews)
- [apple_11119703202] "Limiting so many feature.. unable to use without pro .. looks need to find another app" (appstore, emotion 3/5, payment: switching_intent) [source](https://apps.apple.com/sg/app/id458023433?see-all=reviews)

**Competitor scan (M5)**: coverage `competitors_found`, direct 4, substitutes 0, sources appstore, googleplay

| competitor | type | price | Offline mode | Multi-currency & conversion | Flexible splitting | Debt settlement | Receipt scanning & photos | Export & backup | Unlimited ad-free access | Multiple payers | Recurring bills | Group sharing without sign-up | source |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Splitwise | direct | Free; in-app purchases $1.48 - $119.99 per item | x | x | x | x | x | x |  | x | x |  | [link](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile) |
| Splid | direct | Free; in-app purchases $4.49 per item | x | x | x | x |  | x |  |  |  | x | [link](https://play.google.com/store/apps/details?id=splid.teamturtle.com.splid) |
| tricount: Split & Settle Bills | direct | 0 SGD | x | x | x | x | x |  | x |  |  |  | [link](https://play.google.com/store/apps/details?id=com.tribab.tricount.android) |
| Settle Up – Group Expenses | direct | Free; in-app purchases $1.21 - $209.98 per item | x | x | x | x | x | x | x | x | x | x | [link](https://play.google.com/store/apps/details?id=cz.destil.settleup) |

Differentiation gaps (from 1-2 star competitor reviews):
- No affordable middle-tier or one-time payment option between a too-limited free tier and an expensive subscription. (Splitwise): "your jump from free to pro version is very steep. here's a suggestion. have multiple pricing tier, like lite, basic, everyday user and pro for example." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=8095aa38-a967-49d5-a14b-417f45303c9a)
- Users want a one-time purchase instead of a recurring subscription for basic expense tracking. (Splitwise): "I'd happily pay a small one-time fee, but a monthly subscription for what you can easily replicate in a spreadsheet in 30 seconds?" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=171b0f6b-5248-4070-8737-81a0de5241db)
- Paid tier provides no perceived benefit over the free plan, so upgrading feels pointless. (Splitwise): "pro did not provide any benefits. ..stick with the free plan" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=cc44a8b5-3e45-474a-bfd8-ea232aa54854)
- Free tier's daily expense cap is too low to be usable for real trips or month-end splitting. (Splitwise): "There is a daily expense cap of 4. that is crazy. what is this app even for??? you can't use it for vacations with friends with that limit." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=4cf1f1df-7364-4db7-87f2-6c43ce60a59a)
- Core functionality (adding expenses) is paywalled, making the app useless without a subscription. (Splitwise): "YOU CANNOT PAYWALL BASIC FUNCTIONALITY SUCH AS ADDING EXPENSES!!" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=bfb20b3e-ed5e-4b10-80f9-68a74340603e)
- Unskippable 10-second pro ads before each expense entry add friction to a basic task. (Splitwise): "Now can't even add a single expense without an unskiplable 10s Pro ad." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=7bb9221e-3c3b-40e5-90f2-c2d3b755a5d0)
- No ad-supported free tier that keeps basic functionality unlimited. (Splitwise): "I'm fully fine with ad supported free tier, but basic functionality like adding expenses should not be limited" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=7bc02a6c-997e-45b5-83c2-21a1094055b0)
- Free tier is so limited that users must switch to a competitor to complete simple tasks. (Splitwise): "The free version is far too limited. Switched to Sesterce instead." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=6d58aab7-5bac-4585-8e7b-c8e62432306d)
- Annual-only subscription model doesn't fit occasional/ad-hoc use like vacations. (Splitwise): "instead of a "pay as you use", annual subscription has made me stop using it." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=0661d3d0-21da-42d5-ab63-af088c6fdae8)
- No option to settle debts via forgive/bad-debt write-off, forcing users into payment recording. (Splitwise): "there should be an option to settle money owed through "Forgive" or "Bad Debt" - currently only allows recording payment to settle." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=f781689c-27b5-4a6f-a61d-181149c8ba63)

## #2 Users cannot get a correct, clear netted breakdown of who owes whom for shared expenses, with balances and amounts often wrong or confusing.

- Combined **67.01** = evidence **67.01** x fit **1.0** (evidence rank 4, top-5 stability 75%)
- Authors 31 / items 33 / platforms 2; flags: none
- Scores: frequency 1.00, emotion 0.44, recency 0.67, payment 0.50

**Founder fit (M4)**

- Leanest MVP (hypothesis, not evidence): `web_app` - A mobile-friendly web app (Flask + React) where a group leader creates a shared ledger, adds members and expenses, and the app computes netted balances (who owes whom) with a clear, auditable breakdown. No real-time sync; manual refresh. Invite via link shared in Telegram groups. (native needed: No native OS APIs required; web app suffices for expense tracking and balance calculation.)
- Build time: estimated 60 h vs available 80 h (hours/week x 8)

| dimension | score | cited from profile | reasoning |
|---|---|---|---|
| skills | 4/4 | Python, 2 years, built Flask web apps, basic React | Founder has direct experience with Flask and React, exactly the stack needed for a web app MVP. No new learning required. |
| budget | 4/4 | Budget (SGD): 500.0 | MVP can be built with free tiers (e.g., Heroku free dyno, SQLite) and minimal costs for domain/hosting, well within SGD 500. |
| time | 4/4 | Hours per week: 10.0, Available build time: 80 hours | Estimated 60 hours fits comfortably within 80-hour budget, leaving buffer for testing and iteration. |
| channel | 4/4 | Network: NTU hall Telegram groups (~300 students), NTU Fintech Club | Direct access to target users (students sharing expenses) via Telegram groups and fintech club, enabling quick distribution and feedback. |

Missing: No explicit mention of database or hosting skills, but can use free-tier services with existing Python knowledge., No prior experience with payment integration, but MVP does not require it.

**Evidence (M2/M3)**

- [play_69e96732-c7bc-4fb6-953b-890affe19415] "After an unknown point it becomes *100% UNRELIABLE* and makes up that you owe when you don't. I had to create a new tricount to show the correct balance because errors kept piling up." (googleplay, emotion 4/5, payment: workaround) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=69e96732-c7bc-4fb6-953b-890affe19415)
- [apple_13811882071] "After calculating manually, I found the total that this app displayed is wrong!" (appstore, emotion 3/5, payment: workaround) [source](https://apps.apple.com/sg/app/id458023433?see-all=reviews)
- [apple_14045133426] "Not accurate, do manual count after u key in." (appstore, emotion 3/5, payment: workaround) [source](https://apps.apple.com/sg/app/id349866256?see-all=reviews)
- [play_ad0e0e66-3d76-4774-82c0-e9c4bee432a7] "Tomorrow i check the app again, it says i owe some more, even though nobody added nothing since i paid my share. Stupid and a waste of time, both times I manually had to check the expenses because the app is not capable of working properly." (googleplay, emotion 3/5, payment: workaround) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=ad0e0e66-3d76-4774-82c0-e9c4bee432a7)
- [play_0613f2dd-d755-4609-8c2f-d49c935414fe] "the app has a problem with synchronization!! it shows very wrong balances! it doesn't split the expenses correctly. it doesn't work." (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=0613f2dd-d755-4609-8c2f-d49c935414fe)
- [play_366692b0-c5cd-4d03-bd04-cf3157ffb287] "A algunos del grupo les dice que X le debe a Y €Z, pero a otros les muestra cosas completamente distintas. Nada hace sentido. Hemos hecho un lío en nuestro grupo de amigos porque la App está pesimamente diseñada" (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=366692b0-c5cd-4d03-bd04-cf3157ffb287)
- [play_d64c4e3b-8e11-49e7-a321-7b9866fa1217] "There is a glitch in this app...wrong calculations of split expenses. dont download it" (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=d64c4e3b-8e11-49e7-a321-7b9866fa1217)
- [play_0836c1bf-cd94-40e3-a21b-b4c72e84eabe] "Older version was good. Newer UI is very complex to use. Even there is balance mis-match in newer version." (googleplay, emotion 3/5, payment: none) [source](https://play.google.com/store/apps/details?id=cz.destil.settleup&reviewId=0836c1bf-cd94-40e3-a21b-b4c72e84eabe)

**Competitor scan (M5)**: coverage `competitors_found`, direct 3, substitutes 1, sources appstore, googleplay

| competitor | type | price | Debt simplification / settlement | Multi-currency | Expense tracking / categorization | Flexible splitting | Offline access | Balance overviews | Groups and friendships | Integrated payments | Backup and restore | Recurring bills | source |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Splitwise | direct | Free; in-app purchases $1.48 - $119.99 per item | x | x | x | x | x | x | x | x | x | x | [link](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile) |
| Splid | direct | Free; in-app purchases $4.49 per item | x | x | x | x | x |  | x |  |  |  | [link](https://play.google.com/store/apps/details?id=splid.teamturtle.com.splid) |
| tricount: Split & Settle Bills | direct | 0 SGD | x | x | x | x | x | x |  |  |  |  | [link](https://play.google.com/store/apps/details?id=com.tribab.tricount.android) |
| Money Manager Expense & Budget | indirect_substitute | Free; subscription US$2.49/month, US$19.99/year | x | x | x |  |  |  |  | x | x |  | [link](https://apps.apple.com/sg/app/money-manager-expense-budget/id560481810?uo=4) |

Differentiation gaps (from 1-2 star competitor reviews):
- Users cannot get a correct, clear netted breakdown of who owes whom because the app shows wrong amounts owed even when group splits are calculated correctly. (Splitwise): "Recently its calculating the group splits correctly. showing the wrong amount that is owed." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=884c1084-95b5-4381-9cb5-ce4fcaabe0b8)
- Users cannot get a reliable netted breakdown because calculations break down after a month of use, producing ongoing errors. (Splitwise): "1 month it was running smoothly after that we are facing lots of issues regarding calculation 🥲..." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=1628cdd8-4b1e-48f3-97b1-919a66e63f11)
- Users cannot get a simple, clear netted breakdown because currency issues and confusing smart bifurcation create daily debit/credit notes instead of a simple split. (Splitwise): "later found out currency issues, smart bifurcation issues and every day a new debit and credit note in it...bhai saab, make it simple....expense divided by number of people." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=a4752262-cf01-4a53-837a-1fad8bed6ff1)
- Users cannot get a clear netted breakdown on a phone screen because labels and layout become unclear and confusing during an active event. (Splitwise): "things are not clearly labelled or set out while an event is going on and trying to get things worked out on a normal phone screen, (Pixel9), is no longer poss" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=7132a346-9582-4eb3-8c94-9c6e2b5aeb82)
- Users cannot get a clear netted breakdown because the app keeps asking who is paying what amount, creating inconsistency for families tracking bills. (Splitwise): "It keeps trying to ask who is paying what amount and there is too much inconsistency" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=aa2e0ee4-c048-407d-9167-39ebc4b03198)
- Users cannot get a clear netted breakdown because the app is too convoluted and hooks too deep for simple needs. (Splitwise): "Too convoluted for my needs. The app wants to hook too deep." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=e10531c8-c2e3-4a6a-bda8-7b37fd68ad5d)
- Users cannot get a clear netted breakdown because the app became complicated and unintuitive, demanding lots of data. (Splitwise): "aplikacja zrobiła się skomplikowana i nieintuicyjna, ale za to każe sobie podawać dużo danych i płacić już jak uda ci się wpisać pierwszy wydatek. brawo!" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=22db2b13-7dcf-4617-8e28-5f61eae9d32a)
- Users cannot get a clear netted breakdown because a confusing update broke the previously simple flow. (Splitwise): "it us s to be simple but some update fkedup everything and made confusing. deleted and not coming back again." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=bd57b250-266f-46dd-bb0b-648efa450350)
- Users cannot get a clear netted breakdown because recording a payment is hard to find and not intuitive. (Splitwise): "Poorly constructed, e.g. Record a payment is hard to find. These sorts of things should be intuitive." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=b8bfef4a-c010-4052-a999-cd7467c4d81c)
- Users cannot get a clear netted breakdown because the app invites arguments and inequality and makes it impossible to get paid. (Splitwise): "soooo freaking complicated. invites arguments and inequality, then makes it impossible to get paid. not super cool" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=f249d7b8-ff76-4d1b-bd9e-e9968b1a0a26)
- Users cannot get a clear netted breakdown because there is no way to settle owed money via Forgive or Bad Debt, only recording a payment. (Splitwise): "and there should be an option to settle money owed through "Forgive" or "Bad Debt" - currently only allows recording payment to settle." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=f781689c-27b5-4a6f-a61d-181149c8ba63)
- Users cannot get a clear netted breakdown because the app defaults to Splitwise Pay even when the receiver has not enabled it, confusing settlement. (Splitwise): "The app defaults to letting users pay using Splitwise Pay even if the receiver does not have Splitwise Pay enabled." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=c124e28a-4cb2-40a1-a3fd-1ca56c7e6f79)
- Users cannot get a clear netted breakdown because payments appear settled in-app but recipients never actually receive the money. (Splitwise): "Splitwise Pay has been a huge pain with multiple folks unable to get their payments after thinking everything is settled up." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=a69945b7-d35f-4f7f-bfd2-7ed18b33628e)
- Users cannot get a clear netted breakdown because payment attempts show messages that no money is sent and only the recorded balance changes. (Splitwise): "every attempt I made to pay my shares were met with messages saying that no money would be sent and that the change was only to the balance recorded in the app." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=64ef41c4-4fa6-4aa6-aae1-f4b40498a797)
- Users cannot get a clear netted breakdown because the app's daily expense cap prevents entering all trip expenses needed to compute who owes whom. (Splitwise): "you can't use it for vacations with friends with that limit." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=4cf1f1df-7364-4db7-87f2-6c43ce60a59a)
- Users cannot get a clear netted breakdown because the tiny daily limit forces them back to pen and paper to tally expenses. (Splitwise): "I might as well calculate on a pen and paper and save myself the headache of noting everything down to add later." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=22d79a90-9ec8-4f61-88ad-fba912254c60)
- Users cannot get a clear netted breakdown because the free tier's core functionality is blocked, making the app unusable for tracking shared expenses. (Splitwise): "Depending on how you use it, the app's core functionality doesn't work on the free tier." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=7bb9221e-3c3b-40e5-90f2-c2d3b755a5d0)
- Users cannot get a clear netted breakdown because the free version is so limited it is effectively unusable. (Splitwise): "the free version is no longer usable as it is." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=8095aa38-a967-49d5-a14b-417f45303c9a)
- Users cannot get a clear netted breakdown because the app is not user friendly for families who just want to track bills. (Splitwise): "Not user friendly for families that just want to track bills." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=aa2e0ee4-c048-407d-9167-39ebc4b03198)
- Users cannot get a clear netted breakdown because the app is slow to operate and has a huge learning curve to set up. (Splitwise): "slow operation and. huge learning curve to set up and work ...latest free version" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=afce49a6-6ed5-450d-89a8-04596a1be119)

## #3 Users feel the subscription cost is too high relative to the value or benefit they receive from the app.

- Combined **66.06** = evidence **66.06** x fit **1.0** (evidence rank 5, top-5 stability 62%)
- Authors 10 / items 10 / platforms 2; flags: stale
- Scores: frequency 0.70, emotion 0.45, recency 0.44, payment 1.00

**Founder fit (M4)**

- Leanest MVP (hypothesis, not evidence): `web_app` - A mobile-friendly web app for splitting shared living expenses (rent, utilities, groceries) among flatmates. Users create a group, log expenses, and see who owes whom. Free with optional ad-free tier at a low price (e.g., SGD 2/month or SGD 10/year). Built with Flask and React, deployed on a free-ti (native needed: No native OS APIs required; web app suffices for expense logging and splitting.)
- Build time: estimated 60 h vs available 80 h (hours/week x 8)

| dimension | score | cited from profile | reasoning |
|---|---|---|---|
| skills | 4/4 | Python, 2 years, built Flask web apps, basic React | Founder has direct experience with Flask and React, exactly the stack needed for a web app MVP. No new learning required. |
| budget | 4/4 | Budget (SGD): 500.0 | MVP can be built with free-tier services (e.g., Heroku free dyno, SQLite) and minimal costs for domain (optional). Budget is more than sufficient. |
| time | 4/4 | Hours per week: 10.0, Available build time: 80 hours | Estimated 60 hours is within the 80-hour available time. Founder can complete within 8 weeks at 10 hours/week. |
| channel | 4/4 | Network: NTU hall Telegram groups (~300 students), NTU Fintech Club | Direct access to target users (students in shared living) via Telegram groups and fintech club. Can promote and gather feedback easily. |

Missing: No explicit validation of willingness to pay for a low-cost alternative, No mention of existing competitors (e.g., Splitwise) and differentiation strategy

**Evidence (M2/M3)**

- [play_c478e353-d3af-4308-8bde-cd0666c05554] "the costs are out of this world. I am generally not one of these "apps should be free forever" type characters but theyre asking too much for an app like this. I would be happy to pay as needed on trips to help break up costs with people I'm traveling with but that's my only use case. Not worth a fu" (googleplay, emotion 4/5, payment: explicit_wtp) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=c478e353-d3af-4308-8bde-cd0666c05554)
- [apple_13221391316] "Not a bad app but wayyyy too expensive. If you made the app and all features available for a year for $10 I would definitely pay for it every year" (appstore, emotion 3/5, payment: explicit_wtp) [source](https://apps.apple.com/sg/app/id458023433?see-all=reviews)
- [play_7919a79c-6879-48bb-bbf1-3684f593e7db] "I like the app but in a household of two the price of £20 each is mad. Do I really want to pay that to forgo ads. Not really. Half the price and we've got a deal" (googleplay, emotion 3/5, payment: explicit_wtp) [source](https://play.google.com/store/apps/details?id=cz.destil.settleup&reviewId=7919a79c-6879-48bb-bbf1-3684f593e7db)
- [apple_12478492511] "A sub par app with a very expensive subscription. Not a big deal in feature but sticks you a big monthly bill" (appstore, emotion 3/5, payment: none) [source](https://apps.apple.com/sg/app/id458023433?see-all=reviews)
- [play_6843bbdb-7be9-4ed0-98f9-04f9e0328593] "2 star for advertisements. Paid subscriptions are just a money gouges, like micro transactions for games." (googleplay, emotion 3/5, payment: none) [source](https://play.google.com/store/apps/details?id=cz.destil.settleup&reviewId=6843bbdb-7be9-4ed0-98f9-04f9e0328593)
- [play_6e5f5229-da48-40f4-b2c1-7a0c2be35abf] "Used to be good, now they want to sell you pro and limit you all access possible. Not worth the price, 60usd/year for logging expenses is too much for an app that barely uses traffic." (googleplay, emotion 3/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=6e5f5229-da48-40f4-b2c1-7a0c2be35abf)
- [play_e5cd1eaa-548d-4bd8-803f-9146e29ac682] "who in the right mind is gonna pay £4.99 PER MONTH for an app most people will use once or twice a year???" (googleplay, emotion 3/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=e5cd1eaa-548d-4bd8-803f-9146e29ac682)
- [play_77e8bcdf-13cf-4515-809a-b4ab10724468] "good app but we need premium features which looks to me at the higher side." (googleplay, emotion 2/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=77e8bcdf-13cf-4515-809a-b4ab10724468)

**Competitor scan (M5)**: coverage `competitors_found`, direct 4, substitutes 0, sources appstore, googleplay

| competitor | type | price | Budgeting and spending insights | Group collaboration and sharing | Expense splitting and settlement | Multi-currency support | Data export and backup | Recurring and installment tracking | Receipt scanning and storage | Integrated payments | AI assistant and input | Search and history | source |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Splitwise | direct | Free; in-app purchases $1.48 - $119.99 per item | x | x | x | x | x | x | x | x |  | x | [link](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile) |
| Splid | direct | Free; in-app purchases $4.49 per item | x | x | x | x | x |  |  |  |  |  | [link](https://play.google.com/store/apps/details?id=splid.teamturtle.com.splid) |
| Flatmates | direct | Free; in-app purchases $9.48 - $67.98 per item |  |  |  |  |  |  |  |  |  |  | [link](https://play.google.com/store/apps/details?id=au.com.reagroup.flatmates) |
| Payto: AI Expense Manager | direct | Free | x | x |  |  |  | x |  |  | x |  | [link](https://apps.apple.com/sg/app/payto-ai-expense-manager/id6761049047?uo=4) |

Differentiation gaps (from 1-2 star competitor reviews):
- Free tier caps daily expense entries, making the app unusable for trips or ongoing shared expenses (Splitwise): "then after 4 expenses, YOU CAN NO LONGER ADD ANY. There is a daily expense cap of 4. that is crazy. what is this app even for??? you can't use it for vacations with friends with that limit." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=4cf1f1df-7364-4db7-87f2-6c43ce60a59a)
- Unskippable 10-second ad before each expense entry adds friction to core functionality (Splitwise): "Now can't even add a single expense without an unskiplable 10s Pro ad." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=7bb9221e-3c3b-40e5-90f2-c2d3b755a5d0)
- No intermediate pricing tiers; jump from free to pro is too steep for occasional users (Splitwise): "your jump from free to pro version is very steep. here's a suggestion. have multiple pricing tier, like lite, basic, everyday user and pro for example." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=8095aa38-a967-49d5-a14b-417f45303c9a)
- No one-time payment option; users who would pay a small fee are forced into subscriptions (Splitwise): "I'd happily pay a small one-time fee, but a monthly subscription for what you can easily replicate in a spreadsheet in 30 seconds?" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=171b0f6b-5248-4070-8737-81a0de5241db)
- Pro subscription provides no perceived benefits over free plan (Splitwise): "pro did not provide any benefits. ..stick with the free plan" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=cc44a8b5-3e45-474a-bfd8-ea232aa54854)
- Daily limit deducted even when no expense is actually added (Splitwise): "Daily expense limit is deducted even if you don't add an expense." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=17034d8f-266a-4dc2-a747-b84b4d422694)
- Annual-only subscription model doesn't fit pay-as-you-use needs (Splitwise): "instead of a "pay as you use", annual subscription has made me stop using it." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=0661d3d0-21da-42d5-ab63-af088c6fdae8)
- Aggressive repeated upsell prompts interrupt every page/click (Splitwise): "IN EVERY CLICK PAGE GO ON UPDATE PRO VERSION." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=1cbfb0e2-12ba-4a12-ac79-57407d7f0833)
- Push notifications used for debt-servicing advertisements, eroding trust (Splitwise): "Recently they have started pushing debt servicing advertisements in push notifications." [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=ea7db410-ad29-4d69-ad52-c75ef2246103)
- No refund or expiry reminder before charging for premium membership (Splitwise): "They refuse a refund after charging for a premium membership without any reminder about the expiry" [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=e9d7be4b-95ca-48b1-85bb-eb57830dec5f)

## #4 Shared financial records fail to sync reliably across devices and users, causing missing or inconsistent data and eroding trust.

- Combined **56.82** = evidence **64.94** x fit **0.875** (evidence rank 6, top-5 stability 38%)
- Authors 110 / items 116 / platforms 1; flags: low_evidence, single_platform
- Scores: frequency 1.00, emotion 0.52, recency 0.60, payment 0.40

**Founder fit (M4)**

- Leanest MVP (hypothesis, not evidence): `web_app` - A mobile-friendly web app for shared expense tracking with real-time sync via WebSockets. Users create groups, add expenses, and see live updates. Built with Flask (backend) and React (frontend), using SQLite for simplicity. Deployed on a free-tier service (e.g., Render) to stay within budget. (native needed: No native OS APIs required; web app suffices for core functionality.)
- Build time: estimated 70 h vs available 80 h (hours/week x 8)

| dimension | score | cited from profile | reasoning |
|---|---|---|---|
| skills | 3/4 | Python, 2 years, built Flask web apps, basic React | Founder has Flask and basic React skills, but real-time sync (WebSockets) and responsive UI may require minor learning. Doable within 8 weeks. |
| budget | 4/4 | Budget (SGD): 500.0 | MVP can be built with free tiers (Render, SQLite) and minimal costs (domain ~$10). Well within SGD 500. |
| time | 3/4 | Hours per week: 10.0, Available build time: 80 hours | Estimated 70 hours fits within 80-hour budget, but real-time sync adds complexity; tight but feasible with focused effort. |
| channel | 4/4 | Network: NTU hall Telegram groups (~300 students), NTU Fintech Club | Direct access to target users (students sharing expenses) via Telegram groups and fintech club for feedback and distribution. |

Missing: Experience with WebSockets or real-time sync, UI/UX design skills for mobile-friendly interface, Deployment and DevOps knowledge (e.g., free-tier hosting)

**Evidence (M2/M3)**

- [play_058392e4-1fac-43ec-a56f-f70849cda772] "latest version is completely unusable. Please try triucount app instead" (googleplay, emotion 4/5, payment: switching_intent) [source](https://play.google.com/store/apps/details?id=com.Splitwise.SplitwiseMobile&reviewId=058392e4-1fac-43ec-a56f-f70849cda772)
- [play_a36baed9-f450-4def-92ea-61707b75058a] "not trustfull. use it 2 months and decided to move to other app. Poor sinchronisation with other users who are in common group of bills and other problems..." (googleplay, emotion 3/5, payment: switching_intent) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=a36baed9-f450-4def-92ea-61707b75058a)
- [play_f811a9c1-cb89-4e29-a5e7-9126c847a2bc] "I had to log in again. Trips are visible but all expenses disappeared. This app cannot be trusted and is completely useless. Just a total loss of time." (googleplay, emotion 5/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=f811a9c1-cb89-4e29-a5e7-9126c847a2bc)
- [play_10591d76-5c3f-44f5-a449-b01f774fb964] "Expenses were out of sync in my device, so I logged out and in to force refresh it. now it is completely empty and only my partner can see the expenses. unusable." (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=10591d76-5c3f-44f5-a449-b01f774fb964)
- [play_396289d2-e3e7-4876-8acd-5a77d4594244] "terrible software architecture, the app loading times are horrendous, I was kicked out from random accounts for no reason, no security checks when a user is removed (and can't be added back) making the whole account unusable anymore since you don't know who owns to whom" (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=396289d2-e3e7-4876-8acd-5a77d4594244)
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

## #5 Users' expense records and shared group data unexpectedly disappear or become inaccessible, with no reliable way to recover them.

- Combined **53.02** = evidence **53.02** x fit **1.0** (evidence rank 9, top-5 stability 0%)
- Authors 15 / items 15 / platforms 1; flags: low_evidence, single_platform
- Scores: frequency 0.81, emotion 0.55, recency 0.50, payment 0.20

**Founder fit (M4)**

- Leanest MVP (hypothesis, not evidence): `web_app` - A simple web app for splitting shared expenses among NTU hall residents. Users create groups, add expenses, and see balances. Data is stored in a free-tier PostgreSQL database with automatic daily backups to ensure no data loss. Mobile-friendly responsive UI built with React and Flask. (native needed: No native OS APIs required; web app suffices for expense tracking and sharing.)
- Build time: estimated 60 h vs available 80 h (hours/week x 8)

| dimension | score | cited from profile | reasoning |
|---|---|---|---|
| skills | 4/4 | Python, 2 years, built Flask web apps, basic React | Founder has direct experience with Flask and React, exactly the stack needed for this web app. No new learning required. |
| budget | 4/4 | Budget (SGD): 500.0 | MVP can be built with free-tier services (e.g., Heroku free dyno, PostgreSQL free tier) and minimal costs for domain (~$15/year). Well within $500 budget. |
| time | 4/4 | Hours per week: 10.0, Available build time: 80 hours | Estimated 60 hours to build, which fits within 80-hour budget over 8 weeks at 10 hours/week. No overtime needed. |
| channel | 4/4 | Network: NTU hall Telegram groups (~300 students), NTU Fintech Club | Founder has direct access to target users via Telegram groups and fintech club, enabling immediate user acquisition and feedback. |

Missing: No explicit mention of database or backup experience, but can be learned quickly or use managed services., No prior experience with payment integration (not needed for MVP).

**Evidence (M2/M3)**

- [play_bf03201e-1638-4e7f-9999-ef464a9edf8e] "there have been a lot of bugs recently with all the data keep deleting itself, so frustrating... I filled so many entries and all of sudden, nothing at all. Happened many times already. Not sure I'll continue using it since the app it is not reliable" (googleplay, emotion 4/5, payment: switching_intent) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=bf03201e-1638-4e7f-9999-ef464a9edf8e)
- [play_161f762f-c749-4f5e-8637-16e1c02d3808] "they wiped all my exspenses because i went into one category and backed without editing or saving. ALLL MY EXSPENSES ARE GONE. I am sharing these exspenses with a friend." (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=161f762f-c749-4f5e-8637-16e1c02d3808)
- [play_796736ad-c045-4e38-a943-19c064ed86e0] "since a recent update, one of the two tricounts that I have keep disappearing and reappearing randomly! it's important notes that I keep here, it's not tolerable to just lose all the data like this or at least have it inaccessible for a while" (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=796736ad-c045-4e38-a943-19c064ed86e0)
- [play_7b4209f4-375c-4026-966d-b23f04ddb602] "It was working pretty well for me until ALL my tricounts were DELETED!!" (googleplay, emotion 4/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=7b4209f4-375c-4026-966d-b23f04ddb602)
- [play_1698c331-c07d-4465-9144-9df929b94fb6] "Tricounts are randomly disappearing and reappearing, staying unavailable for hours at best or days at worse. My role change without any action 2-3 times a year, so I need to set it back" (googleplay, emotion 3/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=1698c331-c07d-4465-9144-9df929b94fb6)
- [play_18d3c129-d872-4d08-8d9e-c862f30415c3] "my expenses are automatically deleted after refreshing." (googleplay, emotion 3/5, payment: none) [source](https://play.google.com/store/apps/details?id=com.tribab.tricount.android&reviewId=18d3c129-d872-4d08-8d9e-c862f30415c3)
- [play_28648ae3-0984-41a0-8bc5-7e74e4e2ffc1] "The record of purchases is deleted after less than a month. Poor!!" (googleplay, emotion 3/5, payment: none) [source](https://play.google.com/store/apps/details?id=cz.destil.settleup&reviewId=28648ae3-0984-41a0-8bc5-7e74e4e2ffc1)
- [play_5af69b97-5556-4627-8255-1ee6bb1aae34] "All of my data has been deleted automatically." (googleplay, emotion 3/5, payment: none) [source](https://play.google.com/store/apps/details?id=cz.destil.settleup&reviewId=5af69b97-5556-4627-8255-1ee6bb1aae34)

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
