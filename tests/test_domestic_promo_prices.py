"""Intro prices on the domestic rate cards (2026-12-21, operator's decision).

price = the regular monthly price; an intro offer goes to promo_price + promo_months
(Golan's model). Real card copy from cellcom.co.il, partner.co.il and we-com.co.il
as read on 2026-12-21.
"""
import scraper  # noqa: F401  (loads the monolith first, it imports the provider modules)
from scrapers import cellcom, partner, promo_terms, wecom


def test_promo_terms_periods_and_after_prices():
    assert promo_terms.promo_months(" לחודשיים הראשונים") == 2
    assert promo_terms.promo_months("לשנה הראשונה") == 12
    assert promo_terms.promo_months("למנוי למשך 3 חודשים") == 3
    assert promo_terms.promo_months("בחודש הראשון") == 1
    assert promo_terms.promo_months("למנוי") is None
    assert promo_terms.after_price("ולאחר מכן 59.9 ₪ לחודש") == 59.9
    assert promo_terms.after_price('מהחודש השלישי 35 ש"ח לחודש') == 35.0
    assert promo_terms.after_price("49.9 לחודש למנוי מהחודש ה-4") == 49.9
    # the month's own digit is never a price
    assert promo_terms.after_price("תנאי מהחודש ה-4\nלהצטרפות") is None
    plan = {"price": 40.0}
    assert not promo_terms.apply_promo(plan, 40.0, 2, 35.0)  # "regular" below the intro
    assert plan == {"price": 40.0}


def _pkg(title, price, period="", router=""):
    return {"title": {"value": title}, "price": {"value": price},
            "textBeforPriceRowTwo": {"value": period}, "routerText": {"value": router}}


def test_cellcom_cms_promos_and_apply():
    cms = {"mainContentArea": {"expandedValue": [{"tabs": {"expandedValue": [{"salePackages": {"expandedValue": [
        _pkg("<p>5G <br />800GB</p>", "39.9", " לחודשיים הראשונים", "ולאחר מכן 59.9 ₪ לחודש"),
        _pkg("<p>4G <br />400GB</p>", "39.9", "לשנה הראשונה", "ולאחר מכן 59.90 ₪ לחודש"),
        _pkg("<p>5G Pro <br />1000GB</p>", "59.9"),
    ]}}]}}]}}
    promos = cellcom._cellcom_extract_promos(cms)
    assert set(promos) == {"5G", "4G"}
    p5 = {"plan_name": "5G", "price": 39.9, "extras": []}
    cellcom._cellcom_apply_promo(p5, *promos["5G"])
    assert (p5["price"], p5["promo_price"], p5["promo_months"]) == (59.9, 39.9, 2)
    p4 = {"plan_name": "4G", "price": 39.9, "extras": []}
    cellcom._cellcom_apply_promo(p4, *promos["4G"])
    assert (p4["price"], p4["promo_price"], p4["promo_months"]) == (59.9, 39.9, 12)
    # period with no regular price: keep the card price, say so in the extras
    px = {"plan_name": "X", "price": 39.9, "extras": ["a"]}
    cellcom._cellcom_apply_promo(px, "לחודשיים הראשונים", "")
    assert px["price"] == 39.9 and "promo_price" not in px
    assert px["extras"] == ["a", "המחיר לחודשיים הראשונים"]


def test_partner_multi_line_and_intro():
    prince = {"plan_name": "Partner Prince", "price": 34.9, "extras": ["3,500 דקות ו-3,500 הודעות SMS"]}
    partner._partner_price_terms(
        prince, "400\nGB\n34.9 ₪ לחודש\nלמנוי בצרוף 2 מנויים ומעלה",
        "Partner Prince\n400\nGB\n34.9 ₪ לחודש\nלמנוי בצרוף 2 מנויים ומעלה\n\nמנוי יחיד 39.9 ₪ לחודש\n")
    assert prince["price"] == 39.9 and "promo_price" not in prince
    assert prince["extras"][0] == "34.9 ₪ למנוי בצירוף 2 מנויים ומעלה"

    queen = {"plan_name": "Partner Queen 5G", "price": 39.9, "extras": []}
    partner._partner_price_terms(
        queen, "500\nGB\n39.9 ₪ לחודש\nלמנוי למשך 3 חודשים",
        "Partner Queen 5G\n39.9 ₪ לחודש\nלמנוי למשך 3 חודשים\n\n49.9 לחודש למנוי מהחודש ה-4\n")
    assert (queen["price"], queen["promo_price"], queen["promo_months"]) == (49.9, 39.9, 3)

    king = {"plan_name": "Partner King 5G", "price": 59.9, "extras": []}
    partner._partner_price_terms(king, "800\nGB\n59.9 ₪ לחודש\nלמנוי", "...")
    assert king == {"plan_name": "Partner King 5G", "price": 59.9, "extras": []}


def test_wecom_intro_price():
    basic = {"plan_name": "חבילה בסיסית", "price": 32, "extras": []}
    wecom._wecom_apply_promo(basic, ["חבילה בסיסית", "32", "₪", "לחודש, בחודשיים הראשונים",
                                     'מהחודש השלישי 35 ש"ח לחודש'])
    assert (basic["price"], basic["promo_price"], basic["promo_months"]) == (35.0, 32.0, 2)
    family = {"plan_name": "חבילה משפחתית", "price": 32, "extras": []}
    wecom._wecom_apply_promo(family, ["32", "₪", "לחודש", "מחיר לקו בודד, בהצטרפות של 2 קווים ומעלה בתוכנית זו"])
    assert family == {"plan_name": "חבילה משפחתית", "price": 32, "extras": []}
