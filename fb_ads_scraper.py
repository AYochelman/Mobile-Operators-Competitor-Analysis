"""Facebook-ad (Meta Ad Library) reseller scraper - מתחת לקו.

Some below-the-line offers exist ONLY as Facebook lead-form ads (no landing
page): dealer/lead-gen pages that sell a carrier's plans with prices that are
not on the carrier's rate card. The public Meta Ad Library
(facebook.com/ads/library) shows every ACTIVE ad in Israel without a login, so
we render a keyword search for each advertiser's page name, keep only the ads
whose advertiser line matches exactly, and parse the offer tiers out of the ad
copy.

Advertisers tracked (ADVERTISERS below):
  fb_pelephone_join      "הצטרפות לפלאפון - הרשת המהירה בישראל"  (facebook.com/pelephone.miztarfim)
  fb_pelephone_deals     "פלאפון מבצעים חדשים"                    (facebook.com/61594994356422)
  fb_pelephone_promos    "פלאפון- מבצעים"                          (added 2026-11-10)
  fb_simpel              "סימפל אתר השוואת מחירים"                 (comparison site; carrier read per ad)
  fb_rami_levy_branches  "רמי לוי תקשורת - סניפים"                 (Rami Levy branches page)
  fb_smartcut            "SmartCut השוואת מחירים - סמארט קאט"      (comparison site; carrier read per ad; added 2026-11-14)
  fb_hot_deals           "HOT מבצעים חדשים"                        (HOT mobile lead-gen page; ads may state no GB)
  fb_golan               "גולן טלקום Golan Telecom"                (Golan's own page: lead-form family bundles)
  fb_golan_packages      "Golan חבילות"                            (golan-israel.online lead-gen page)
  fb_cellcom_deals       "סלקום מבצעים"                            (Cellcom's lead-gen page, "from" price; added 2026-11-20)
  fb_neptucom            "נפטוקום - Neptucom"                      (Neptucom's own page; roaming bundled in the plan)
  fb_deallink            "דיללינק השוואת מחירים"                   (comparison site; carrier read per ad)
  fb_must_not_miss       "מבצעים שאסור לפספס"                      (Partner lead-gen page, no GB in the copy; added 2026-11-29)
  fb_pelephone_packages  "פלאפון - חבילות סלולר"                   (Pelephone, copy only in the image -> seeded; added 2026-12-12)

Offer extraction is regex over the ad text, tolerant of the copy variants these
pages rotate through:
  * "1–4 מנויים: 29.90 ₪ ... 5 מנויים ומעלה: 20 ₪"   (tier disclosure)
  * "רק 20 ₪ לחודש ואתם נהנים מ־400GB ... למצטרפים 5 מנויים ומעלה"
  * "5 מנויים ב-100 ₪ לחודש"                           (bundle total -> per line)
  * "4 מנויים במסלול דור 5 של פלאפון ב-100 ₪"          (words between count and price)
  * "שני קווי סלולר ב־55 ₪" / "3 קווים רק ב-80₪"        (קווים / קווי, number words)
  * "400 גיגה" / "400 גי'גה"                            (Hebrew GB unit)
  * "המחיר קבוע ל-12 חודשים. אחר כך 69.90 ₪"           (promo length + list price after it)
Rows are keyed by (data_gb, minimum lines) and the plan name is PRICE-FREE,
so a price move is a price_change and not a new row. The stored price is PER
LINE; the multi-line condition is spelled out in the plan name + extras.

When a campaign ends, the advertiser returns 0 ads: sync_reseller_plans then
leaves the old rows alone (it only touches pairs that returned >=1 plan) and the
morning digest's freshness check flags the source as stale - that is the
"campaign ended, remove or re-check" signal.

Usage:
  python fb_ads_scraper.py          # scrape + print (no DB write)
  python fb_ads_scraper.py --save   # scrape + sync_reseller_plans
"""
from __future__ import annotations

import io
import logging
import re
import sys
import urllib.parse
from datetime import date

if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", line_buffering=True)
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", line_buffering=True)

logger = logging.getLogger(__name__)

_UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
       "(KHTML, like Gecko) Chrome/130.0 Safari/537.36")

ADVERTISERS = [
    {
        "reseller_id": "fb_pelephone_join",
        "carrier": "pelephone",
        "page_name": "הצטרפות לפלאפון - הרשת המהירה בישראל",
        "query": "הצטרפות לפלאפון",
    },
    {
        "reseller_id": "fb_pelephone_deals",
        "carrier": "pelephone",
        "page_name": "פלאפון מבצעים חדשים",
        "query": "פלאפון מבצעים חדשים",
    },
    {
        "reseller_id": "fb_pelephone_promos",
        "carrier": "pelephone",
        "page_name": "פלאפון- מבצעים",
        "query": "פלאפון- מבצעים",
    },
    {
        # A price-comparison site: it can advertise any carrier, so the carrier
        # is read from each ad's copy; an ad naming no single carrier is skipped
        # rather than guessed.
        "reseller_id": "fb_simpel",
        "carrier": "pelephone",
        "detect_carrier": True,
        "page_name": "סימפל אתר השוואת מחירים",
        "query": "סימפל אתר השוואת מחירים",
    },
    {
        "reseller_id": "fb_rami_levy_branches",
        "carrier": "rami_levy",
        "page_name": "רמי לוי תקשורת - סניפים",
        "query": "רמי לוי תקשורת - סניפים",
    },
    {
        # Comparison site (also advertises TV / water bars - those ads name no
        # cellular carrier and carry no GB, so they fall out by themselves).
        "reseller_id": "fb_smartcut",
        "carrier": "wecom",
        "detect_carrier": True,
        "page_name": "SmartCut השוואת מחירים - סמארט קאט",
        "query": "סמארט קאט",
    },
    {
        # The ads quote a multi-line price with no data allowance, so a GB-less
        # offer is kept (data_gb=None, named "נפח גלישה לא צוין").
        "reseller_id": "fb_hot_deals",
        "carrier": "hotmobile",
        "allow_no_gb": True,
        "page_name": "HOT מבצעים חדשים",
        "query": "HOT מבצעים חדשים",
    },
    {
        "reseller_id": "fb_golan",
        "carrier": "golan",
        "page_name": "גולן טלקום Golan Telecom",
        "query": "גולן טלקום",
    },
    {
        "reseller_id": "fb_golan_packages",
        "carrier": "golan",
        "allow_no_gb": True,
        "page_name": "Golan חבילות",
        "query": "גולן טלקום",
    },
    # --- added 2026-11-20 ---
    {
        # Cellcom's own lead-gen page (sale.cellcom.co.il). The copy quotes only a
        # "from" price with no data allowance; the conditions sit in the image.
        "reseller_id": "fb_cellcom_deals",
        "carrier": "cellcom",
        "allow_no_gb": True,
        "page_name": "סלקום מבצעים",
        "query": "סלקום מבצעים",
    },
    {
        # Neptucom's own page. Every GB / minutes figure in these ads is the
        # ROAMING allowance bundled in the plan, never the plan's volume in
        # Israel, so they go to the extras (roaming_included).
        "reseller_id": "fb_neptucom",
        "carrier": "neptucom",
        "roaming_included": True,
        "page_name": "נפטוקום - Neptucom",
        "query": "נפטוקום",
    },
    {
        # Comparison site: mostly fibre / TV / electricity ads (dropped - no
        # single cellular carrier or no cellular offer), plus Pelephone lead forms.
        "reseller_id": "fb_deallink",
        "carrier": "pelephone",
        "detect_carrier": True,
        "allow_no_gb": True,
        "page_name": "דיללינק השוואת מחירים",
        "query": "דיללינק",
    },
    # --- added 2026-11-29 ---
    {
        # A Partner lead-gen page with a generic name: it runs Partner cellular
        # (Partner Private 5G, a fixed price for a year, no GB in the copy) and
        # Partner TV+ ads (dropped by _NOT_CELLULAR). The carrier is still read
        # per ad, so an ad for another carrier is never filed under Partner.
        # The name is also a common ad headline ("ARBA" outlet ads carry it as
        # their link title), so only the card's advertiser line counts.
        "reseller_id": "fb_must_not_miss",
        "carrier": "partner",
        "detect_carrier": True,
        "allow_no_gb": True,
        "strict_page_match": True,
        "page_name": "מבצעים שאסור לפספס",
        "query": "מבצעים שאסור לפספס",
    },
    # --- added 2026-12-12 ---
    {
        # Pelephone's "discount plans" page (3 lines 99 ₪ 5G 1000GB, 4 lines
        # 100 ₪ 4G 400GB). Its Ad Library cards show only "להצטרפות >>" - the
        # offer is in the image and the feed text - so the rows are SEEDED in
        # seed_resellers.py and this entry only replaces them once the copy
        # becomes readable. Not in AUTO_SCRAPED_RESELLER_IDS for that reason
        # (an empty result is the normal state, not a broken scraper).
        "reseller_id": "fb_pelephone_packages",
        "carrier": "pelephone",
        "page_name": "פלאפון - חבילות סלולר",
        "query": "פלאפון - חבילות סלולר",
    },
]

_LINES = r"(?:מנויים|קווים|קווי(?:\s*סלולר)?)"   # מנויים / קווים / קווי סלולר
_AND_UP = "(?:ומעלה|ויותר)"       # ומעלה / ויותר
_NIS = r"(?:₪|ש\"ח|ש״ח)"      # ₪ / ש"ח
_NUM = r"(\d+(?:\.\d+)?)"
_GB = r"(\d{1,2},\d{3}|\d{2,5})\s*(?:G[Bb]|ג['׳]?י['׳]?גה)"   # 400GB / 10,000Gb / 400 גיגה / 400 גי'גה
# Line counts written as words ("שני קווי סלולר"). Longest spelling first.
_WORD_NUM = {"שלושה": 3, "שלוש": 3, "ארבעה": 4, "ארבע": 4, "חמישה": 5, "חמש": 5,
             "שישה": 6, "שש": 6, "שני": 2, "שתי": 2}
_COUNT = r"(\d+|" + "|".join(_WORD_NUM) + r")"
# "N lines ... ב-T ₪": the bundle TOTAL. Words may sit between the count and the
# price ("4 מנויים במסלול דור 5 של פלאפון ב-100 ₪"), but not a line break, a ₪ or
# a colon (that is a tier disclosure). A price followed by "למנוי"/"לקו" is
# already per line.
_BUNDLE_RE = re.compile(
    _COUNT + r"\s*" + _LINES + r"[^\n₪:]{0,45}?(?<![א-ת])ב-?\s*" + _NUM + r"\s*" + _NIS
    + r"(\s*(?:למנוי|לקו|לכל\s*(?:מנוי|קו))(?![א-ת]))?")

# "3 מנויים - רק 99 ₪ לחודש (33 ₪ לקו)" / "2 מנויים - 35 ₪ לקו": a dash instead
# of "ב-". Same total-vs-per-line rule as _BUNDLE_RE.
_DASH_BUNDLE_RE = re.compile(
    _COUNT + r"\s*" + _LINES + r"\s*-\s*(?:רק\s*)?(?:ב-?\s*)?" + _NUM + r"\s*" + _NIS
    + r"(\s*(?:למנוי|לקו|לכל\s*(?:מנוי|קו))(?![א-ת]))?")
# "קו בודד? רק 33 ₪" / "מנוי אחד - 39 ₪"
_SINGLE_RE = re.compile(
    r"(?:קו|מנוי)\s*(?:בודד|אחד)[\s?:\-]{0,4}(?:רק\s*)?(?:ב-?\s*)?" + _NUM + r"\s*" + _NIS)
# A price with the sign on either side: "₪34.90" / "34.90 ₪"
_PRICE = r"(?:₪\s*(\d+(?:\.\d+)?)|(\d+(?:\.\d+)?)\s*" + _NIS + r")"
# An ad with no data allowance that talks about these is not a cellular offer
# (comparison sites advertise fibre, TV bundles and electricity too).
_NOT_CELLULAR = r"סיבים|טריפל|טלוויזיה|\bTV\b|חשמל|אנרג'י|Energy"

# Carrier names for advertisers that sell more than one carrier (detect_carrier).
_CARRIER_WORDS = [
    ("pelephone", r"פלאפון"), ("cellcom", r"סלקום"), ("partner", r"פרטנר|Partner|PARTNER"),
    ("hotmobile", r"הוט\s*מובייל|HOT\s*mobile"), ("golan", r"גולן"), ("rami_levy", r"רמי\s*לוי"),
    ("mobile019", r"019"), ("xphone", r"אקספון|XPhone"), ("wecom", r"וי-?קום|We4G|WeCom"),
]


def _count(s: str) -> int:
    return int(s) if s.isdigit() else _WORD_NUM[s]


def detect_carrier(text: str) -> str | None:
    """The one carrier an ad names, or None when it names none or several."""
    hits = [c for c, rx in _CARRIER_WORDS if re.search(rx, text)]
    return hits[0] if len(hits) == 1 else None


def ad_library_url(query: str) -> str:
    return ("https://www.facebook.com/ads/library/?active_status=active&ad_type=all"
            "&country=IL&q=" + urllib.parse.quote(query)
            + "&search_type=keyword_unordered&media_type=all")


def _today() -> str:
    return date.today().isoformat()


def _render(urls: list[str]) -> dict[str, str]:
    """Render Ad Library searches in one headless Chromium session -> {url: body text}."""
    from playwright.sync_api import sync_playwright
    out = {}
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        try:
            page = browser.new_page(locale="he-IL", user_agent=_UA)
            for url in urls:
                try:
                    page.goto(url, wait_until="domcontentloaded", timeout=60000)
                    page.wait_for_timeout(8000)
                    for _ in range(4):           # lazy-loaded result cards
                        page.mouse.wheel(0, 5000)
                        page.wait_for_timeout(1500)
                    out[url] = page.inner_text("body")
                except Exception as e:
                    logger.warning(f"fb_ads: render failed for {url}: {e}")
        finally:
            browser.close()
    return out


def ad_texts_for(body: str, page_name: str, strict: bool = False) -> list[str]:
    """Split the Ad Library result text into ad cards and return the copy of the
    cards whose advertiser line is exactly `page_name` (deduplicated).
    `strict`: the line must be followed by "ממומן" (the card header), so another
    advertiser's ad that merely uses `page_name` as a headline is not taken."""
    texts, seen = [], set()
    for card in re.split(r"\n(?=פעילה\n)", body):   # "פעילה" opens a card
        lines = [l.strip() for l in card.split("\n")]
        if page_name not in lines:
            continue
        if strict:
            heads = [j for j, l in enumerate(lines[:-1])
                     if l == page_name and lines[j + 1] == "ממומן"]
            if not heads:
                continue
            i = heads[0]
        else:
            i = lines.index(page_name)
        copy = "\n".join(l for l in lines[i + 1:] if l and l != "​")
        if copy not in seen:
            seen.add(copy)
            texts.append(copy)
    return texts


def _roaming_perks(t: str) -> list[str]:
    """Extras for a plan whose roaming is bundled (Neptucom): the track name and
    the monthly roaming allowances the ad states."""
    t = t.replace("״", '"').replace("׳", "'")
    perks = []
    m = re.search(r"מסלול\s+([A-Za-z][A-Za-z0-9]+)", t)
    if m:
        perks.append(f"מסלול {m.group(1)}")
    perks.append('גלישה ושיחות בחו"ל כלולות במחיר המנוי')
    m = re.search(r"ב-?\s*(\d{2,3})\s*יעדים", t)
    if m:
        perks.append(f"גלישה ושיחות ב-{m.group(1)} יעדים")
    m = re.search(r"בכל חודש[^.\n]{0,20}?(\d+)\s*GB[^.\n]{0,15}בחו\"ל", t)
    if m:
        line = f'{m.group(1)}GB גלישה בחו"ל בכל חודש'
        cap = re.search(r"עד\s*(\d+)\s*GB\s*בשנ", t)
        if cap:
            line += f", נצברים עד {cap.group(1)}GB בשנה"
        perks.append(line)
    m = re.search(r"(\d+)\s*דקות\s*שיחה\s*בחו\"ל", t)
    if m:
        perks.append(f'{m.group(1)} דקות שיחה בחו"ל בכל חודש')
    m = re.search(r"(\d+)\s*GB\s*גלישה\s*נוספים\s*בחו\"ל", t)
    if m and "אונליין" in t:
        perks.append(f'הטבה למצטרפים אונליין: {m.group(1)}GB גלישה נוספים בחו"ל')
    # "מתניידים אונליין? מקבלים 5GB גלישה נוספת לשנה שלמה" (2026-11 copy)
    m = re.search(r"(\d+)\s*GB\s*(?:גלישה\s*)?(?:נוספת|נוספים)\s*לשנה", t)
    if m and "אונליין" in t:
        perks.append(f"הטבה למתניידים אונליין: {m.group(1)}GB גלישה נוספת לשנה")
    return perks


def parse_offers(text: str, allow_no_gb: bool = False, roaming: bool = False) -> list[dict]:
    """Extract offer tiers from one ad's copy.
    Returns [{data_gb, min_lines, max_lines, price, after_price, minutes, gen5}].
    An ad stating no data allowance yields nothing unless `allow_no_gb` (then
    data_gb is None = "not stated", for advertisers whose ads quote only a price).
    `roaming`: the ad's GB / minutes are bundled ROAMING allowances - they are
    described in the extras and the plan's own volume stays "not stated"."""
    t = (text.replace("–", "-").replace("—", "-").replace("־", "-")
         .replace("\u200f", "").replace("\u200e", "")
         .replace("**", ""))          # markdown-style bold ("ב-**49.90 ₪ לחודש בלבד!**")
    gbs = [] if roaming else [int(g.replace(",", "")) for g in re.findall(_GB, t)]
    if roaming:
        allow_no_gb = True
    if not gbs and not allow_no_gb:
        return []
    if not gbs and not roaming and re.search(_NOT_CELLULAR, t):
        return []
    data_gb = gbs[0] if gbs else None
    m = None if roaming else re.search(r"([\d,]{3,})\s*דקות", t)   # דקות
    minutes = int(m.group(1).replace(",", "")) if m else None
    m = (re.search(r"(?:לאחר (?:שנה|\d+ חודשים)|אחר כך|לאחר מכן)[:\s-]*" + _NUM + r"\s*" + _NIS, t)
         or re.search(r"מחיר החבילה (?:לקו|למנוי) (?:הינו |הוא )?" + _NUM, t))
    after = float(m.group(1)) if m else None
    gen5 = bool(re.search(r"דור 5|(?<!\d)5G(?![Bb])", t))   # not the "5G" inside "5GB" / "25GB"
    months = _fixed_months(t)
    perks = []
    m = re.search(r"\bPARTNER\s+([A-Za-z]+)\s+5G\b", t, re.I)   # "PARTNER PRIVATE 5G"
    if m:
        perks.append(f"מסלול Partner {m.group(1).capitalize()} 5G")
    if re.search(r"חודש (?:ב)?מתנה", t):
        perks.append("חודש מתנה לכל קו" + (" למגיעים לסניף עם המודעה" if "סניף" in t else ""))
    m = re.search(r"דמי חיבור[^|\n\d]{0,15}" + _NUM, t)
    if m:
        perks.append(f"דמי חיבור חד-פעמיים {float(m.group(1)):g} ₪ לקו")
    if "בלתי קצובה" in t:
        perks.append("המחיר לתקופה בלתי קצובה")
    if re.search(r"מחיר\s*(?:קבוע\s*)?לכל\s*החיים", t):
        perks.append("מחיר קבוע לכל החיים")
    if re.search(r"חבילת\s*חו[\"״׳']ל\s*כלולה", t):
        perks.append("חבילת חו\"ל כלולה ומתחדשת בכל חודש"
                     if "מתחדשת" in t else "חבילת חו\"ל כלולה")
    if roaming:
        perks = _roaming_perks(t) + perks

    tiers: dict[int, dict] = {}

    def add(min_lines, price, max_lines=None, total=None, from_price=False):
        price = round(float(price), 2)
        if not (5 <= price <= 300) or min_lines < 1 or min_lines > 10:
            return
        tiers.setdefault(min_lines, {"min_lines": min_lines, "max_lines": max_lines,
                                     "price": price, "total": total, "from_price": from_price})

    bundles = _BUNDLE_RE.findall(t) + _DASH_BUNDLE_RE.findall(t)
    # A bundle TOTAL ("4 קווים ... רק ב-130 ₪ לחודש") must not be re-read below
    # as a single-line "רק X ₪ לחודש" price.
    totals = {float(price) for _n, price, per_line in bundles if not per_line}
    # "קו בודד? רק 33 ₪" / "מנוי אחד - 39 ₪": the stated single-line price wins
    # over anything inferred below.
    m = _SINGLE_RE.search(t)
    if m:
        add(1, m.group(1))

    # 1) explicit tier disclosure: "1-4 מנויים: 29.90 ₪" / "5 מנויים ומעלה: 20 ₪"
    for a, b, p in re.findall(r"(\d+)\s*-\s*(\d+)\s*" + _LINES + r"\s*:\s*" + _NUM, t):
        add(int(a), p, int(b))
    for n, p in re.findall(r"(\d+)\s*" + _LINES + r"\s*" + _AND_UP + r"\s*:\s*" + _NUM, t):
        add(int(n), p)
    # 2) "רק 20 ₪ לחודש ..." + optional "למצטרפים 5 מנויים ומעלה"
    m = re.search(r"רק\s*(?:ב-?\s*)?" + _NUM + r"\s*" + _NIS + r"\s*לחודש", t)
    if m and float(m.group(1)) not in totals:
        n = re.search(r"(\d+)\s*" + _LINES + r"\s*" + _AND_UP, t)
        add(int(n.group(1)) if n else 1, m.group(1))
    # 2b) "ב-39 ₪ לחודש לכל קו" (per-line price, no line count) /
    #     "החל מ-25 ₪ לחודש" (a "from" price: the conditions are not in the ad)
    m = re.search(r"(?<![א-ת])ב-?\s*" + _NUM + r"\s*" + _NIS
                  + r"\s*לחודש\s*(?:לכל\s*(?:מנוי|קו)|לקו|למנוי)(?![א-ת])", t)
    if m:
        add(1, m.group(1))
    #     "קו סלולרי ישראלי ב-49 ₪ לחודש" (the line itself is priced)
    m = re.search(r"(?<![א-ת])קו\s*(?:סלולרי\s*)?(?:ישראלי\s*)?ב-?\s*" + _NUM + r"\s*" + _NIS
                  + r"\s*לחודש", t)
    if m:
        add(1, m.group(1))
    #     "מ-39 ₪ לחודש" without "החל" is the same "from" price (Neptucom,
    #     2026-11). Not "יותר מ-200 ₪" / "פחות מ-": a comparison, not an offer.
    for m in re.finditer(r"(?:החל\s*מ-?|(?<![א-ת])מ-)\s*" + _PRICE + r"\s*לחודש", t):
        if re.search(r"(?:יותר|פחות)\s*$", t[:m.start()]):
            continue
        # "החל מ-135 ₪ לחודש למשפחה" (Neptucom FamilyWave, 2026-12): a household
        # total with no line count, so there is no per-line price to store.
        if re.match(r"\s*(?:לכל\s*ה|ל)משפחה", t[m.end():]):
            continue
        if data_gb or allow_no_gb:
            add(1, m.group(1) or m.group(2), from_price=True)
        break
    # 3) bundle total: "5 מנויים ב-100 ₪" / "שני קווי סלולר ב-55 ₪" (a price
    #    followed by "למנוי"/"לקו" is per line, not a total)
    for n, price, per_line in bundles:
        n = _count(n)
        if n < 2:
            continue
        if per_line:
            add(n, price)
        else:
            add(n, float(price) / n, total=float(price))
    # 4) last resort, an ad with one price and no line count at all:
    #    "מצטרפים למסלול 5G ב-49.90 ₪ לחודש בלבד" = a single line.
    if not tiers and not bundles:
        m = re.search(r"(?<![א-ת])ב-?\s*" + _NUM + r"\s*" + _NIS + r"\s*לחודש", t)
        if m:
            add(1, m.group(1))

    return [dict(v, data_gb=data_gb, after_price=after, minutes=minutes, gen5=gen5,
                 months=months, perks=perks)
            for v in tiers.values()]


def _fixed_months(t: str) -> int | None:
    """How long the promo price holds: "המחיר קבוע ל-12 חודשים", "ל-24 החודשים
    הראשונים", "למשך 3 שנים", "לאחר 12 חודשים". None when the ad doesn't say."""
    m = (re.search(r"(?:^|[\s(])ל-?\s*(\d{1,2})\s*ה?חודשים", t)
         or re.search(r"(\d{1,2})\s*חודשים\s*ה?ראשונים", t)
         or re.search(r"לאחר\s*(\d{1,2})\s*חודשים", t))
    if m and 1 <= int(m.group(1)) <= 60:
        return int(m.group(1))
    m = re.search(r"(?:למשך|קבוע\s*ל-?)\s*(\d)\s*שנים", t)
    if m:
        return 12 * int(m.group(1))
    if re.search(r"לאחר\s*שנה|קבוע\s*ל-?\s*שנה|למשך\s*שנה(?![א-ת])|מחיר\s*לשנה(?![א-ת])", t):
        return 12
    if re.search(r"למשך\s*שנתיים|קבוע\s*ל-?\s*שנתיים", t):
        return 24
    return None


def _months_label(months: int) -> str:
    if months == 12:
        return "שנה"
    if months % 12 == 0:
        return f"{months // 12} שנים"
    return f"{months} חודשים"


def _plan_name(o: dict) -> str:
    if o["min_lines"] <= 1:
        lines = (f"{o['min_lines']}-{o['max_lines']} מנויים"
                 if o.get("max_lines") else "קו בודד")     # קו בודד
    else:
        lines = f"{o['min_lines']} מנויים ומעלה"
    gb = f"{o['data_gb']}GB" if o.get("data_gb") else "נפח גלישה לא צוין"
    return f"{gb} – {lines} – קמפיין פייסבוק"


def _to_plan(adv: dict, o: dict, url: str) -> dict:
    extras = []
    if o["min_lines"] > 1:
        total = o.get("total") or o["price"] * o["min_lines"]
        extras.append(f"{o['price']:g} ₪ למנוי בהצטרפות "
                      f"{o['min_lines']} מנויים ומעלה "
                      f"(סה\"כ {total:g} ₪)")
    elif o.get("max_lines"):
        extras.append(f"{o['price']:g} ₪ למנוי ב-{o['min_lines']}-{o['max_lines']} מנויים")
    if o.get("from_price"):
        extras.append(f"מחיר \"החל מ-\" {o['price']:g} ₪ - תנאי הזכאות למחיר לא פורטו במודעה")
    if not o.get("data_gb"):
        extras.append("נפח הגלישה לא צוין במודעה")
    months = o.get("months")
    if o.get("after_price"):
        extras.append(f"לאחר {_months_label(months or 12)}: {o['after_price']:g} ₪ לחודש למנוי")
    elif months:
        label = _months_label(months)
        extras.append(f"מחיר קבוע ל-{label}" if label[0].isdigit() else f"מחיר קבוע ל{label}")
    if o.get("gen5"):
        extras.append("דור 5")
    extras.extend(o.get("perks") or [])
    extras.append(f"מודעת פייסבוק של העמוד \"{adv['page_name']}\"")
    extras.append("למצטרפים חדשים, הצטרפות דרך טופס לידים במודעה")
    return {
        "reseller_id": adv["reseller_id"], "carrier": o.get("carrier") or adv["carrier"],
        "plan_name": _plan_name(o), "price": o["price"],
        "data_gb": float(o["data_gb"]) if o.get("data_gb") else None,
        "minutes": o.get("minutes"), "sms": o.get("minutes"),
        "extras": extras, "source_url": url, "seen_at": _today(),
    }


def plans_from_body(adv: dict, body: str, url: str) -> list[dict]:
    """Parse every matching ad of one advertiser into deduplicated plan rows.
    Same (data_gb, min_lines) seen in several ad variants -> first wins, but
    missing fields (minutes, after-price) are filled from later variants."""
    merged: dict[tuple, dict] = {}
    for text in ad_texts_for(body, adv["page_name"], adv.get("strict_page_match", False)):
        carrier = adv["carrier"]
        if adv.get("detect_carrier"):
            carrier = detect_carrier(text)
            if carrier is None:
                if parse_offers(text, adv.get("allow_no_gb", False)):
                    logger.info(f"fb_ads {adv['reseller_id']}: skipped an ad naming no single carrier")
                continue
        for o in parse_offers(text, adv.get("allow_no_gb", False), adv.get("roaming_included", False)):
            o["carrier"] = carrier
            key = (carrier, o["data_gb"], o["min_lines"])
            if key not in merged:
                merged[key] = o
            else:
                for f in ("minutes", "after_price", "max_lines", "months", "total"):
                    if merged[key].get(f) is None and o.get(f) is not None:
                        merged[key][f] = o[f]
                merged[key]["gen5"] = merged[key]["gen5"] or o["gen5"]
                merged[key]["perks"] = merged[key]["perks"] or o["perks"]
    return [_to_plan(adv, o, url) for o in merged.values()]


def scrape() -> list[dict]:
    urls = {a["reseller_id"]: ad_library_url(a["query"]) for a in ADVERTISERS}
    bodies = _render(list(urls.values()))
    plans = []
    for adv in ADVERTISERS:
        url = urls[adv["reseller_id"]]
        body = bodies.get(url, "")
        try:
            got = plans_from_body(adv, body, url)
        except Exception as e:
            logger.warning(f"fb_ads {adv['reseller_id']} parse failed: {e}")
            continue
        if got:
            logger.info(f"fb_ads {adv['reseller_id']}: {len(got)} plans")
            plans.extend(got)
        else:
            logger.warning(f"fb_ads {adv['reseller_id']}: 0 plans (campaign ended or Ad Library layout changed)")
    return plans


def main():
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    plans = scrape()
    for p in plans:
        print(f"  [{p['reseller_id']:>21}] {p['plan_name']}  ({p['price']}₪, {p['minutes']} min)")
        for e in p["extras"]:
            print(f"       - {e}")
    print(f"\nTotal: {len(plans)} plans")
    if "--save" in sys.argv:
        from db import init_db, sync_reseller_plans
        init_db()
        changes = sync_reseller_plans(plans)
        print(f"Synced into reseller_plans ({len(changes)} changes).")


if __name__ == "__main__":
    main()
