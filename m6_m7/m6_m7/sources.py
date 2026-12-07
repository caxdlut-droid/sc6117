"""Where M6 gets numbers. All network access goes through two callables the caller passes in,
so the agent can reuse its own search / fetch (robots.txt, proxy) and tests run offline:
    search(query, n) -> [{"url", "title"}]
    fetch(url)       -> page text, or None
World Bank figures come from its open API (no key) through the same fetch callable."""
from __future__ import annotations

import json
from urllib.parse import urlparse

# Indicators the planner may ask for (code-checked whitelist).
WORLD_BANK = {
    "SP.POP.TOTL": ("population", "people"),
    "SP.POP.1564.TO": ("population aged 15-64", "people"),
    "SP.POP.65UP.TO": ("population aged 65+", "people"),
    "SP.URB.TOTL": ("urban population", "people"),
    "SE.TER.ENRL": ("tertiary education enrolment", "students"),
    "IT.NET.USER.ZS": ("individuals using the internet", "share"),
    "NY.GDP.PCAP.CD": ("GDP per capita", "USD"),
    "NE.CON.PRVT.PC.KD": ("household final consumption per capita (constant 2015 USD)", "USD"),
}
ISO3 = {"singapore": ("SGP", "SG"), "malaysia": ("MYS", "MY"), "indonesia": ("IDN", "ID"), "thailand": ("THA", "TH"),
        "vietnam": ("VNM", "VN"), "philippines": ("PHL", "PH"), "china": ("CHN", "CN"), "hong kong": ("HKG", "HK"),
        "india": ("IND", "IN"), "japan": ("JPN", "JP"), "south korea": ("KOR", "KR"), "australia": ("AUS", "AU"),
        "united kingdom": ("GBR", "GB"), "united states": ("USA", "US"), "world": ("WLD", "1W")}
# Source tiers: official statistics first, then international bodies, then everything else.
TIER1 = ("singstat.gov.sg", "data.gov.sg", ".gov.sg", ".gov", "worldbank.org", "un.org", "imf.org", "oecd.org",
         "ilo.org", "who.int", "europa.eu", ".gov.uk")
TIER2 = ("statista.com", "mckinsey.com", "deloitte.com", "pwc.com", "kpmg.com", "bain.com", "bcg.com",
         "euromonitor.com", "ibisworld.com", "grandviewresearch.com", "mordorintelligence.com", "reuters.com",
         "straitstimes.com", "businesstimes.com.sg", "channelnewsasia.com", "bloomberg.com")


def tier(url: str) -> int:
    host = urlparse(url).netloc.lower()
    if any(host.endswith(d) or d in host for d in TIER1):
        return 1
    if any(host.endswith(d) for d in TIER2):
        return 2
    return 3


def country_codes(geography: str) -> tuple[str, str] | None:
    return ISO3.get((geography or "").strip().lower())


def world_bank(fetch, indicator: str, geography: str) -> dict | None:
    """Latest non-empty value: {value, year, label, unit, source_url, quote}. The quote is built from
    the API record (value and year as returned), so it can be checked against the fetched text."""
    codes = country_codes(geography)
    if indicator not in WORLD_BANK or not codes:
        return None
    iso3, iso2 = codes
    api = f"https://api.worldbank.org/v2/country/{iso3}/indicator/{indicator}?format=json&mrnev=1"
    raw = fetch(api)
    if not raw:
        return None
    try:
        rows = json.loads(raw)[1] or []
    except (ValueError, IndexError, TypeError):
        return None
    row = next((r for r in rows if r.get("value") is not None), None)
    if not row:
        return None
    label, unit = WORLD_BANK[indicator]
    value = float(row["value"])
    if unit == "share":
        value /= 100
    return {"value": value, "year": str(row.get("date")), "label": label, "unit": unit,
            "source_url": f"https://data.worldbank.org/indicator/{indicator}?locations={iso2}",
            "quote": f"World Bank API {indicator} {iso3} {row.get('date')}: {row['value']}", "api_url": api}
