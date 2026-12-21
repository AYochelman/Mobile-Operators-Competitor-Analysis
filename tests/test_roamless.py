"""Offline tests for the Roamless scraper (scrapers/roamless.py).

The payload shape is the real api.roamless.com default-destinations document
(2026-12-20), cut down to a country, a region, Palestine and a PAYG-only row.
Expected unlimited prices were checked against the live product page (Japan:
1 day $3.84, 3 days $11.43, 7 days $23.52).
"""
import scraper  # noqa: F401  (loads the monolith so scrapers.* can import it)
from scrapers import roamless


def _dest(code, name, dtype="COUNTRY", plans=None, unlimited=None, **extra):
    d = {
        "destination": name, "alpha2Code": code, "currencyCode": "USD",
        "destinationType": dtype, "voice": [], "sms": [],
        "data": [{
            "customerType": "RWR", "rate": 2.95,
            "dataProperties": {"network": [], "additional": {"tether": True}},
            "plans": plans or [],
            "unlimited": unlimited or [],
            "fixPlanDays": 30,
        }],
    }
    d.update(extra)
    return d


JAPAN_UNLIMITED = [
    {"customerType": "RU2", "gbRate": 1.28, "minDays": 1, "maxDays": 2,
     "unlimitedWindowSizeGB": 3, "throttleSpeedMbps": 1},
    {"customerType": "RU4", "gbRate": 1.27, "minDays": 3, "maxDays": 4,
     "unlimitedWindowSizeGB": 3, "throttleSpeedMbps": 1},
    {"customerType": "RU9", "gbRate": 1.12, "minDays": 5, "maxDays": 9,
     "unlimitedWindowSizeGB": 3, "throttleSpeedMbps": 1},
]

PAYLOAD = {"destinations": [
    _dest("JP", "JAPAN", plans=[
        {"customerType": "RW1", "rate": 3.95, "dataCapGb": 1, "expirationDays": 30},
        {"customerType": "RW50", "rate": 45.95, "dataCapGb": 50.0, "expirationDays": 30},
        {"customerType": "RW0", "rate": 0, "dataCapGb": 0, "expirationDays": 30},
    ], unlimited=JAPAN_UNLIMITED),
    _dest("RGER", "EUROPE", dtype="REGION", plans=[
        {"customerType": "RW1", "rate": 4.95, "dataCapGb": 1, "expirationDays": 30},
    ], availableDestinations=["FR", "DE"]),
    _dest("PS", "PALESTINE", plans=[
        {"customerType": "RW1", "rate": 17.95, "dataCapGb": 1, "expirationDays": 30},
    ]),
    _dest("ZZ", "NOWHERE", plans=[
        {"customerType": "RW1", "rate": 1.0, "dataCapGb": 1, "expirationDays": 30},
    ]),
]}


def _by_name(plans):
    return {p["plan_name"].replace("\u200f", ""): p for p in plans}


def test_fixed_and_unlimited_plans():
    plans = _by_name(roamless.parse_roamless_catalog(PAYLOAD, usd_rate=4.0))
    fixed = plans["יפן – 1GB – 30 ימים"]
    assert fixed["original_price"] == 3.95 and fixed["price"] == 15.8
    assert fixed["data_gb"] == 1.0 and fixed["days"] == 30 and fixed["currency"] == "USD"
    assert fixed["extras"] == ["יפן"]
    assert "יפן – 50GB – 30 ימים" in plans
    # zero-size / zero-price rows are not plans
    assert not any("– 0GB" in n or "– 0MB" in n for n in plans)

    # per day = cents(gbRate) x 3GB window, total = per day x days (site's own formula)
    assert plans["יפן – ללא הגבלה – 1 יום"]["original_price"] == 3.84
    assert plans["יפן – ללא הגבלה – 3 ימים"]["original_price"] == 11.43
    assert plans["יפן – ללא הגבלה – 7 ימים"]["original_price"] == 23.52
    unl = plans["יפן – ללא הגבלה – 5 ימים"]
    assert unl["data_gb"] is None and unl["days"] == 5
    assert unl["extras"] == ["יפן", "מהירות מלאה ל-3GB ביום, אחר כך 1Mbps"]
    # bands stop at 9 days here, so 10+ day plans are not invented
    assert "יפן – ללא הגבלה – 10 ימים" not in plans


def test_region_and_skips(caplog):
    with caplog.at_level("WARNING"):
        plans = _by_name(roamless.parse_roamless_catalog(PAYLOAD, usd_rate=4.0))
    assert plans["אירופה – 1GB – 30 ימים"]["extras"] == ["אירופה"]
    assert not any(n.startswith("פלסטין") for n in plans)       # skipped on purpose
    assert not any(p["extras"][0] == "ישראל" for p in plans.values())
    assert "ZZ=NOWHERE" in caplog.text                            # unmapped is logged


def test_every_region_code_is_mapped():
    assert set(roamless.ROAMLESS_REGIONS) == {
        "RGER", "RGAS", "RGAF", "RGME", "RGNA", "RGLA", "RGCR", "RGGL"}


def test_scraper_returns_empty_on_http_failure(monkeypatch):
    import requests

    def boom(*a, **k):
        raise requests.ConnectionError("down")
    monkeypatch.setattr(requests, "get", boom)
    assert roamless.scrape_roamless_global(usd_rate=4.0) == []
