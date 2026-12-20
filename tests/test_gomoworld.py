"""GoMoWorld: plans are read from the offers JSON in the page's Next.js flight data
(site rebuilt ~2026-12-18; the old text parser returned nothing for every page)."""
import json

import scraper  # noqa: F401  (loads the monolith before the provider module)
from scrapers import gomoworld as g


def _page(offers, promos):
    payload = json.dumps({"zone": {"id": "United States"}, "offers": offers,
                          "promos": promos, "trialOffer": {"id": "US_1024"}},
                         separators=(",", ":"))
    # The flight data is split across chunks, sometimes mid-object.
    half = len(payload) // 2
    chunks = ["1:" + payload[:half], payload[half:]]
    scripts = "".join(
        '<script>self.__next_f.push([1,%s])</script>' % json.dumps(c) for c in chunks)
    return "<html><body>" + scripts + "</body></html>"


def _offer(oid, gb_kb, days, ils, unlimited=False, active=True, pops=("public",)):
    return {"id": oid, "volume": gb_kb, "duration": days * 86400, "isUnlimited": unlimited,
            "isActive": active, "populations": list(pops),
            "pricesByCurrency": {"EUR": 1999, "ILS": ils, "USD": 2499}}


GB = 1024 * 1024


def test_offers_and_promos_are_read_across_chunks():
    html = _page([_offer("US_20GB_30", 20 * GB, 30, 7999), _offer("US_2GB_7", 2 * GB, 7, 1499)],
                 {"US_20GB_30": {"type": "extraData", "value": 2 * GB, "isActive": True,
                                 "populations": ["public"], "offer": "US_20GB_30"}})
    offers, promos = g._gomoworld_offers_from_html(html)
    assert [o["id"] for o in offers] == ["US_20GB_30", "US_2GB_7"]
    assert "US_20GB_30" in promos


def test_plans_use_ils_price_and_include_the_promo_gb():
    offers = [_offer("US_20GB_30", 20 * GB, 30, 7999), _offer("US_2GB_7", 2 * GB, 7, 1499)]
    promos = {"US_20GB_30": {"type": "extraData", "value": 2 * GB, "isActive": True,
                             "populations": ["public"]}}
    plans = {p["days"]: p for p in g._gomoworld_plans_from_offers(offers, promos, "ארצות הברית")}
    big, small = plans[30], plans[7]
    assert big["data_gb"] == 22 and big["price"] == 79.99 and big["currency"] == "ILS"
    assert "22GB" in big["plan_name"] and "30" in big["plan_name"]
    assert big["extras"] == ["ארצות הברית", "כולל 2GB מתנה במבצע"]
    assert small["data_gb"] == 2 and small["price"] == 14.99
    assert small["extras"] == ["ארצות הברית"]


def test_unlimited_offer_keeps_the_daily_allowance_in_the_extras():
    plans = g._gomoworld_plans_from_offers(
        [_offer("FR_UNL_3GB_10", 3 * GB, 10, 7999, unlimited=True)], {}, "צרפת")
    assert len(plans) == 1
    p = plans[0]
    assert p["data_gb"] is None and p["days"] == 10 and p["price"] == 79.99
    assert "ללא הגבלה" in p["plan_name"]
    assert p["extras"] == ["צרפת", "מהירות מלאה ל-3GB ביום, אחר כך עד 1Mbps"]


def test_inactive_private_and_unpriced_offers_are_skipped():
    offers = [
        _offer("A", 5 * GB, 7, 2999, active=False),
        _offer("B", 5 * GB, 14, 2999, pops=("partner",)),
        {"id": "C", "volume": 5 * GB, "duration": 30 * 86400, "pricesByCurrency": {"EUR": 999}},
        _offer("D", 5 * GB, 30, 2999),
    ]
    promos = {"D": {"type": "extraData", "value": GB, "isActive": False, "populations": ["public"]}}
    plans = g._gomoworld_plans_from_offers(offers, promos, "יוון")
    assert [p["days"] for p in plans] == [30]
    assert plans[0]["data_gb"] == 5          # an inactive promo adds nothing


def test_page_without_offers_returns_none():
    assert g._gomoworld_offers_from_html("<html>no flight data</html>") == (None, None)


def test_scrape_reports_empty_and_failed_pages(monkeypatch, caplog):
    pages = {
        "Afghanistan": _page([_offer("AF_1GB_7", GB, 7, 1999)], {}),
        "Albania": "<html>redesigned again</html>",
    }

    def fake_fetch(url, timeout=25):
        slug = url.rsplit("/", 1)[-1]
        if slug in pages:
            return pages[slug]
        raise OSError("down")

    monkeypatch.setattr(g, "GOMOWORLD_SLUG_TO_HEBREW",
                        {"Afghanistan": "אפגניסטן", "Albania": "אלבניה", "Algeria": "אלג'יריה"})
    monkeypatch.setattr(scraper, "_esimo_fetch", fake_fetch)
    with caplog.at_level("WARNING"):
        plans = g.scrape_gomoworld_global()
    assert [p["extras"][0] for p in plans] == ["אפגניסטן"]
    text = caplog.text
    assert "no offers on 1 page(s)" in text and "Albania" in text
    assert "1 page(s) failed to load" in text and "Algeria" in text
