"""Offline tests for fb_ads_scraper's ad-copy parser.

The ad texts below are copied from the live Meta Ad Library (2026-11-10), so a
regression in the regexes shows up here without a browser or the internet.
"""
import fb_ads_scraper as f

ADV = {a["reseller_id"]: a for a in f.ADVERTISERS}

SIMPEL_1000 = """ממומן
משפחה שרוצה לעבור לדור 5? עכשיו זה הזמן 🚀
4 מנויים במסלול דור 5 של פלאפון ב-100 ₪ לחודש בסך הכול, כלומר 25 ₪ לכל מנוי, עם 1000GB גלישה בדור 5 לכל מנוי.
המחיר קבוע ל-12 חודשים. אחר כך 69.90 ₪ לחודש לכל מנוי.
למצטרפים חדשים, במכשיר תומך ובאזור עם כיסוי דור 5. המבצע בתוקף עד 15.11 בלבד.
FB.ME
4 מנויים בדור 5 ב-100 ₪ לחודש
הרשמה"""

SIMPEL_400 = """ממומן
משפחה עם כמה קווים? זה המבצע שחיכיתם לו
5 מנויים בפלאפון ב-100 ₪ לחודש בסך הכול, כלומר 20 ₪ לכל מנוי, עם 400GB גלישה לכל מנוי.
המחיר קבוע ל-12 חודשים. אחר כך 69.90 ₪ לחודש לכל מנוי.
FB.ME
5 מנויים ב-100 ₪ לחודש
הרשמה"""

SIMPEL_JOB = """ממומן
📞 דרושים/ות אנשי מכירות טלפוניים למוקד בבאר שבע
Apply Now"""

PELEPHONE_PROMOS = """ממומן
מבצע מיוחד בפלאפון!
5 קווים ב־100 ₪ לחודש בלבד.
✅ 400 גיגה גלישה לכל קו
✅ 3,500 דקות שיחה
✅ 3,500 הודעות SMS
**למצטרפים חדשים בלבד.**
FB.ME
5 קווים ב־100 ₪ בלבד
לפרטים"""

RAMI_PAIR = """ממומן
רמי לוי תקשורת יצאו במבצע מטורף לזמן מוגבל!
שני קווי סלולר ב־55 ₪ לחודש!
לכל קו מגיע בחבילה:
✅ 5,000 דקות שיחה ו-5,000 הודעות SMS.
✅ 400 גי'גה גלישה
וכל זה למשך 3 שנים!
מי שמגיע לסניף עם המודעה מקבל חודש מתנה לכל קו!
הרשמה"""

RAMI_TRIPLE = """ממומן
ברמי לוי תקשורת חוסכים לכם יותר -
☑️ 5G
☑️ 600GB גלישה
☑️ 5,000 דקות שיחה
3 קווים  רק ב-80₪ לחודש! 🤯
Sign Up"""

RAMI_FOUR = """ממומן
ארבעה קווים. מחיר אחד!
4 קווי סלולר ב־100 ₪ לחודש, ל־24 החודשים הראשונים.
בצירוף 4 קווים למסלול זה בלבד.
בכל קו: עד 300GB גלישה, 4,000 דקות שיחה ו־4,000 SMS.
מחיר החבילה לקו הינו 32.90 ₪ לחודש | ההטבה מקנה 24 חודשים ראשונים במחיר 27.90 ₪ לקו לחודש | מחיר ההטבה ל 4 מנויים יעמוד על 100 ₪ לחודש | דמי חיבור חד פעמי 49.90 לכל קו
מידע נוסף"""

# The pre-existing copy formats must keep parsing the same way.
TIER_DISCLOSURE = """מבצע 5G
400GB גלישה בדור 5
1-4 מנויים: 29.90 ₪
5 מנויים ומעלה: 20 ₪
לאחר שנה: 69.90 ₪"""


def _one(text):
    offers = f.parse_offers(text)
    assert len(offers) == 1, offers
    return offers[0]


def test_bundle_with_words_between_count_and_price():
    o = _one(SIMPEL_1000)
    assert (o["data_gb"], o["min_lines"], o["price"], o["total"]) == (1000, 4, 25.0, 100.0)
    assert o["after_price"] == 69.9 and o["months"] == 12 and o["gen5"]


def test_lines_word_and_hebrew_gb_unit():
    o = _one(PELEPHONE_PROMOS)
    assert (o["data_gb"], o["min_lines"], o["price"], o["minutes"]) == (400, 5, 20.0, 3500)


def test_number_word_lines_and_apostrophe_gb():
    o = _one(RAMI_PAIR)
    assert (o["data_gb"], o["min_lines"], o["price"], o["total"]) == (400, 2, 27.5, 55.0)
    assert o["months"] == 36 and o["minutes"] == 5000
    assert o["perks"] == ["חודש מתנה לכל קו למגיעים לסניף עם המודעה"]


def test_rak_between_lines_and_price_and_rounded_total():
    o = _one(RAMI_TRIPLE)
    assert (o["data_gb"], o["min_lines"], o["price"], o["total"]) == (600, 3, 26.67, 80.0)
    p = f._to_plan(ADV["fb_rami_levy_branches"], dict(o, carrier="rami_levy"), "u")
    assert 'סה"כ 80 ₪' in p["extras"][0]          # not 80.01 from 26.67 * 3


def test_construct_form_lines_list_price_and_connection_fee():
    o = _one(RAMI_FOUR)
    assert (o["data_gb"], o["min_lines"], o["price"]) == (300, 4, 25.0)
    assert o["months"] == 24 and o["after_price"] == 32.9
    p = f._to_plan(ADV["fb_rami_levy_branches"], dict(o, carrier="rami_levy"), "u")
    assert "לאחר 2 שנים: 32.9 ₪ לחודש למנוי" in p["extras"]
    assert "דמי חיבור חד-פעמיים 49.9 ₪ לקו" in p["extras"]


def test_tier_disclosure_unchanged():
    offers = {o["min_lines"]: o for o in f.parse_offers(TIER_DISCLOSURE)}
    assert offers[1]["price"] == 29.9 and offers[1]["max_lines"] == 4
    assert offers[5]["price"] == 20.0
    p = f._to_plan(ADV["fb_pelephone_deals"], dict(offers[5], carrier="pelephone"), "u")
    assert p["plan_name"] == "400GB – 5 מנויים ומעלה – קמפיין פייסבוק"
    assert "לאחר שנה: 69.9 ₪ לחודש למנוי" in p["extras"]


def test_per_line_price_is_not_divided():
    o = _one("700GB גלישה\n5 מנויים ב-20 ₪ למנוי")
    assert (o["min_lines"], o["price"], o["total"]) == (5, 20.0, None)


def test_detect_carrier():
    assert f.detect_carrier(SIMPEL_1000) == "pelephone"
    assert f.detect_carrier(RAMI_PAIR) == "rami_levy"
    assert f.detect_carrier("עוברים מסלקום לפלאפון 400GB") is None   # ambiguous
    assert f.detect_carrier("5 מנויים ב-100 ₪ 400GB") is None


def _body(page_name, *ads):
    return "".join(f"\nפעילה\n{page_name}\n{ad}" for ad in ads)


def test_simpel_end_to_end_skips_non_offer_ads():
    adv = ADV["fb_simpel"]
    plans = f.plans_from_body(adv, _body(adv["page_name"], SIMPEL_1000, SIMPEL_JOB, SIMPEL_400), "u")
    got = sorted((p["carrier"], p["plan_name"], p["price"]) for p in plans)
    assert got == [
        ("pelephone", "1000GB – 4 מנויים ומעלה – קמפיין פייסבוק", 25.0),
        ("pelephone", "400GB – 5 מנויים ומעלה – קמפיין פייסבוק", 20.0),
    ]
    assert all(p["reseller_id"] == "fb_simpel" for p in plans)


def test_rami_levy_branches_end_to_end():
    adv = ADV["fb_rami_levy_branches"]
    plans = f.plans_from_body(adv, _body(adv["page_name"], RAMI_PAIR, RAMI_TRIPLE, RAMI_PAIR, RAMI_FOUR), "u")
    assert sorted((p["data_gb"], p["price"]) for p in plans) == [(300.0, 25.0), (400.0, 27.5), (600.0, 26.67)]
    assert {p["carrier"] for p in plans} == {"rami_levy"}


def test_new_ids_are_registered_everywhere():
    import db
    import notifier
    for rid in ("fb_pelephone_promos", "fb_simpel", "fb_rami_levy_branches"):
        assert rid in ADV
        assert rid in db.AUTO_SCRAPED_RESELLER_IDS
        assert rid in notifier.RESELLER_NAMES
    assert "fb_rami_levy_branches" in db.ALWAYS_SHOW_RESELLER_IDS
    assert "fb_simpel" not in db.ALWAYS_SHOW_RESELLER_IDS


# ── advertisers added 2026-11-14 (real ad copy from the Ad Library) ─────────
SMARTCUT_WECOM = """ממומן
🍂📱 מבצע נובמבר של WeCom הגיע — ואסור לכם לפספס!
✅ 10,000GB
✅ החל מ־25 ₪ לחודש בלבד!
✅ 3,000 דקות שיחה
✅ 3,000 SMS
SmartCut הוא אתר השוואת מחירים עצמאי ואינו ספק שירות."""
SMARTCUT_TV = """ממומן
✅ Netflix Standard
✅ אפשרות לאינטרנט עד 1,000Mb
💥 החל מ-49 ₪ לחודש!"""
HOT_PAIR = """ממומן
📱 2 קווי סלולר ב-55 ₪ לחודש
💰 27.5 ₪ לחודש לכל קו
ללקוחות חדשים בלבד. 2 קווים ב-55 ₪ לחודש בסך הכול (27.50 ₪ לחודש לקו). השירות מסופק ע"י HOT mobile."""
GOLAN_FOUR = """ממומן
הכי משתלם בגולן טלקום!
חבילת 4 קווים, 250GB לכל קו, רק ב-130 ₪ לחודש."""
GOLAN_THREE = """ממומן
3 קווים עם 500GB לכל קו רק ב-99 ₪ בחודש."""
GOLAN_SINGLE = "ממומן\nמבצע קיץ בגולן טלקום! מצטרפים עכשיו ונהנים מחבילת סלולר רק ב-29.90 ₪ לחודש עם 350GB גלישה."
GOLAN_ROAMING = "ממומן\nחבילה אחת עם 6GB ועד 100 דקות שיחה, ועוד חבילה עם 4GB.\nחבילת חו\"ל ב- 49₪ בלבד"
GOLANPK_750 = """ממומן
‏🔹 750 GB גלישה מהירה ברשת ה-5G
‏🔹 5000 דקות שיחה
‏הכול ב-39 ₪ לחודש — ‏לתקופה בלתי קצובה! ✅
‏רק 39 ₪ לחודש — ‏לתקופה בלתי קצובה!"""
GOLANPK_750_B = "ממומן\n750GB ברשת 5G של גולן טלקום, ב־39 ₪ לחודש לכל קו."
GOLANPK_PAIR = "ממומן\nשני קווים ב־60 ₪ בחבילת 4G של גולן טלקום, על גבי רשת סלקום."


def _rows(rid, *ads):
    adv = ADV[rid]
    plans = f.plans_from_body(adv, _body(adv["page_name"], *ads), "u")
    return sorted(((p["carrier"], p["plan_name"], p["price"], p["data_gb"]) for p in plans),
                  key=lambda r: r[1])


def test_smartcut_wecom_from_price_and_comma_gb():
    assert _rows("fb_smartcut", SMARTCUT_TV, SMARTCUT_WECOM) == [
        ("wecom", "10000GB – קו בודד – קמפיין פייסבוק", 25.0, 10000.0)]
    adv = ADV["fb_smartcut"]
    p = f.plans_from_body(adv, _body(adv["page_name"], SMARTCUT_WECOM), "u")[0]
    assert any("החל מ-" in e for e in p["extras"])
    assert p["minutes"] == 3000


def test_hot_pair_without_gb():
    assert _rows("fb_hot_deals", HOT_PAIR) == [
        ("hotmobile", "נפח גלישה לא צוין – 2 מנויים ומעלה – קמפיין פייסבוק", 27.5, None)]
    assert f.parse_offers(HOT_PAIR) == []          # GB-less stays opt-in


def test_golan_official_bundle_total_is_not_a_single_line_price():
    assert _rows("fb_golan", GOLAN_FOUR, GOLAN_THREE, GOLAN_SINGLE, GOLAN_ROAMING) == [
        ("golan", "250GB – 4 מנויים ומעלה – קמפיין פייסבוק", 32.5, 250.0),
        ("golan", "350GB – קו בודד – קמפיין פייסבוק", 29.9, 350.0),
        ("golan", "500GB – 3 מנויים ומעלה – קמפיין פייסבוק", 33.0, 500.0),
    ]


def test_golan_packages_page():
    assert _rows("fb_golan_packages", GOLANPK_750, GOLANPK_750_B, GOLANPK_PAIR) == [
        ("golan", "750GB – קו בודד – קמפיין פייסבוק", 39.0, 750.0),
        ("golan", "נפח גלישה לא צוין – 2 מנויים ומעלה – קמפיין פייסבוק", 30.0, None),
    ]
    assert f.parse_offers(GOLANPK_750_B)[0]["price"] == 39.0
    # the two Golan pages share one search, so the advertiser line must separate them
    body = _body("Golan חבילות", GOLANPK_750) + _body("גולן טלקום Golan Telecom", GOLAN_FOUR)
    assert len(f.plans_from_body(ADV["fb_golan"], body, "u")) == 1


def test_2026_11_14_ids_are_registered_everywhere():
    import db
    import notifier
    for rid in ("fb_smartcut", "fb_hot_deals", "fb_golan", "fb_golan_packages"):
        assert rid in ADV
        assert rid in db.AUTO_SCRAPED_RESELLER_IDS
        assert rid in notifier.RESELLER_NAMES
        assert rid not in db.ALWAYS_SHOW_RESELLER_IDS   # must beat the carrier's rate card


# --- added 2026-11-20: ad copy from the live Ad Library that day ---
CELLCOM_FROM = """ממומן
משלמים יותר מדי על הסלולר?📱
הכירו את חבילות הסלולר של סלקום עם נפחי גלישה גדולים במיוחד ומחירים שכדאי להכיר.
חבילות החל מ-₪34.90 לחודש ומגוון אפשרויות לבחירה בהתאם לצרכים שלכם.
HTTPS://SALE.CELLCOM.CO.IL/
לקבלת הצעה"""
CELLCOM_FAMILY = """ממומן
אבא, כמה קווי סלולר אתם משלמים בבית בכל חודש?
הכירו את מגוון חבילות הסלולר של סלקום, החל מ־₪34.90 לחודש למנוי.
חבילות סלולר מ-₪34.90 לחודש >>"""

NEPTUCOM_SWELL = """ממומן
כריסמס באירופה? חופשת סקי? אל תחכו לטיסה כדי להתחיל לצבור גלישה. ✈️
מתניידים למסלול SwellWave של נפטוקום — קו סלולרי ישראלי ב־49 ₪ לחודש, עם גלישה ושיחות בחו״ל כלולות במחיר המנוי.
בכל חודש נוספים 5GB לגלישה בחו״ל. לא ניצלתם אותם? הם מצטברים לחופשה הבאה, עד 60GB בשנת מנוי.
וגם 100 דקות שיחה בחו״ל בכל חודש, עם המספר הישראלי שלכם.
🎁 מבצע למצטרפים אונליין: 5GB גלישה נוספים בחו"ל במתנה!
NEPTUCOM.COM
קו ישראלי עם חו״ל כלול, גם גלישה וגם שיחות ב־49 ₪ לחודש."""
NEPTUCOM_NO_PRICE = """ממומן
למה לשלם מאות שקלים לחברות הסלולר על חבילות חו"ל בכל פעם מחדש?
🎁 מבצע למצטרפים אונליין: 5GB גלישה נוספים בחו"ל במתנה!
משלמים מעל 200 ₪ בשנה על חבילות חו״ל?"""

DEALLINK_300 = """ממומן
🔥📱 לא תאמינו כמה זה משתלם!
עוברים לפלאפון ומקבלים חבילה ענקית במחיר קטן:
✅ 300GB גלישה מהירה
✅ מושלם לכל המשפחה – כמה קווים, מחיר אחד

💰 רק 29.90 ₪ לחודש לקו (ברכישת 2 קווים ויותר)
📲 קו בודד? רק 33 ₪ לחודש
FB.ME"""
DEALLINK_5G = """ממומן
🚀📱 עוברים לרשת ה-5G הטובה בישראל!
נפרדים מדור 3 ומצטרפים לפלאפון במסלול דור 5:
✅ מחיר קבוע לשנה – בלי הפתעות

💰 3 מנויים – רק 99 ₪ לחודש (33 ₪ לקו)
👨‍👩‍👧 2 מנויים – 35 ₪ לקו | מנוי אחד – 39 ₪
FB.ME
פלאפון דור 5 ב-33₪ לקו 👇"""
DEALLINK_FIBER = """ממומן
🔒 בסלקום נועלים לכם את המחיר ל-3 שנים!
🌐 אינטרנט סיבים 1,000 מגה ב-125₪ לחודש, קבוע ל-3 שנים
סיבים 125₪ נעול ל-3 שנים 👇"""
DEALLINK_TRIPLE = """ממומן
💥 בסלקום הספורט כבר בפנים: טריפל ספורט ב-239₪ לחודש
קו בודד? רק 33 ₪ לחודש"""
DEALLINK_ALL = """ממומן
📱 בדיללינק כל חבילות הסלולר במקום אחד: סלקום, פלאפון, פרטנר, הוט מובייל, גולן ועוד.
קו בודד? רק 33 ₪ לחודש"""

NO_GB = "נפח גלישה לא צוין"


def test_cellcom_from_price_with_the_sign_before_the_number():
    assert _rows("fb_cellcom_deals", CELLCOM_FROM, CELLCOM_FAMILY) == [
        ("cellcom", NO_GB + " – קו בודד – קמפיין פייסבוק", 34.9, None)]
    adv = ADV["fb_cellcom_deals"]
    p = f.plans_from_body(adv, _body(adv["page_name"], CELLCOM_FROM), "u")[0]
    assert any("החל מ-" in e for e in p["extras"])


def test_neptucom_roaming_figures_are_not_the_plan_volume():
    adv = ADV["fb_neptucom"]
    plans = f.plans_from_body(adv, _body(adv["page_name"], NEPTUCOM_NO_PRICE, NEPTUCOM_SWELL), "u")
    assert len(plans) == 1
    p = plans[0]
    assert (p["carrier"], p["price"], p["data_gb"], p["minutes"]) == ("neptucom", 49.0, None, None)
    assert p["plan_name"] == NO_GB + " – קו בודד – קמפיין פייסבוק"
    assert "מסלול SwellWave" in p["extras"]
    assert "דור 5" not in p["extras"]              # "5GB" is not a 5G claim
    assert '5GB גלישה בחו"ל בכל חודש, נצברים עד 60GB בשנה' in p["extras"]
    assert '100 דקות שיחה בחו"ל בכל חודש' in p["extras"]
    assert 'הטבה למצטרפים אונליין: 5GB גלישה נוספים בחו"ל' in p["extras"]


def test_deallink_tiers_and_non_cellular_ads():
    assert _rows("fb_deallink", DEALLINK_FIBER, DEALLINK_300, DEALLINK_TRIPLE,
                 DEALLINK_5G, DEALLINK_ALL) == sorted([
        ("pelephone", "300GB – 2 מנויים ומעלה – קמפיין פייסבוק", 29.9, 300.0),
        ("pelephone", "300GB – קו בודד – קמפיין פייסבוק", 33.0, 300.0),
        ("pelephone", NO_GB + " – 2 מנויים ומעלה – קמפיין פייסבוק", 35.0, None),
        ("pelephone", NO_GB + " – 3 מנויים ומעלה – קמפיין פייסבוק", 33.0, None),
        ("pelephone", NO_GB + " – קו בודד – קמפיין פייסבוק", 39.0, None),
    ], key=lambda r: r[1])
    adv = ADV["fb_deallink"]
    three = [p for p in f.plans_from_body(adv, _body(adv["page_name"], DEALLINK_5G), "u")
             if "3 מנויים" in p["plan_name"]][0]
    assert any('סה"כ 99 ₪' in e for e in three["extras"])
    assert "מחיר קבוע לשנה" in three["extras"] and "דור 5" in three["extras"]


def test_2026_11_20_ids_are_registered_everywhere():
    import db
    import notifier
    for rid in ("fb_cellcom_deals", "fb_neptucom", "fb_deallink"):
        assert rid in ADV
        assert rid in db.AUTO_SCRAPED_RESELLER_IDS
        assert rid in notifier.RESELLER_NAMES


# --- 2026-11-29: "מבצעים שאסור לפספס" (Partner lead-gen page), copy from the
# live Ad Library of 2026-11-29 ---
MUST_NOT_MISS_PRIVATE = """ממומן
חבילת הסלולר שלכם כבר כאן📦
הצטרפו ל- PARTNER PRIVATE 5G עכשיו בהצעה שאסור לפספס: רק ב- 39.9 ₪ לחודש למשך שנה!
הצטרפו עכשיו >>
Sign Up"""
MUST_NOT_MISS_TV = """ממומן
עוברים דירה?
רגע לפני שמתקשרים למובילים, תעברו לטלוויזיה המנצחת של פרטנר!
פאודה, הבוזגלוס, תוצרת בית וכל התכנים הכי חמים עכשיו ב  Partner tv+
החל מ- 59 ₪ לחודש, למשך שנה!
להצטרפות >>
Sign Up"""
# Another advertiser whose link title is the page's name (an outlet ad).
ARBA_WITH_HEADLINE = """\nפעילה\nARBA אאוטלט ביגוד והנעלה\nממומן
ב-ARBA OUTLET תמצאו נעלי ספורט וכדורגל לילדים של המותגים המובילים בעולם.
ARBA4.CO.IL
מבצעים על נעלי הכדורגל לילדים >>
מבצעים שאסור לפספס
לקנייה"""


def test_must_not_miss_partner_private_and_tv_ad():
    assert _rows("fb_must_not_miss", MUST_NOT_MISS_PRIVATE, MUST_NOT_MISS_TV) == [
        ("partner", NO_GB + " – קו בודד – קמפיין פייסבוק", 39.9, None)]
    adv = ADV["fb_must_not_miss"]
    p = f.plans_from_body(adv, _body(adv["page_name"], MUST_NOT_MISS_PRIVATE), "u")[0]
    assert "מסלול Partner Private 5G" in p["extras"]
    assert "מחיר קבוע לשנה" in p["extras"]
    assert "דור 5" in p["extras"]
    assert "נפח הגלישה לא צוין במודעה" in p["extras"]


def test_must_not_miss_takes_only_the_advertiser_line():
    adv = ADV["fb_must_not_miss"]
    body = ARBA_WITH_HEADLINE + _body(adv["page_name"], MUST_NOT_MISS_PRIVATE)
    texts = f.ad_texts_for(body, adv["page_name"], strict=True)
    assert len(texts) == 1 and "PARTNER PRIVATE 5G" in texts[0]
    assert len(f.ad_texts_for(body, adv["page_name"])) == 2     # non-strict also takes ARBA


def test_latin_partner_name_and_year_wording():
    assert f.detect_carrier(MUST_NOT_MISS_PRIVATE) == "partner"
    assert f._fixed_months("רק ב-39.9 ₪ לחודש למשך שנה!") == 12
    assert f._fixed_months("מחיר קבוע למשך שנתיים") == 24


def test_2026_11_29_ids_are_registered_everywhere():
    import db
    import notifier
    assert "fb_must_not_miss" in ADV
    assert "fb_must_not_miss" in db.AUTO_SCRAPED_RESELLER_IDS
    assert "fb_must_not_miss" in notifier.RESELLER_NAMES


# --- Neptucom's 2026-11-23 copy (Ad Library, 2026-11-30): the SwellWave 49 ₪ ad
# ended and the running ads quote "מ-39 ₪ לחודש" with no "החל".
NEPTUCOM_FROM_39 = """ממומן
מתניידים לנפטוקום, והחו״ל כבר כלול במחיר המנוי. גלישה ושיחות ב-120 יעדים, בלי לקנות חבילה או eSIM לפני כל טיסה. מחיר קבוע לכל החיים.
מתניידים אונליין? מקבלים 5GB גלישה נוספת לשנה שלמה.
NEPTUCOM.COM
קו ישראלי עם חו״ל כלול, מ-39 ₪ לחודש
מתניידים אונליין ומקבלים 5GB נוספים לשנה
לפרטים"""
NEPTUCOM_BRAND = """ממומן
נפטוקום – סלולרי לישראלים שטסים.
NEPTUCOM.COM
מתניידים לנפטוקום אונליין
Neptucom נפטוקום חברת טלקום בינלאומית, חלוצת טכנולוגיית ה-eSIM בישראל. מבחר חבילות קווי סלולר גלישה, שיחות בארץ ובחו"ל במחירים משתלמים!
מידע נוסף"""


def test_neptucom_bare_from_price():
    adv = ADV["fb_neptucom"]
    body = _body(adv["page_name"], NEPTUCOM_NO_PRICE, NEPTUCOM_BRAND, NEPTUCOM_FROM_39)
    plans = f.plans_from_body(adv, body, "u")
    assert len(plans) == 1
    p = plans[0]
    assert (p["carrier"], p["price"], p["data_gb"], p["minutes"]) == ("neptucom", 39.0, None, None)
    # same key as the SwellWave row, so the price move UPSERTs in place
    assert p["plan_name"] == NO_GB + " – קו בודד – קמפיין פייסבוק"
    assert any("החל מ-" in e for e in p["extras"])
    assert "מחיר קבוע לכל החיים" in p["extras"]
    assert "גלישה ושיחות ב-120 יעדים" in p["extras"]
    assert "הטבה למתניידים אונליין: 5GB גלישה נוספת לשנה" in p["extras"]


def test_bare_from_price_is_not_a_comparison():
    # "יותר מ-" / "פחות מ-" compare with someone else's price, they are not an offer
    assert f.parse_offers("משלמים יותר מ-200 ₪ לחודש על חבילות חו\"ל?", roaming=True) == []
    assert f.parse_offers("שלמו פחות מ-50 ₪ לחודש", allow_no_gb=True) == []
    # without allow_no_gb a GB-less "from" price is still ignored
    assert f.parse_offers("חבילות מ-39 ₪ לחודש") == []
    o = f.parse_offers("100GB מ-29 ₪ לחודש")
    assert [(x["data_gb"], x["price"], x["from_price"]) for x in o] == [(100, 29.0, True)]


# --- 2026-12-12: the 49.90 ₪ / 1000GB ad of "הצטרפות לפלאפון" (copied from the
# live Ad Library). Markdown bold around the price, a maqaf after "ב", and the
# fixed price written "קבוע ל־3 שנים" used to yield no plan at all.
PELEPHONE_JOIN_1000 = """ממומן
🔥 מחיר כזה עוד לא היה בפלאפון!
מצטרפים למסלול 5G מטורף ב־**49.90 ₪ לחודש בלבד!**
🔒 מחיר קבוע ל־3 שנים!
✈️ חבילת חו״ל כלולה ומתחדשת בכל חודש!
🚀 1000GB גלישה בארץ
**גם בארץ, גם בחו״ל – במחיר אחד מנצח!**
👇 לחצו עכשיו להצטרפות
מחיר קבוע ל-3 שנים!
Get Offer"""

PELEPHONE_JOIN_4G = """ממומן
🔥 מבצע מטורף בפלאפון! 🔥
**4 קווים ב-100 ₪ בלבד לחודש!**
⚡ מסלול דור 4 (4G)
🌐 חבילת גלישה ענקית של 400GB
📱 3,500 דקות ו-SMS
🔒 מחיר לשנה!
Get Offer"""


def test_pelephone_join_1000gb_single_line_fixed_3_years():
    assert _rows("fb_pelephone_join", PELEPHONE_JOIN_1000, PELEPHONE_JOIN_4G) == [
        ("pelephone", "1000GB – קו בודד – קמפיין פייסבוק", 49.9, 1000.0),
        ("pelephone", "400GB – 4 מנויים ומעלה – קמפיין פייסבוק", 25.0, 400.0)]
    adv = ADV["fb_pelephone_join"]
    by = {p["data_gb"]: p for p in
          f.plans_from_body(adv, _body(adv["page_name"], PELEPHONE_JOIN_1000, PELEPHONE_JOIN_4G), "u")}
    assert "מחיר קבוע ל-3 שנים" in by[1000.0]["extras"]
    assert "דור 5" in by[1000.0]["extras"]
    assert 'חבילת חו"ל כלולה ומתחדשת בכל חודש' in by[1000.0]["extras"]
    assert "מחיר קבוע לשנה" in by[400.0]["extras"]
    assert "דור 5" not in by[400.0]["extras"]


def test_bundle_total_never_read_as_single_line_fallback():
    # "4 קווים ב-100 ₪ בלבד לחודש" is a bundle: the last-resort single-line
    # rule must not turn the 100 ₪ total into a one-line price.
    rows = _rows("fb_pelephone_join", PELEPHONE_JOIN_4G)
    assert [r[2] for r in rows] == [25.0]


def test_pelephone_packages_registered_and_seeded():
    import notifier
    import seed_resellers
    assert "fb_pelephone_packages" in ADV
    assert "fb_pelephone_packages" in notifier.RESELLER_NAMES
    seeded = [p for p in seed_resellers.PLANS if p["reseller_id"] == "fb_pelephone_packages"]
    assert sorted((p["data_gb"], p["price"]) for p in seeded) == [(400, 25.0), (1000, 33.0)]


# --- Neptucom FamilyWave (Ad Library, 2026-12-13): "החל מ-135 ₪ לחודש למשפחה" is
# a household total with no line count. It was stored as a 135 ₪ single line.
NEPTUCOM_FAMILY = """ממומן
לא ניצלת? תעביר. ✈️
ב־ FamilyWave של נפטוקום יש לכל המשפחה בנק גלישה משותף לחו״ל, ומעבירים ג׳יגה למי שצריך, ישר מהאזור האישי.
לכל אחד קו ישראלי משלו, כולל שיחות בחו״ל לכל קו, והחו״ל כבר כלול במחיר המנוי החודשי. בלי לקנות חבילה לפני כל טיסה.
החל מ־135 ₪ לחודש למשפחה. מחיר לכל החיים.
NEPTUCOM.COM
סלולרי למשפחות שטסות
מחיר לכל החיים · 120 יעדים בעולם
לפרטים"""


def test_family_total_is_not_a_single_line_price():
    assert f.parse_offers(NEPTUCOM_FAMILY, roaming=True) == []
    assert f.parse_offers("חבילות החל מ-99 ₪ לחודש לכל המשפחה", allow_no_gb=True) == []
    # whatever order the cards come in, the single-line row is the 39 ₪ one
    adv = ADV["fb_neptucom"]
    for ads in ((NEPTUCOM_FAMILY, NEPTUCOM_FROM_39), (NEPTUCOM_FROM_39, NEPTUCOM_FAMILY)):
        plans = f.plans_from_body(adv, _body(adv["page_name"], *ads), "u")
        assert [p["price"] for p in plans] == [39.0]
