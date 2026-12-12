"""Identical reseller offers from several sources fold into one card
(db.merge_duplicate_reseller_offers), and pelephone_join names carry no price.

Rows are real ones from reseller_plans on 2026-12-01 (the Pelephone 400GB at
20 ₪ a line for 5+ lines came from four sources, one card each).
"""
import pelephone_join_scraper as pj
from db import merge_duplicate_reseller_offers, _reseller_min_lines


def _row(rid, name, price=20.0, gb=400.0, extras=(), minutes=None, sms=None,
         seen="2026-12-01", carrier="pelephone"):
    return {"reseller_id": rid, "carrier": carrier, "plan_name": name, "price": price,
            "data_gb": gb, "minutes": minutes, "sms": sms, "extras": list(extras),
            "source_url": f"https://example.com/{rid}", "seen_at": seen}


FB_400 = "400GB – 5 מנויים ומעלה – קמפיין פייסבוק"
BUNDLE_400 = '20 ₪ למנוי בהצטרפות 5 מנויים ומעלה (סה"כ 100 ₪)'


def _pelephone_400_sources():
    return [
        _row("fb_pelephone_promos", FB_400, minutes=3500, sms=3500, seen="2026-11-20",
             extras=[BUNDLE_400, 'מודעת פייסבוק של העמוד "פלאפון- מבצעים"',
                     "למצטרפים חדשים, הצטרפות דרך טופס לידים במודעה"]),
        _row("fb_simpel", FB_400,
             extras=[BUNDLE_400, "לאחר שנה: 69.9 ₪ לחודש למנוי",
                     'מודעת פייסבוק של העמוד "סימפל אתר השוואת מחירים"']),
        _row("fb_pelephone_join", FB_400, extras=[BUNDLE_400]),
        _row("pelephone_join", "400GB 4G – 5 מנויים ומעלה", minutes=3500, sms=3500,
             extras=["בצירוף 5+ מנויים"]),
    ]


def test_four_sources_of_one_offer_become_one_card():
    out = merge_duplicate_reseller_offers(_pelephone_400_sources())
    assert len(out) == 1
    card = out[0]
    # freshest, then most complete: the landing page (fresh + minutes/SMS)
    assert card["reseller_id"] == "pelephone_join"
    assert {a["reseller_id"] for a in card["also_listed"]} == {
        "fb_simpel", "fb_pelephone_join", "fb_pelephone_promos"}
    # the ended campaign's row (oldest seen_at) is listed last
    assert card["also_listed"][-1]["reseller_id"] == "fb_pelephone_promos"
    # facts from the other sources survive, per-source lines do not
    assert "לאחר שנה: 69.9 ₪ לחודש למנוי" in card["extras"]
    assert BUNDLE_400 in card["extras"]
    assert not any("מודעת פייסבוק של העמוד" in e or "טופס לידים" in e for e in card["extras"])


def test_merge_does_not_mutate_input_rows():
    rows = _pelephone_400_sources()
    merge_duplicate_reseller_offers(rows)
    assert all("also_listed" not in r for r in rows)
    assert rows[3]["extras"] == ["בצירוף 5+ מנויים"]


def test_only_the_primary_bundle_line_is_kept():
    primary = _row("rami_levy_landing", "4 ב-100", price=25.0, gb=300.0, minutes=4000,
                   extras=['25 ₪ לקו בהצטרפות 4 קווים (סה"כ 100 ₪)'])
    ad = _row("fb_rami_levy_branches", "300GB – 4 מנויים ומעלה – קמפיין פייסבוק",
              price=25.0, gb=300.0,
              extras=['25 ₪ למנוי בהצטרפות 4 מנויים ומעלה (סה"כ 100 ₪)', "דור 5"])
    [card] = merge_duplicate_reseller_offers([primary, ad])
    assert card["reseller_id"] == "rami_levy_landing"
    assert card["extras"] == ['25 ₪ לקו בהצטרפות 4 קווים (סה"כ 100 ₪)', "דור 5"]


def test_different_line_counts_stay_apart():
    rows = [_row("a", "300GB – 2 מנויים ומעלה – קמפיין פייסבוק", price=29.9, gb=300.0),
            _row("b", "300GB – קו בודד – קמפיין פייסבוק", price=29.9, gb=300.0),
            _row("c", "300GB 4G", price=29.9, gb=300.0)]           # lines not stated
    assert len(merge_duplicate_reseller_offers(rows)) == 3


def test_different_price_gb_or_carrier_stay_apart():
    rows = [_row("a", FB_400), _row("b", FB_400, price=21.0), _row("c", FB_400, gb=500.0),
            _row("d", FB_400, carrier="cellcom")]
    assert len(merge_duplicate_reseller_offers(rows)) == 4


def test_conflicting_generations_stay_apart():
    rows = [_row("a", "300GB 4G", price=29.9, gb=300.0),
            _row("b", "300GB 5G + eSIM", price=29.9, gb=300.0),
            _row("c", "300GB + eSIM – קמפיין פייסבוק", price=29.9, gb=300.0)]
    out = merge_duplicate_reseller_offers(rows)
    assert len(out) == 3
    assert not any(p.get("also_listed") for p in out)


def test_unknown_volume_is_never_merged():
    rows = [_row("a", "נפח גלישה לא צוין – קו בודד – קמפיין פייסבוק", price=34.9, gb=None),
            _row("b", "נפח גלישה לא צוין – קו בודד – קמפיין פייסבוק", price=34.9, gb=None)]
    assert len(merge_duplicate_reseller_offers(rows)) == 2


def test_min_lines_reading():
    assert _reseller_min_lines({"plan_name": FB_400}) == 5
    assert _reseller_min_lines({"plan_name": "300GB – קו בודד – קמפיין פייסבוק"}) == 1
    assert _reseller_min_lines({"plan_name": "500GB 5G Together ב-33 ₪ (3+ קווים)"}) == 3
    assert _reseller_min_lines({"plan_name": "400GB 4G – רב-קווי"}) == "multi"
    assert _reseller_min_lines({"plan_name": "5G 1000GB", "extras": ["בצירוף 4+ מנויים"]}) == 4
    assert _reseller_min_lines({"plan_name": "300GB 4G", "extras": ["3000 דקות ו-SMS"]}) is None


# pelephone-join.co.il as _strip_html leaves it (2026-12-01): 5 plan blocks,
# two 5G Max 3000GB tiers that differ only by price / "מחיר קבוע".
_PJ_HTML = (
    "4G 400GB 3500 דק' שיחה ו- SMS רק ב- 20 ₪ 5 מנויים ומעלה להצטרפות "
    "5G 1000GB eSIM גלישה חופשית באפליקציות רק ב- 25 ₪ 5000 דק' שיחה ו- SMS 4 מנויים ומעלה להצטרפות "
    "MAX 2000GB תיעדוף eSIM רק ב- 49.9 ₪ 5000 דק' שיחה ו- SMS להצטרפות "
    "MAX 3000GB תיעדוף eSIM רק ב- 59.9 ₪ 5000 דק' שיחה ו- SMS להצטרפות "
    "MAX 3000GB תיעדוף מחיר קבוע רק ב- 129 ₪ 5000 דק' שיחה ו- SMS להצטרפות "
)


def test_pelephone_join_names_carry_no_price():
    names = {p["price"]: p["plan_name"] for p in pj.parse_plans(_PJ_HTML)}
    assert names == {
        20.0: "400GB 4G – 5 מנויים ומעלה",
        25.0: "1000GB 5G – 4 מנויים ומעלה",
        49.9: "2000GB 5G Max",
        59.9: "3000GB 5G Max",
        129.0: "3000GB 5G Max – מחיר קבוע",
    }


def test_pelephone_join_colliding_names_get_the_price():
    html = ("MAX 3000GB eSIM רק ב- 59.9 ₪ להצטרפות "
            "MAX 3000GB eSIM רק ב- 69 ₪ להצטרפות ")
    names = sorted(p["plan_name"] for p in pj.parse_plans(html))
    assert names == ["3000GB 5G Max – ב-59.9 ₪", "3000GB 5G Max – ב-69 ₪"]


def test_bundle_word_name_uses_the_line_count_in_the_extras():
    # 2026-12-12: rami_levy_landing "טריפל 3 ב-80" and the FB ad's
    # "600GB - 3 מנויים ומעלה" are one offer; the bundle word used to make the
    # landing row "multi" and the two cards stayed apart.
    landing = {"reseller_id": "rami_levy_landing", "carrier": "rami_levy",
               "plan_name": "טריפל 3 ב-80", "price": 26.67, "data_gb": 600.0,
               "minutes": 5000, "sms": 5000, "seen_at": "2026-12-12",
               "extras": ['26.67 ₪ לקו בהצטרפות 3 קווים (סה"כ 80 ₪)']}
    fb = {"reseller_id": "fb_rami_levy_branches", "carrier": "rami_levy",
          "plan_name": "600GB – 3 מנויים ומעלה – קמפיין פייסבוק", "price": 26.67,
          "data_gb": 600.0, "minutes": 5000, "sms": 5000, "seen_at": "2026-12-12",
          "extras": ['26.67 ₪ למנוי בהצטרפות 3 מנויים ומעלה (סה"כ 80 ₪)', "דור 5"]}
    assert _reseller_min_lines(landing) == 3
    assert len(merge_duplicate_reseller_offers([landing, fb])) == 1
    # a bundle word with no count anywhere is still "multi"
    assert _reseller_min_lines({"plan_name": "חבילת משפחת", "extras": []}) == "multi"
