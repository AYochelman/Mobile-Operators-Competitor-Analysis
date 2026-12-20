"""Simzol after its move to WooCommerce (~2026-12-14): products from the Store API,
prices from each page's `table.szg-t` tables or WooCommerce variation data."""
import html
import json

import scraper  # noqa: F401  (loads the monolith before the provider module)
from scrapers import simzol as s

PAGE_DE = """
<div class="szg"><table class="szg-t"><caption>מחירי eSIM לגרמניה</caption>
<thead><tr><th scope="col">חבילה</th><th scope="col">תוקף</th><th scope="col">מחיר</th></tr></thead>
<tbody><tr><th scope="row">1GB</th><td>7 ימים</td><td><b>19 ₪</b></td><td>19 ₪</td></tr>
<tr><th scope="row">50GB</th><td>30 ימים</td><td><b>179 ₪</b></td><td>3.6 ₪</td></tr></tbody></table>
<table class="szg-t"><caption>ללא הגבלה</caption><thead><tr><th>חבילה</th><th>תוקף</th><th>מחיר</th></tr></thead>
<tbody><tr><th scope="row">ללא הגבלה</th><td>3 ימים</td><td><b>49 ₪</b></td><td>16.3 ₪</td></tr></tbody></table>
<p class="szg-n">בחבילת ״ללא הגבלה״ ליעד הזה יש בכל 24 שעות 2GB במהירות מלאה. אחריהם ממשיכים
לגלוש בלי הגבלה במהירות של 2Mbps, שמספיקה לוואטסאפ.</p></div>
"""


def _variations_page(rows, extra_text=""):
    data = [{"attributes": {"attribute_" + k: v for k, v in attrs.items()},
             "display_price": price, "is_in_stock": True, "is_purchasable": True}
            for attrs, price in rows]
    return ('<form class="variations_form" data-product_variations="%s"></form><p>%s</p>'
            % (html.escape(json.dumps(data)), extra_text))


def _product(name, slug, dest=None, price="19", cats=()):
    sd = '<div class="sz-hero" data-iso="xx" data-name="%s"></div>' % dest if dest else "<p></p>"
    return {"name": name, "slug": slug, "permalink": "https://simzol.co.il/p/%s/" % slug,
            "short_description": sd, "prices": {"price": price, "currency_code": "ILS"},
            "categories": [{"name": c} for c in cats]}


def test_price_tables_give_gb_and_unlimited_tiers():
    assert list(s._simzol_tiers(PAGE_DE)) == [(1.0, 7, 19.0), (50.0, 30, 179.0), (None, 3, 49.0)]
    assert s._simzol_unlimited_note(PAGE_DE) == "מהירות מלאה ל-2GB ביום, אחר כך 2Mbps"


def test_full_scrape(monkeypatch, caplog):
    products = [
        _product("eSIM לגרמניה", "esim-germany", "גרמניה"),
        _product("eSIM לארה״ב", "esim-usa", "ארה״ב"),
        _product("פלטינום VIP — עולמי", "platinum-world"),
        _product("סים אירופה", "europe-sim"),
        _product("10 ימים ארה״ב ללא הגבלה — eSIM", "us-10", price="59"),
        _product("דקות שיחה לישראל — אירופה", "minutes", cats=("שיחות לישראל",)),
        _product("סים לקפריסין", "cy-sim"),
        _product("מוצר חדש לגמרי", "brand-new"),
    ]
    pages = {
        "esim-germany": PAGE_DE,
        "esim-usa": PAGE_DE.replace("גרמניה", "ארה״ב"),
        "platinum-world": _variations_page([
            ({"סוג-סים": "סים פיזי", "ימים": "3"}, 145),
            ({"סוג-סים": "eSIM", "ימים": "3"}, 145),
        ]),
        "europe-sim": _variations_page([({"סוג-סים": "eSIM", "נפח": "6GB"}, 69)],
                                       "כל החבילות למשך 30 יום"),
        "brand-new": "<html>no table</html>",
    }

    def fake_fetch(url, timeout=25):
        if "wc/store" in url:
            return json.dumps(products if "page=1" in url else [])
        slug = url.rstrip("/").rsplit("/", 1)[-1]
        if slug in pages:
            return pages[slug]
        raise AssertionError("unexpected fetch " + url)   # add-ons are never fetched

    monkeypatch.setattr(scraper, "_esimo_fetch", fake_fetch)
    with caplog.at_level("WARNING"):
        plans = {p["plan_name"].replace("\u200f", ""): p for p in s.scrape_simzol_global()}

    de = plans["גרמניה – 50GB – 30 ימים"]
    assert de["price"] == 179.0 and de["data_gb"] == 50 and de["extras"] == ["גרמניה"]
    unl = plans["גרמניה – ללא הגבלה – 3 ימים"]
    assert unl["data_gb"] is None and unl["extras"] == ["גרמניה", "מהירות מלאה ל-2GB ביום, אחר כך 2Mbps"]
    assert plans["ארצות הברית – 1GB – 7 ימים"]["extras"][0] == "ארצות הברית"
    assert plans["ארצות הברית – ללא הגבלה – 10 ימים"]["price"] == 59.0

    phys = plans["גלובלי פלטינום – ללא הגבלה – 3 ימים – סים פיזי"]
    assert phys["esim"] is False and phys["extras"][0] == "גלובלי" and phys["extras"][-1] == "סים פיזי"
    assert plans["גלובלי פלטינום – ללא הגבלה – 3 ימים"]["esim"] is True

    eu = plans["סים אירופה – 6GB – 30 ימים"]
    assert eu["price"] == 69.0 and eu["extras"][0] == "אירופה"

    assert not any("קפריסין" in n for n in plans)
    assert "מוצר חדש לגמרי" in caplog.text
