"""Offline tests for the Pelephone and Neptucom domestic parsers (2026-12-21 fixes).

Pelephone: two cards share the headline "תיעדוף בגלישה במצבי עומס" (2000GB at 59.90
with roaming, 2000GB at 54.90 without - the latter behind the page's "show more"), so
naming by headline made one overwrite the other; a card with no headline was dropped.
Names now come from each card's more-info <h1>. Neptucom: a static list from April 2026 replaced by a page parser.
"""
import scraper  # noqa: F401  (loads the monolith first, it imports the provider modules)
from scrapers import neptucom as nep
from scrapers import pelephone as pele


def _card(**kw):
    base = {"superlative": None, "gb": "400 GB", "price": "39.90", "inc": [],
            "free_apps": None, "title": None, "info": None, "pdf": None}
    base.update(kw)
    return base


def test_pelephone_same_headline_cards_both_kept_with_official_names():
    cards = [
        _card(superlative="תיעדוף בגלישה במצבי עומס", gb="2000 GB", price="59.90",
              title="5G Max 2000GB NEXT Plus",
              inc=[["5000 דקות ו- SMS"], ['חו"ל כלול', '3GB גלישה בחו"ל', "40 דקות ו SMS"],
                   ["מחיר קבוע ל-3 שנים"]],
              free_apps="גלישה חופשית באפליקציות נבחרות", pdf="https://x/a.pdf"),
        _card(gb="400 GB", price="39.90", title="400GB Next",
              inc=[["3500 דקות ו- SMS"], ["100 ₪ הנחה חד פעמית", 'ברכישת חבילת חו"ל']]),
        _card(superlative="תיעדוף בגלישה במצבי עומס", gb="2000 GB", price="54.90",
              title="5G Max 2000GB NEXT", inc=[["5000 דקות ו- SMS"], ["מחיר קבוע ל-3 שנים"]]),
    ]
    plans = pele._build_pelephone_plans(cards)
    assert [(p["plan_name"], p["price"], p["data_gb"]) for p in plans] == [
        ("5G Max 2000GB NEXT Plus", 59.9, 2000), ("400GB Next", 39.9, 400),
        ("5G Max 2000GB NEXT", 54.9, 2000)]
    big, small, no_roaming = plans
    assert not any('חו"ל כלול' in e for e in no_roaming["extras"])
    assert big["minutes"] == 5000  # domestic minutes, never the roaming 40
    assert 'חו"ל כלול: 3GB גלישה בחו"ל, 40 דקות ו SMS' in big["extras"]
    assert big["extras"][-1] == "גלישה חופשית באפליקציות נבחרות"
    assert big["url"] == "https://x/a.pdf"
    assert small["minutes"] == 3500
    assert '100 ₪ הנחה חד פעמית ברכישת חבילת חו"ל' in small["extras"]


def test_pelephone_name_fallbacks_and_duplicates():
    info = (" קפיצה לאיזור התפריטקפיצה לאזור האישי img.x { display:inline; } "
            "1000GB 5G NEXT Plus עיקרי התוכנית גלישה בישראל")
    assert pele._pele_title_from_info(info) == "1000GB 5G NEXT Plus"
    assert pele._pele_clean_title("עיקרי התוכנית") is None
    plans = pele._build_pelephone_plans([
        _card(gb="1000 GB", price="49.90", info=info),
        _card(gb="300 GB", price="29.90", superlative="חבילת דור 5"),
        _card(gb="250 GB", price="25.00"),
        _card(gb="1000 GB", price="44.90", info=info),  # same name again -> first wins
    ])
    assert [(p["plan_name"], p["price"]) for p in plans] == [
        ("1000GB 5G NEXT Plus", 49.9), ("חבילת דור 5", 29.9), ("250GB", 25.0)]


_NEP_CARD = """<div data-elementor-type="loop-item" class="x">
<div class="wave_header" style="a" data-availability="{avail}"><span>{a}</span><span>Wave</span></div>
<div class="elementor-heading-title">tagline</div>
<div style="padding:10px"><div>בארץ:</div><div><img src="d.jpg"/> {gb}GB בחודש בישראל
</div><div><img/> 3,000 דקות שיחה בחודש בישראל
</div><div><img/> 3,000 הודעות SMS בחודש בישראל
</div><div>בחו&quot;ל:</div><div><img/> 15GB לשנה
</div><div><img/> 50 דקות שיחה נכנסת/יוצאת בחודש</div><a href="#">לתנאי התוכנית</a>
<div><img/> תמיכה ב VOLTE  ו WIFI-CALLING בארץ</div><div><img/> דמי הצטרפות 29.90 ש”ח </div></div>
<div class="elementor-heading-title elementor-size-default">{price}</div>
<div class="elementor-heading-title">₪<span>לחודש</span></div></div>"""


def test_neptucom_parses_cards_dedupes_and_skips_unavailable():
    page = "<html>" + "".join([
        _NEP_CARD.format(avail="available", a="Breeze", gb=75, price=39),
        _NEP_CARD.format(avail="available", a="Surf", gb=100, price=59),
        _NEP_CARD.format(avail="available", a="Breeze", gb=75, price=39),  # mobile copy
        _NEP_CARD.format(avail="soldout", a="Old", gb=50, price=19),
    ]) + "</html>"
    plans = nep._parse_neptucom_html(page)
    assert [(p["plan_name"], p["price"], p["data_gb"], p["minutes"]) for p in plans] == [
        ("BreezeWave", 39.0, 75, 3000), ("SurfWave", 59.0, 100, 3000)]
    ex = plans[0]["extras"]
    assert 'בחו"ל: 15GB לשנה' in ex
    assert "דמי הצטרפות: 29.90 ₪" in ex
    assert "VoLTE ו-WiFi Calling" in ex
    assert ex[-1] == 'חו"ל כלול'


def test_neptucom_terms_url_offline_keeps_pdf_pattern():
    assert nep._neptucom_terms_url("BreezeWave", {"offline": True}).endswith("pdfn327/BreezeWave.pdf")
