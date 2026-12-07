"""M6 / M7 offline: numbers are parsed and computed by Python, every figure is sourced (verbatim
quote checked on the page) or labelled as an assumption, and M7's price is checked against the
competitor band. No network and no API key: the LLM, search and fetch are fakes."""
import json
import unittest

from m6_m7 import (business_model, market_size, parse_amount, parse_prices, price_band, pricing_markdown,
                   quote_ok, sizing_markdown)

REPORT = {
    "idea": {"target_customer": "home book collectors", "problem": "they forget what they own and buy duplicates",
             "solution": "a paid personal catalogue"},
    "pains": [
        {"score": {"n_authors": 33, "payment_breakdown": {"already_paying": 10, "stated_wtp": 0, "indirect": 2, "none": 21}},
         "competitors": [
             {"name": "Libib", "category": "direct", "is_relevant_competitor": True, "price_model": "subscription",
              "pricing_quote": "Libib Pro is S$9.99/month or S$99 per year.", "price_verified": True,
              "source_url": "https://www.libib.com/pricing"},
             {"name": "Goodreads", "category": "direct", "is_relevant_competitor": True, "price_model": "free",
              "pricing_quote": "Free: True. Price: 0 SGD. In-app purchases: False", "price_verified": True,
              "source_url": "https://play.google.com/store/apps/details?id=com.goodreads"},
             {"name": "BookBuddy", "category": "direct", "is_relevant_competitor": True, "price_model": "freemium",
              "pricing_quote": "Free: True. Price: 0 SGD. In-app purchases: True $4.99 per item.", "price_verified": True,
              "source_url": "https://play.google.com/store/apps/details?id=bookbuddy"}]},
        {"score": {"n_authors": 5, "payment_breakdown": {"already_paying": 0, "stated_wtp": 1, "indirect": 0, "none": 4}},
         "competitors": [
             {"name": "libib", "category": "direct", "is_relevant_competitor": True, "price_model": "subscription",
              "pricing_quote": "duplicate entry", "price_verified": True, "source_url": "x"},
             {"name": "CLZ Books", "category": "direct", "is_relevant_competitor": True, "price_model": "subscription",
              "pricing_quote": "CLZ Books costs US$1.99 per month.", "price_verified": True,
              "source_url": "https://clz.com/books"},
             {"name": "Notion", "category": "not_relevant", "is_relevant_competitor": False, "price_model": "subscription",
              "pricing_quote": "$10/month", "price_verified": True, "source_url": "https://notion.so"}]}]}

PAGES = {
    "https://www.singstat.gov.sg/households": "Key indicators. There were 1,397,700 resident households in 2023. "
                                               "Average household size was 3.09.",
    "https://blog.example.com/households": "Singapore has about 1.4 million homes, give or take.",
    "https://www.imda.gov.sg/smartphones": "In 2023, 97% of resident households had at least one smartphone.",
    "https://www.straitstimes.com/books": "Singapore's book market was worth S$150 million in 2023, the report says.",
    "https://api.worldbank.org/v2/country/SGP/indicator/SP.POP.TOTL?format=json&mrnev=1":
        json.dumps([{"page": 1}, [{"indicator": {"value": "Population, total"}, "date": "2023", "value": 5917648}]]),
}


class FakeLLM:
    """Answers by prompt; records the calls."""

    def __init__(self, plan=None, choice=None, extract=None):
        self.calls, self.plan, self.choice, self.extract = [], plan, choice, extract or {}

    def json(self, schema, system, user, purpose=""):
        self.calls.append((purpose, user))
        if purpose == "m6_plan":
            data = self.plan
        elif purpose == "m7_model":
            data = self.choice
        else:
            url = user.split("PAGE ", 1)[1].split("\n", 1)[0]
            data = self.extract.get(url, {"found": False, "value_text": "", "year": "", "quote": ""})
        return schema.model_validate(data)


PLAN = {"geography": "Singapore", "customer_unit": "household",
        "unit_count": {"name": "resident households", "query": "number of resident households Singapore"},
        "world_bank_indicators": ["SP.POP.TOTL", "NOT.A.CODE"],
        "sam_filters": [{"name": "households with a smartphone", "query": "share of households smartphone Singapore"}],
        "topdown": [{"name": "book market size", "query": "Singapore book market size"}],
        "assumptions": [{"name": "som_share", "value": 2, "unit": "share", "rationale": "small team, 3 years"},
                        {"name": "resident households", "value": 1300000, "unit": "count", "rationale": "fallback"}]}

EXTRACT = {
    "https://www.singstat.gov.sg/households": {"found": True, "value_text": "1,397,700", "year": "2023",
                                                "quote": "There were 1,397,700 resident households in 2023."},
    "https://blog.example.com/households": {"found": True, "value_text": "1.4 million", "year": "",
                                             "quote": "about 1.4 million homes"},
    "https://www.imda.gov.sg/smartphones": {"found": True, "value_text": "97%", "year": "2023",
                                            "quote": "In 2023, 97% of resident households had at least one smartphone."},
    "https://www.straitstimes.com/books": {"found": True, "value_text": "S$150 million", "year": "2023",
                                           "quote": "Singapore's book market was worth S$150 million in 2023"},
}

CHOICE = {"models": [
    {"model": "subscription", "fit": "possible", "reason": "Libib charges monthly", "evidence": ["Libib", "Made Up Inc"]},
    {"model": "freemium", "fit": "strong", "reason": "most rivals are free", "evidence": ["Goodreads", "payment signals"]},
    {"model": "one_time", "fit": "weak", "reason": "no one-time prices", "evidence": []}],
    "recommended": "freemium", "price": 4.99, "price_period": "month", "price_rationale": "inside the band",
    "assumptions": [{"name": "cac", "value": 10, "unit": "SGD", "rationale": "campus channels"},
                    {"name": "monthly_churn", "value": 5, "unit": "share", "rationale": "given in percent"},
                    {"name": "gross_margin", "value": 0.7, "unit": "share", "rationale": "store fees"},
                    {"name": "paid_conversion", "value": 0.05, "unit": "share", "rationale": "benchmark"}]}


def search(query, n=8):
    if "households" in query and "smartphone" not in query:
        return [{"url": "https://blog.example.com/households", "title": "blog"},
                {"url": "https://www.singstat.gov.sg/households", "title": "SingStat"}]
    if "smartphone" in query:
        return [{"url": "https://www.imda.gov.sg/smartphones", "title": "IMDA"}]
    if "book market" in query:
        return [{"url": "https://www.straitstimes.com/books", "title": "ST"}]
    return []


def fetch(url):
    return PAGES.get(url)


class ParsingTest(unittest.TestCase):
    def test_amounts(self):
        self.assertEqual(parse_amount("5.92 million")["value"], 5_920_000)
        self.assertAlmostEqual(parse_amount("97%")["value"], 0.97)
        self.assertEqual(parse_amount("S$150 million"), {"value": 150_000_000, "currency": "SGD", "percent": False})
        self.assertEqual(parse_amount("1,397,700")["value"], 1_397_700)
        self.assertIsNone(parse_amount("no number"))

    def test_quote_must_be_verbatim_and_hold_the_number(self):
        page = PAGES["https://www.singstat.gov.sg/households"]
        self.assertTrue(quote_ok(page, "there were 1,397,700  resident households in 2023.", "1,397,700"))
        self.assertFalse(quote_ok(page, "There were 1.4 million households", "1.4 million"))
        self.assertFalse(quote_ok(page, "There were 1,397,700 resident households in 2023.", "1.5 million"))

    def test_prices_and_periods(self):
        got = parse_prices("Pro is S$4.98/month or S$39.98 per year; lifetime $99")
        self.assertEqual([(p["amount"], p["currency"], p["period"]) for p in got],
                         [(4.98, "SGD", "month"), (39.98, "SGD", "year"), (99.0, "$", "one_time")])
        got = parse_prices("In-app purchases: True $1.48 - $119.99 per item.")
        self.assertEqual({p["period"] for p in got}, {"per_item"})


class PriceBandTest(unittest.TestCase):
    def test_band_from_quoted_competitor_prices(self):
        b = price_band(REPORT)
        self.assertEqual([c["name"] for c in b["competitors"]], ["Libib", "Goodreads", "BookBuddy", "CLZ Books"])
        m = b["monthly"]
        self.assertEqual(m["n"], 3)                               # 9.99/month, 99/year -> 8.25, 1.99/month
        self.assertEqual((m["min"], m["max"]), (1.99, 9.99))
        self.assertEqual(m["median"], 8.25)
        self.assertEqual(m["median_figure"]["source_url"], "https://www.libib.com/pricing")
        self.assertFalse(m["median_figure"]["assumption"])
        self.assertEqual(b["in_app"]["n"], 1)
        self.assertEqual(b["free_share"], 0.5)


class BusinessModelTest(unittest.TestCase):
    def test_choice_is_checked_and_unit_economics_computed(self):
        r = business_model(FakeLLM(choice=CHOICE), REPORT)
        self.assertEqual([m["model"] for m in r["models"]], ["subscription", "one_time", "commission", "freemium"])
        sub = r["models"][0]
        self.assertEqual(sub["evidence"], ["Libib"])                  # invented competitor dropped
        self.assertEqual(sub["dropped_evidence"], ["Made Up Inc"])
        self.assertEqual(r["models"][2]["reason"], "not assessed by the model")
        self.assertEqual(r["assumptions"]["monthly_churn"]["value"], 0.05)   # percent -> share
        self.assertTrue(r["price"]["assumption"])
        e = r["unit_economics"]
        self.assertAlmostEqual(e["monthly_revenue"]["value"], 4.99 * 0.05)
        self.assertAlmostEqual(e["ltv"]["value"], 4.99 * 0.05 * 0.7 / 0.05)
        self.assertAlmostEqual(e["ltv_cac"]["value"], 4.99 * 0.05 * 0.7 / 0.05 / 10)
        self.assertTrue(e["ltv"]["assumption"])
        checks = {c["check"]: c for c in r["checks"]}
        self.assertEqual(checks["price vs competitors"]["status"], "ok")
        self.assertEqual(checks["LTV / CAC"]["status"], "fail")          # 0.7 < 1
        md = pricing_markdown(r)
        self.assertIn("Recommended: freemium", md)
        self.assertIn("**assumption**", md)

    def test_price_far_outside_the_band_and_no_payment_signal_warn(self):
        rep = json.loads(json.dumps(REPORT))
        for p in rep["pains"]:
            p["score"]["payment_breakdown"] = {"already_paying": 0, "stated_wtp": 0, "indirect": 0, "none": 3}
        choice = dict(CHOICE, recommended="subscription", price=30, price_period="month")
        checks = {c["check"]: c for c in business_model(FakeLLM(choice=choice), rep)["checks"]}
        self.assertEqual(checks["price vs competitors"]["status"], "warn")
        self.assertEqual(checks["payment signals"]["status"], "warn")
        self.assertEqual(checks["free competitors"]["status"], "warn")


class MarketSizeTest(unittest.TestCase):
    def test_bottom_up_with_sources_and_topdown_crosscheck(self):
        llm = FakeLLM(plan=PLAN, choice=CHOICE, extract=EXTRACT)
        pricing = business_model(llm, REPORT)
        r = market_size(llm, REPORT, search, fetch, pricing)
        self.assertEqual(r["units"]["value"], 1_397_700)
        self.assertEqual(r["units"]["source_url"], "https://www.singstat.gov.sg/households")   # official source first
        self.assertEqual(r["units"]["source_tier"], 1)
        self.assertEqual(r["yearly_price"]["value"], 8.25 * 12)
        self.assertFalse(r["yearly_price"]["assumption"])                                 # a quoted competitor price
        tam = 1_397_700 * 8.25 * 12
        self.assertAlmostEqual(r["tam"]["value"], tam)
        self.assertFalse(r["tam"]["assumption"])
        self.assertAlmostEqual(r["sam"]["value"], tam * 0.97)
        self.assertAlmostEqual(r["som"]["value"], tam * 0.97 * 0.02)                      # 2 -> 2 %
        self.assertTrue(r["som"]["assumption"])
        self.assertEqual([f["indicator"] for f in r["world_bank"]], ["SP.POP.TOTL"])      # unknown code ignored
        self.assertEqual(r["world_bank"][0]["value"], 5917648)
        c = r["crosscheck"]
        self.assertAlmostEqual(c["ratio"], round(tam / 150e6, 3))
        self.assertEqual(c["status"], "consistent")
        md = sizing_markdown(r)
        self.assertIn("| TAM |", md)
        self.assertIn("[source](https://www.singstat.gov.sg/households)", md)
        self.assertIn("Top-down cross-check: consistent", md)

    def test_unverified_quote_is_dropped_and_assumption_used(self):
        extract = dict(EXTRACT)
        extract["https://www.singstat.gov.sg/households"] = {"found": True, "value_text": "1.5 million", "year": "",
                                                              "quote": "There were 1.5 million households"}
        extract["https://blog.example.com/households"] = {"found": True, "value_text": "2 million", "year": "",
                                                           "quote": "about 1.4 million homes"}   # number not in quote
        llm = FakeLLM(plan=PLAN, choice=CHOICE, extract=extract)
        r = market_size(llm, REPORT, search, fetch, None)
        self.assertTrue(r["units"]["assumption"])                       # the planner's fallback
        self.assertEqual(r["units"]["value"], 1_300_000)
        statuses = [a["status"] for a in r["lookups"][0]["attempts"]]
        self.assertTrue(any("assumption is used" in n for n in r["notes"]))
        self.assertEqual(statuses.count("quote not found verbatim on the page (dropped)"), 2)
        self.assertIsNone(r["yearly_price"])                            # no pricing and no annual_price assumption
        self.assertIsNone(r["tam"])
        self.assertTrue(any("TAM was not computed" in n for n in r["notes"]))


if __name__ == "__main__":
    unittest.main()
