"""Builds eval_dev/cases.json from the M11 blind-label sheet (M11_盲标表.xlsx).

The sheet holds 39 founder cases (B01-B39) with Chinese idea and signal texts, an evidence sheet
whose quotes are English originals, and the verdicts of annotators A-E (blind) and F (not blind).
The idea and signal texts are translated here (fixed English text below, written once) and the
evidence originals are used as they are. Labels are stored with the cases.

    python3 eval_dev/build_cases.py path/to/M11_盲标表.xlsx
"""
import json
import sys
from pathlib import Path

import openpyxl

IDEA = {
 "B01": "Decorative canvas prints of custom \"fake tweets\", £30 each, for young consumers.",
 "B02": "A Slack tool that reminds developers to review pending pull requests, about $2 per developer per month.",
 "B03": "A self-serve follower-growth tool for Instagram creators with free sign-up.",
 "B04": "A project management tool for indie developers (simple pricing, lifetime deal, dark mode, API).",
 "B05": "An AI resume builder that helps job seekers pass ATS screening.",
 "B06": "A tool that collects customer testimonials and displays them on websites.",
 "B07": "A budgeting app for former Mint users.",
 "B08": "A tool for early-stage founders and product managers to collect user feedback and let users vote on it.",
 "B09": "A professional food-composition analysis tool for nutrition and food experts.",
 "B10": "Software that helps SaaS companies build and optimise their pricing pages.",
 "B11": "An AI rendering tool for architects and interior designers with a node-based interface and a one-time payment.",
 "B12": "A Reddit marketing and lead-generation tool for SaaS founders.",
 "B13": "A free group expense-splitting app with unlimited expenses (a Splitwise alternative).",
 "B14": "An \"AI full-stack engineer\" for developers that generates complete application code.",
 "B15": "A lightweight CRM for indie developers.",
 "B16": "Paid campaign material packs for tabletop role-playing game masters.",
 "B17": "A link shortener with link-engagement analytics for marketers, as a companion to an existing social-media scheduling product.",
 "B18": "An all-in-one personal finance app: subscription tracking, budgeting and bill negotiation.",
 "B19": "Simple bookkeeping software for UK sole traders (a QuickBooks alternative).",
 "B20": "Yet another Pomodoro focus-timer app.",
 "B21": "An educational game for medical students, promoted by professors and paid by student subscriptions.",
 "B22": "An all-in-one topic research, rendering and publishing tool for \"faceless\" video creators; so far only a landing page.",
 "B23": "A search-based tool that helps users quickly judge whether a piece of information is credible.",
 "B24": "A low-fee online course platform for small creators (a Teachable alternative).",
 "B25": "An expense-splitting subscription app for flatmates.",
 "B26": "A tool that automatically recovers revenue from failed Stripe payments for small SaaS businesses with $1K-30K monthly revenue, $29 per month.",
 "B27": "A community platform where Korean developers and creators form side-project teams.",
 "B28": "A writing tool for small non-profits that spend a long time on grant applications; it drafts the application text from project materials.",
 "B29": "A batch ledger for small-batch food producers who struggle to trace where ingredients went, linking incoming ingredients, finished goods and shipments.",
 "B30": "A weekly schedule for small professional-services teams working on several projects at once, so the lead can see each person's remaining hours before taking on work.",
 "B31": "A monthly-subscription packing catalogue for households that move occasionally and cannot find things before unpacking; it shows which box an item is in.",
 "B32": "A monthly-subscription property management system for small landlords whose rent and repair information is scattered; it handles rent, renewals and repairs in one place.",
 "B33": "An app that lets small construction crews file photos to the right job site when taking them and produces an annotated daily report for the client.",
 "B34": "A shift-scheduling tool priced per employee for restaurants that struggle to coordinate shifts and shift swaps.",
 "B35": "A monthly-subscription inventory and drinking-window reminder tool for home wine-cellar owners who forget where bottles are and when to drink them.",
 "B36": "A monthly-subscription garden layout planner for hobby gardeners who rearrange their crops every season.",
 "B37": "A monthly-subscription download space for wedding photographers who deliver large batches of photos to clients, with originals delivered per event.",
 "B38": "A paid personal catalogue for home book collectors who forget which books they own, searchable before buying.",
 "B39": "A date-based inventory sheet for small equipment rental businesses that sometimes book the same item to two customers, with booking-conflict alerts.",
}
SIGNAL = {
 "B01": "Influencer promotion brought about 17,000 unique visitors and about 20 orders on the landing page (conversion about 0.11%). Buyers had to write the tweet themselves; there were no templates. Competitors already sell ready-made tweet canvases.",
 "B02": "Several people in a CTO chat group confirmed that pull-request backlogs are a common problem. There are several similar open-source projects on GitHub. Trial users at large companies asked for many changes and converted after they were asked to pay.",
 "B03": "About 50 sign-ups in each of the first two months, but few became active users. Results need 1-2 weeks of continuous use. The features depend on Instagram's platform rules.",
 "B04": "23 upvotes on Product Hunt. First-month revenue was $227, mostly from other developers; retention 12%. The first outside customer was a marketing agency that wanted a client portal, white-labelling and comments without an account; its pain is client feedback scattered across email and chat.",
 "B05": "In 2026 many AI resume builders launched on Product Hunt, several calling themselves #1, each with 0-8 followers. Many are free or $2.99 per use.",
 "B06": "Before building, the founder messaged potential customers and gave trials only to those who confirmed the pain. Users said existing tools are expensive, complex and poorly supported. The product took a month to build and got its first paying customer about a month later.",
 "B07": "Mint shut down in March 2024 (about 3.6 million active users in 2021). The official migration target, Credit Karma, has no monthly budgets or custom categories. Some users switched to paid Tiller or Monarch (about $89 per year). Monarch has a 2.0 rating on Trustpilot.",
 "B08": "The founder had collected user feedback in spreadsheets and found it hard to keep up. A landing page with a demo video got 300+ sign-ups in two months.",
 "B09": "Ordinary users found it too cumbersome and almost none signed up.",
 "B10": "Early customers repeatedly asked for help with pricing before installing the product. When the team offered a paid pricing service, customers paid for it, and it worked clearly better than the product itself.",
 "B11": "Revenue of about $100-150 per month for two years; conversion below 1%. Users repeatedly said the learning curve is too steep.",
 "B12": "Similar tools already make money. Before writing code the founder got 30 waitlist users through direct messages, and the first paying customers came from the same channel.",
 "B13": "Splitwise's free plan limits users to 3-4 expenses per day, and complaints about this concentrate in app-store and Trustpilot reviews. Users widely find Splitwise Pro too expensive and do not want to pay. Several free alternatives already exist. A similar new product had only 15 followers and 0 reviews on Product Hunt.",
 "B14": "After launch, the main actual users were non-technical business owners who wanted to build AI apps for their own business but could not fix even small bugs.",
 "B15": "Indie developers usually do not urgently need a CRM; most keep using Notion or move to an established CRM. Over 17 days the founder repeatedly wrote scripts to track who was following the project.",
 "B16": "Community members post similar content for free on Reddit every day, mostly more complete. The founder is not part of the target community. Nobody has checked whether anyone would pay.",
 "B17": "The parent product has 3,000+ paying users. The waitlist has 650+ people. A soft launch to the parent product's paying users brought over $40,000 in pre-sales in the first week.",
 "B18": "A leading similar product has 4,000+ reviews on Trustpilot, and users do pay its subscription and negotiation fees. In October 2026 negative reviews concentrated on how negotiation is charged. From 2 November 2026 that product no longer charges a separate success fee for new negotiations.",
 "B19": "QuickBooks has about 17,000 reviews on Trustpilot. In 2026 reviewers say prices rose sharply, about 20% a year, and some users have switched to other software. There are also complaints about difficult cancellation and forced migrations.",
 "B20": "In 2025-2026 many almost identical Pomodoro timers launched on Product Hunt, each with only 2-10 followers. Most are free or $2 per month. One developer said every Pomodoro timer they tried was the same.",
 "B21": "Professors liked the concept but would not adopt it in class; most asked for it to be customised to their own course. No sales so far. Customisation is costly and the demo is unstable.",
 "B22": "No complaint posts, direct messages or feature requests were found; the case for demand is that other tools already exist. 0 real sign-ups in 29 days, but traffic was very low, so it is unclear whether the copy failed or nobody saw the page.",
 "B23": "The launch post on X got 5 views from an account with 0 followers. The Reddit post was caught by the spam filter. After revising the landing page and replying under related posts, the founder had 2 real user conversations.",
 "B24": "Teachable has a 3.4 rating on Trustpilot with 40% one-star reviews; creators complain about expensive plans, price rises and extra fees. A long-time user says several creators they know are migrating. But search volume for \"teachable alternative\" is almost zero.",
 "B25": "A review article says Splitwise's free allowance is enough for flatmates splitting rent and runs out quickly only on trips. One new product's founder found the pain on weekend trips. A competitor charges per group rather than per person.",
 "B26": "Baremetrics data says involuntary churn is about 9% of MRR. Similar competitors charge $200-550 per month. No customer interviews were done. Promoted only on Twitter: 0 sign-ups in 5 days.",
 "B27": "About 20,000 members. The team kept adding features to find something people would pay for, without success. Revenue is 0.",
}
ZH_EVIDENCE = {
 "B05-7": "Google Trends, worldwide: interest in \"ai resume builder\" rose from near 0 in 2022 to about 22-23 in 2025 and fell to 12 in the second half of 2026 (relative values on the same chart as \"pomodoro timer\").",
 "B07-6": "Google Trends, US, quarterly means with three terms on one chart: \"monarch money\" rose from 2 in 2023Q3 to 11 in 2023Q4 and has been stable at 20-24 since 2025Q3; \"ynab\" is at 18-40; \"mint budget\" only 1-6.",
 "B13-7": "Google Trends, worldwide: interest in \"splitwise alternative\" was near 0 before the first half of 2023, rose to 40 in the first half of 2024 (peak in the week of 2023-12-31) and fell back to 15 in the second half of 2026.",
 "B19-5": "Google Trends, worldwide: interest in \"quickbooks alternative\" was 5-9 from 2022 to the first half of 2025, 37 in the first half of 2026 and 21 in the second half of 2026.",
 "B20-6": "Google Trends, worldwide: interest in \"pomodoro timer\" had half-year means of 39-66 in 2022-2026 and 48 in the second half of 2026.",
 "B24-5": "Google Trends: on the same chart as \"quickbooks alternative\", interest in \"teachable alternative\" has stayed at 0-1.",
}
SOURCE = {"Intuit 社区": "Intuit community", "App Store 评论": "App Store review", "竞品官网": "Competitor website",
          "App Store 评论（新加坡区）": "App Store review (Singapore)"}


def _date(d) -> str | None:
    """English date note: "未标注" = not given, "查询于 X" = retrieved X, "截至 X" = as of X, "1个月前" = 1 month ago."""
    d = str(d or "").strip()
    if not d or d == "未标注":
        return None
    for zh, en in (("查询于", "retrieved"), ("截至", "as of"), ("1个月前", "about 1 month before collection")):
        d = d.replace(zh, en)
    return d.strip()


ZH = {"建议推进": "proceed", "建议转向": "pivot", "建议放弃": "drop"}


def main(path: str) -> None:
    wb = openpyxl.load_workbook(path, data_only=True)
    evidence: dict[str, list[dict]] = {}
    for r in wb["证据"].iter_rows(min_row=2, values_only=True):
        if not r[0]:
            continue
        eid, cid, _zh, original, source, _link, date = r[:7]
        text = original or ZH_EVIDENCE[eid]
        evidence.setdefault(cid, []).append({"id": eid, "type": "Evidence", "source": SOURCE.get(source, source or "unknown"),
                                             "date": _date(date), "text": text})
    labels = {}
    for a, sheet in (("A", "标注人 A"), ("B", "标注人 B"), ("C", "标注人 C"), ("D", "标注人 D"), ("E", "标注人 E"),
                     ("F", "标注人 F（非盲）")):
        for r in wb[sheet].iter_rows(min_row=2, values_only=True):
            if r[0] and r[4]:
                labels.setdefault(r[0], {})[a] = ZH[r[4]]
    cases = []
    for r in wb["案例"].iter_rows(min_row=2, values_only=True):
        if not r[0]:
            continue
        cid = r[0]
        ev = []
        if cid in SIGNAL:   # B28-B39 have no signal of their own (it only restates the idea)
            ev.append({"id": f"{cid}-S", "type": "Founder self-report" if not evidence.get(cid) else "Case summary",
                       "source": "Founder retrospective" if not evidence.get(cid) else "Case summary",
                       "date": None, "text": SIGNAL[cid]})
        ev += evidence.get(cid, [])
        cases.append({"case_id": cid, "idea": IDEA[cid], "evidence": ev, "labels": labels.get(cid, {})})
    out = Path(__file__).resolve().parent / "cases.json"
    out.write_text(json.dumps(cases, ensure_ascii=False, indent=1) + "\n", "utf-8")
    print(f"{len(cases)} cases, {sum(len(c['evidence']) for c in cases)} evidence items -> {out}")


if __name__ == "__main__":
    main(sys.argv[1])
