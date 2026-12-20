"""Offline tests for the Tuki readers (scrapers/tuki.py), synthetic API data."""
import scraper  # noqa: F401  - scrapers/* import it as core
from scrapers import tuki


def _data(packages, countries=None, zones=None):
    return {"packages": packages, "countries": countries or [], "zones": zones or []}


def test_package_gb_numeric_and_unlimited_markers():
    assert tuki._tuki_package_gb({"gigaDataByte": "10"}) == (10.0, True)
    assert tuki._tuki_package_gb({"gigaDataByte": 0.5}) == (0.5, True)
    assert tuki._tuki_package_gb({"gigaDataByte": 0, "isUnlimited": True}) == (None, True)
    assert tuki._tuki_package_gb({"gigaDataByte": 0, "unlimitedData": "1"}) == (None, True)
    assert tuki._tuki_package_gb({"gigaDataByte": "Unlimited"}) == (None, True)
    assert tuki._tuki_package_gb({"gigaDataByte": 99999}) == (None, True)
    assert tuki._tuki_package_gb({"gigaDataByte": 0, "name": "ארה\"ב ללא הגבלה 7 ימים"}) == (None, True)


def test_package_gb_skips_what_is_not_clearly_unlimited():
    assert tuki._tuki_package_gb({"gigaDataByte": 0}) == (None, False)
    assert tuki._tuki_package_gb({"gigaDataByte": None, "isUnlimited": False}) == (None, False)
    assert tuki._tuki_package_gb({"gigaDataByte": 0, "isUnlimited": "false"}) == (None, False)
    # A data figure wins over a word in the text: 5GB stays 5GB.
    assert tuki._tuki_package_gb({"gigaDataByte": 5, "desc": "unlimited calls"}) == (5.0, True)


def test_local_emits_unlimited_rows_and_keeps_gb_names(monkeypatch):
    us = "ארצות הברית"
    data = _data(
        packages=[
            {"id": 1, "gigaDataByte": "10", "validityPeriodDays": 30, "price": "20"},
            {"id": 2, "gigaDataByte": "0", "isUnlimited": True, "validityPeriodDays": 7, "price": "19"},
            {"id": 3, "gigaDataByte": "0", "isUnlimited": True, "validityPeriodDays": 7, "price": "25"},
            {"id": 4, "gigaDataByte": "0", "validityPeriodDays": 7, "price": "9"},
        ],
        countries=[{"nameHeb": us, "countryPackagesIds": [1, 2, 3, 4]}],
    )
    monkeypatch.setattr(tuki, "_tuki_fetch_data", lambda: data)
    plans = {p["plan_name"].replace("\u200f", ""): p for p in tuki.scrape_tuki_local(None, 4.0)}
    assert set(plans) == {f"{us} – 10GB – 30 ימים", f"{us} – ללא הגבלה – 7 ימים"}
    unl = plans[f"{us} – ללא הגבלה – 7 ימים"]
    assert unl["data_gb"] is None and unl["original_price"] == 19.0 and unl["price"] == 76.0
    assert plans[f"{us} – 10GB – 30 ימים"]["data_gb"] == 10.0


def test_zones_and_global_handle_unlimited(monkeypatch):
    data = _data(
        packages=[
            {"id": 1, "locationZoneId": "g", "gigaDataByte": 3, "validityPeriodDays": 30, "price": 24},
            {"id": 2, "locationZoneId": "g", "gigaDataByte": 0, "isUnlimited": True, "validityPeriodDays": 10, "price": 49},
            {"id": 3, "locationZoneId": "e", "gigaDataByte": 0, "isUnlimited": 1, "validityPeriodDays": 15, "price": 30},
        ],
        zones=[{"id": "g", "name": "GLOBAL", "countries": ["a", "b"]},
               {"id": "e", "name": "Europe-multi-IMSI", "countries": ["a", "b"]}],
    )
    monkeypatch.setattr(tuki, "_tuki_fetch_data", lambda: data)
    glob = {p["plan_name"]: p for p in tuki.scrape_tuki_global(None, 4.0)}
    assert set(glob) == {"Tuki Global 3GB 30d", "Tuki Global Unlimited 10d"}
    assert glob["Tuki Global Unlimited 10d"]["data_gb"] is None
    regions = {p["plan_name"].replace("\u200f", ""): p for p in tuki.scrape_tuki_regions(None, 4.0)}
    assert regions["אירופה – ללא הגבלה – 15 ימים"]["data_gb"] is None
    assert regions["גלובלי – 3GB – 30 ימים"]["data_gb"] == 3


def test_parse_raw_accepts_js_assignment_and_plain_json():
    js = 'datasource.globalsimData={"packages": [], "countries": []};'
    assert tuki._tuki_parse_raw(js) == {"packages": [], "countries": []}
    assert tuki._tuki_parse_raw('{"packages": [1]}') == {"packages": [1]}


def test_parse_raw_rejects_an_incapsula_page():
    import pytest
    with pytest.raises(ValueError):
        tuki._tuki_parse_raw('<html style="height:100%"><head><META NAME="ROBOTS"></head></html>')


def _reset_cache(monkeypatch):
    monkeypatch.setattr(tuki, "_TUKI_CACHE", {"at": 0.0, "data": None})


def test_fetch_falls_back_to_the_browser_and_caches(monkeypatch):
    _reset_cache(monkeypatch)
    calls = {"plain": 0, "browser": 0}

    def plain():
        calls["plain"] += 1
        raise OSError("HTTP Error 403: Forbidden")

    def browser():
        calls["browser"] += 1
        return {"packages": [], "countries": [], "zones": []}

    monkeypatch.setattr(tuki, "_tuki_fetch_plain", plain)
    monkeypatch.setattr(tuki, "_tuki_fetch_browser", browser)
    assert tuki._tuki_fetch_data()["packages"] == []
    tuki._tuki_fetch_data()   # second scraper of the same run: served from the cache
    assert calls == {"plain": 1, "browser": 1}


def test_fetch_uses_plain_http_when_it_works(monkeypatch):
    _reset_cache(monkeypatch)
    monkeypatch.setattr(tuki, "_tuki_fetch_plain", lambda: {"packages": [7]})

    def browser():
        raise AssertionError("browser must not start")

    monkeypatch.setattr(tuki, "_tuki_fetch_browser", browser)
    assert tuki._tuki_fetch_data() == {"packages": [7]}


def _real_unlimited(pid, days, price, zone=2366):
    """An unlimited package as the API sent it on 2026-12-20 (fields trimmed)."""
    return {"id": pid, "name": f"ליוון {days} ימים", "price": price, "gigaDataByte": 0,
            "dataByte": 0, "locationZoneId": zone, "validityPeriodDays": days,
            "packageType": "UNLIMITED", "isFree": False, "dataByteName": None,
            "dataThrottling": "1024", "dataSliceDataBytes": 3221225472,
            "dataSliceGigaDataByte": 3.0}


def test_real_unlimited_shape_with_speed_note(monkeypatch):
    assert tuki._tuki_package_gb(_real_unlimited(1, 3, 9.0)) == (None, True)
    assert tuki._tuki_speed_note(_real_unlimited(1, 3, 9.0)) == "מהירות מלאה ל-3GB, אחר כך 1Mbps"
    assert tuki._tuki_speed_note({"dataSliceGigaDataByte": 0}) is None
    data = _data(packages=[_real_unlimited(1, 3, 9.0)],
                 countries=[{"nameHeb": "יוון", "countryPackagesIds": [1]}])
    monkeypatch.setattr(tuki, "_tuki_fetch_data", lambda: data)
    (plan,) = tuki.scrape_tuki_local(None, 4.0)
    assert plan["plan_name"].replace("\u200f", "") == "יוון – ללא הגבלה – 3 ימים"
    assert plan["data_gb"] is None
    assert plan["extras"] == ["יוון", "מהירות מלאה ל-3GB, אחר כך 1Mbps"]


def test_zone_unlimited_carries_the_speed_note(monkeypatch):
    pkg = _real_unlimited(2, 7, 30.0, zone="e")
    data = _data(packages=[pkg], zones=[{"id": "e", "name": "Europe-multi-IMSI", "countries": ["a", "b"]}])
    monkeypatch.setattr(tuki, "_tuki_fetch_data", lambda: data)
    (plan,) = tuki.scrape_tuki_regions(None, 4.0)
    assert plan["extras"] == ["אירופה", "מהירות מלאה ל-3GB, אחר כך 1Mbps"]
