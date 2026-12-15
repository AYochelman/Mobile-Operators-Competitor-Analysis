"""Breeze is read from its official Affiliate API since 2026-12-15
(api.breezesim.com/v1/products, paged, Authorization: <organisation key>).
The Shopify cache is a temporary fallback. No network here: requests.get is faked."""
import pytest
import requests

import scraper  # noqa: F401  (loads the scrapers package the way the app does)
import shopify_catalog as sc
from scrapers import breez


def _item(title, sku, usd, link="https://breezesim.com/products/x?variant=1"):
    return {"planName": title, "sku": sku, "link": link, "prices": {"USD": usd, "ILS": "99.0"},
            "coverages": []}


PAGES = {
    1: [_item("Canada", "esimd_1GB_7D_CA_V2", "4.5"), _item("Canada", "esimd_ULE_1D_CA_V2", "3.0")],
    2: [_item("Europe", "esimd_5GB_30D_REUP_V2", "19.0"),
        # skipped: no sku (gift card), a Travel Pass, an unmapped title
        {"planName": "Breeze eSIM Gift Card", "sku": None, "link": "", "prices": {"USD": "10.0"}},
        _item("10GB - Travel Pass", "travelpass_10GB_1M_RGB_x12", "400.0"),
        _item("Atlantis", "esimd_1GB_7D_ZZ_V2", "1.0")],
}


class _Resp:
    def __init__(self, status, payload):
        self.status_code, self._payload = status, payload

    def json(self):
        return self._payload


def _fake_api(monkeypatch, pages=PAGES, fail_page=None, total=None, calls=None):
    total = sum(len(v) for v in pages.values()) if total is None else total

    def fake_get(url, params=None, headers=None, timeout=None):
        assert url == breez.BREEZ_API_URL
        assert params["limit"] == breez.BREEZ_API_PAGE_SIZE
        if calls is not None:
            calls.append((params["currentPage"], headers.get("Authorization")))
        page = params["currentPage"]
        if page == fail_page:
            return _Resp(500, {})
        return _Resp(200, {"products": pages.get(page, []),
                           "pagination": {"currentPage": page, "pageSize": 100,
                                          "totalItems": total, "totalPages": len(pages)}})
    monkeypatch.setattr(requests, "get", fake_get)


@pytest.fixture(autouse=True)
def _no_shopify(monkeypatch):
    monkeypatch.setattr(sc, "LIVE", False)
    monkeypatch.setattr(sc, "products", lambda key: None)
    monkeypatch.setattr(breez, "_breez_api_key", lambda: "test-key")


def test_reads_every_page_with_the_key(monkeypatch):
    calls = []
    _fake_api(monkeypatch, calls=calls)
    plans = breez.scrape_breez_global(usd_rate=3.0)
    assert calls == [(1, "test-key"), (2, "test-key")]
    by_name = {p["plan_name"].replace("‏", ""): p for p in plans}
    assert sorted(by_name) == [
        "אירופה+ – 5GB – 30 ימים",
        "קנדה – 1GB – 7 ימים",
        "קנדה – ללא הגבלה – 1 יום",
    ]
    europe = by_name["אירופה+ – 5GB – 30 ימים"]
    # USD basis, never the API's ILS figure (FX-flap lesson of 2026-07-26)
    assert europe["currency"] == "USD" and europe["original_price"] == 19.0 and europe["price"] == 57.0
    assert europe["extras"][0] == "אירופה+"


def test_a_failed_page_means_no_api_catalog(monkeypatch):
    _fake_api(monkeypatch, fail_page=2)
    assert breez._breez_api_products() is None
    # ... and with no fresh Shopify cache either, the run stores nothing (rows age)
    assert breez.scrape_breez_global(usd_rate=3.0) == []


def test_a_short_catalog_is_rejected(monkeypatch):
    _fake_api(monkeypatch, total=50)          # pagination promises more than arrived
    assert breez._breez_api_products() is None


def test_api_failure_falls_back_to_the_shopify_cache(monkeypatch):
    _fake_api(monkeypatch, fail_page=1)
    cache = {"breez_country": [{"title": "Canada", "variants": [
                {"sku": "esimd_1GB_7D_CA_V2", "price": "4.50", "available": True}]}],
             "breez_regional": [{"title": "North America", "variants": [
                {"sku": "esimd_5GB_30D_RNA_V2", "price": "19.00", "available": True}]}]}
    monkeypatch.setattr(sc, "products", lambda key: cache.get(key))
    assert sorted(p["original_price"] for p in breez.scrape_breez_global(usd_rate=3.0)) == [4.5, 19.0]


def test_key_comes_from_env_before_config(monkeypatch):
    monkeypatch.undo()   # drop the autouse key stub for this test
    monkeypatch.setenv("BREEZ_API_KEY", " env-key ")
    assert breez._breez_api_key() == "env-key"


def test_new_regions_are_mapped():
    m = breez.BREEZ_EN_TO_HEBREW
    assert m["Europe"] == m["EU+"] == "אירופה+"
    assert m["Oceania"] == "אוקיאניה"
    assert m["Aaland Islands"] == "איי אולנד"
    # every deep-link handle belongs to a title the scraper maps
    assert set(breez.BREEZ_EN_TO_HANDLE) <= set(m)
    assert breez.BREEZ_HEB_TO_HANDLE["אירופה+"] == "esim-europe"
