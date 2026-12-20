"""Offline tests for the unlimited packages that GigSky, Best Connect and eSIM.io
sell and that their readers used to drop without a word (same bug as Tuki's,
found by the 2026-12-20 provider audit). Synthetic data in the real shapes."""
import io
import json
import logging

import scraper  # noqa: F401  - scrapers/* import it as core
from scrapers import bestconnect, esimio, gigsky

RLM = "\u200f"


def _names(plans):
    return {p["plan_name"].replace(RLM, ""): p for p in plans}


# ── GigSky ───────────────────────────────────────────────────────────────────
def _gigsky_payload(plans):
    return {
        "currencyCodes": ["BRL", "CAD", "EUR", "GBP", "JPY", "USD"],
        "list": [{
            "planBundleType": "COUNTRY", "planBundleName": "United States",
            "countryCodes": ["US"], "isRecurringPlan": False, "plans": plans,
        }],
    }


def _variable_unlimited(rows):
    return {
        "dataLimitInKB": 0, "validityPeriodInDays": 1, "freePlan": False,
        "chargingType": "UNLIMITED", "isVariableDuration": True, "prices": None,
        "variableDurationInfo": {"minDurationDays": 1, "maxDurationDays": 30, "prices": rows},
        "planThrottlingDetails": {"unthrottledDataCapInBytes": 3758096384,
                                  "throttledSpeedInKbps": 500, "isDailyUnlimited": True},
    }


def _run_gigsky(monkeypatch, plans):
    class _Resp:
        def raise_for_status(self):
            pass

        def json(self):
            return _gigsky_payload(plans)

    import requests
    monkeypatch.setattr(requests, "get", lambda *a, **k: _Resp())
    return gigsky.scrape_gigsky_global(None, usd_rate=4.0)


def test_gigsky_variable_unlimited_keeps_common_durations(monkeypatch):
    # [days, discountId, discountPercent, BRL, CAD, EUR, GBP, JPY, USD]
    rows = [[d, 153, 5, 1, 1, 1, 1, 1, 2.0 * d] for d in range(1, 31)]
    plans = _names(_run_gigsky(monkeypatch, [
        {"dataLimitInKB": 1048576, "validityPeriodInDays": 7, "prices": [0, 0, 0, 0, 0, 2.99]},
        _variable_unlimited(rows),
    ]))
    unl = {n: p for n, p in plans.items() if p["data_gb"] is None}
    assert sorted(p["days"] for p in unl.values()) == list(gigsky.GIGSKY_VARIABLE_DAYS)
    p = plans["ארצות הברית – ללא הגבלה – 7 ימים"]
    assert p["original_price"] == 14.0 and p["price"] == 56.0
    assert p["extras"] == ["ארצות הברית", "גלישה יומית ללא הגבלה",
                           "מהירות מלאה ל-3.5GB ביום, אחר כך 500kbps"]
    assert plans["ארצות הברית – ללא הגבלה – 1 יום"]["original_price"] == 2.0
    # The fixed 1GB plan is untouched.
    assert plans["ארצות הברית – 1GB – 7 ימים"]["original_price"] == 2.99


def test_gigsky_warns_on_unreadable_price_not_on_free_tier(monkeypatch, caplog):
    free = {"dataLimitInKB": 102400, "validityPeriodInDays": 7, "prices": [0.0] * 6}
    with caplog.at_level(logging.WARNING):
        assert _run_gigsky(monkeypatch, [free]) == []
    assert "no readable USD price" not in caplog.text
    broken = {"dataLimitInKB": 0, "chargingType": "UNLIMITED", "isVariableDuration": True,
              "prices": None, "variableDurationInfo": {}}
    with caplog.at_level(logging.WARNING):
        assert _run_gigsky(monkeypatch, [broken]) == []
    assert "skipped 1 plan(s) with no readable USD price" in caplog.text


def test_gigsky_speed_note_variants():
    note = gigsky._gigsky_speed_note
    assert note({}) is None
    assert note({"planThrottlingDetails": {"unthrottledDataCapInBytes": 2 * 1024 ** 3,
                                           "throttledSpeedInKbps": 1024}}) == "מהירות מלאה ל-2GB, אחר כך 1Mbps"


# ── Best Connect ─────────────────────────────────────────────────────────────
def _bc_listing(name, total_mb, days, usd):
    return {"name": name, "services": [{"name": name, "total_mb": total_mb}],
            "prices": [{"price": usd, "validity_days": days}]}


def test_bestconnect_keeps_unlimited_offers(monkeypatch, caplog):
    body = {"listings": [
        _bc_listing("3 GB Data for 7 Days", 3072, 7, 6.0),
        _bc_listing("Unlimited 7 Days", 0, 7, 31.2),
        _bc_listing("Mystery offer", 0, 5, 9.0),
    ]}
    import urllib.request
    monkeypatch.setattr(urllib.request, "urlopen",
                        lambda req, timeout=None: io.BytesIO(json.dumps(body).encode()))
    with caplog.at_level(logging.WARNING):
        plans = _names(bestconnect._fetch_bestconnect_catalog(
            "united-states-esim", "United States", "cid", 4.0))
    assert set(plans) == {"ארצות הברית – 3GB – 7 ימים", "ארצות הברית – ללא הגבלה – 7 ימים"}
    unl = plans["ארצות הברית – ללא הגבלה – 7 ימים"]
    assert unl["data_gb"] is None and unl["original_price"] == 31.2
    assert unl["extras"] == ["ארצות הברית", "גלישה ללא הגבלה"]
    # An offer with no data figure and no unlimited word is skipped, and said so.
    assert "skipped 1 offer(s)" in caplog.text and "Mystery offer" in caplog.text


# ── eSIM.io ──────────────────────────────────────────────────────────────────
def _esimio_pkg(days, usd, unlimited=False, gb=5):
    return {"name": f"Albania {'Unlimited' if unlimited else f'{gb} GB'} {days} Days",
            "data": gb * 1024 ** 3, "duration": days,
            "durationUnit": "DAY" if unlimited else "DAYS",
            "isUnlimited": unlimited, "price": {"price": usd, "currency": "USD"}}


def test_esimio_page_packages_reads_both_arrays():
    stream = json.dumps({"packages": [_esimio_pkg(30, 4.0)],
                         "unlimitedPackages": [_esimio_pkg(1, 5.0, unlimited=True)]},
                        separators=(",", ":"))  # the RSC stream is compact JSON
    html = '<script>self.__next_f.push([1,' + json.dumps(stream) + '])</script>'
    pkgs = esimio._esimio_page_packages(html)
    assert [p["isUnlimited"] for p in pkgs] == [False, True]


def test_esimio_unlimited_plans():
    plans = _names(esimio._esimio_packages_to_plans(
        [_esimio_pkg(30, 4.0), _esimio_pkg(1, 5.0, unlimited=True),
         _esimio_pkg(7, 30.0, unlimited=True)], "אלבניה", 4.0))
    assert set(plans) == {"אלבניה – 5GB – 30 ימים", "אלבניה – ללא הגבלה – 1 יום",
                          "אלבניה – ללא הגבלה – 7 ימים"}
    p = plans["אלבניה – ללא הגבלה – 7 ימים"]
    assert p["data_gb"] is None and p["days"] == 7 and p["price"] == 120.0
    assert p["extras"] == ["אלבניה", "גלישה ללא הגבלה",
                           "מהירות מלאה ל-5GB ביום, אחר כך מהירות מופחתת"]
