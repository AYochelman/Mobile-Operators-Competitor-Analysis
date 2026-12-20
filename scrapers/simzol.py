"""simzol scraper (extracted from scraper.py).

Extracted from scraper.py by scripts/split_monolith.py (2026-09).
Names defined in scraper.py are referenced as `core.<name>` (late-bound) so
monkeypatching `scraper.<name>` in tests keeps working; scraper.py re-exports
everything defined here.
"""
import scraper as core  # noqa: E402  (the monolith; imported at its bottom)
import re
import json as _json
from html import unescape as _html_unescape  # aliased: locals named `html` shadow the module
logger = core.logger


# Simzol (סים זול) moved from the CashCow storefront to WordPress + WooCommerce
# around 2026-12-14 (www.simzol.co.il now 301s to simzol.co.il and the old
# /crowlers/sitemap is a 404), and grew from ~36 plans to a full per-country
# eSIM catalog. Read in two steps:
#   1. the public WooCommerce Store API lists every product (name, permalink,
#      categories, and a short description whose `sz-hero` div names the
#      destination in Hebrew: data-name="גרמניה");
#   2. each eSIM destination page carries one or two `table.szg-t` price
#      tables - package / validity / price - for the GB ladder and the
#      unlimited ladder, and a `p.szg-n` note with the unlimited plan's daily
#      full-speed allowance.
# Products with no such table are sold by trip length or by SIM type; those are
# listed in SIMZOL_SPECIAL and read from WooCommerce's `data-product_variations`
# form data. Add-ons and duplicate landing pages are skipped on purpose
# (`_simzol_skip`); any other unknown product is logged so a new line gets
# noticed instead of silently dropped.
#
# Physical SIMs carry esim=False (the public feed maps that to form='sim', which
# the /esim-deals "eSIM" chip excludes) plus a " – סים פיזי" plan_name suffix,
# so a physical and an eSIM variant of the same ladder never collide under
# UNIQUE(carrier, plan_name).
SIMZOL_BASE = "https://simzol.co.il"
SIMZOL_STORE_API = SIMZOL_BASE + "/wp-json/wc/store/v1/products?per_page=100&page={page}"
SIMZOL_SITEMAP = SIMZOL_STORE_API   # kept for the name; the shop has no CashCow sitemap any more


# Product name -> (plan_name title, extras[0] destination, perk bullets).
# Titles "גלובלי פלטינום" (and the old "גלובלי") are keys of SIMZOL_REGION_MAP
# in globalCountries.js, which carries their coverage lists.
_PLATINUM_PERKS = ("גלישה ושיחות ללא הגבלה", "מספר ישראלי ואירופאי", "מתאים לראוטר וטאבלט")
SIMZOL_SPECIAL = {
    "פלטינום VIP — עולמי": ("גלובלי פלטינום", "גלובלי", _PLATINUM_PERKS),
    "פלטינום VIP — אירופה": ("אירופה פלטינום", "אירופה", _PLATINUM_PERKS),
    "סים ארה״ב — Gold": ("ארצות הברית Gold", "ארצות הברית",
                         ("רשת T-Mobile", "גלישה 5G ללא הגבלה",
                          "שיחות ו-SMS ללא הגבלה בארצות הברית", "מספר אמריקאי")),
    "סים אירופה": ("סים אירופה", "אירופה", ("רשת Three UK",)),
}
SIMZOL_PRODUCTS = SIMZOL_SPECIAL   # old name, re-exported by scraper.py

# "10 ימים ארה״ב ללא הגבלה — eSIM": a simple product, the price is the product's.
_SIMZOL_US_UNL_RE = re.compile(r"^(\d+)\s*ימים\s*ארה[״\"']?ב\s*ללא\s*הגבלה")

# Destination names on the pages that differ from the canonical labels.
_SIMZOL_DEST_FIX = {
    "ארה״ב": "ארצות הברית",
    "כל אירופה": "אירופה",
    "סנט וינסנט": "סנט וינסנט והגרדינים",
    "צפון מקדוניה": "מקדוניה הצפונית",
    "האיים הקריביים ההולנדיים": "בונייר",   # Bonaire, Sint Eustatius and Saba (BQ)
}

# Minutes, riders, the two-SIM bundle, the catch-all "חבילת eSIM לחו״ל" picker
# and the per-country landing copies of "סים אירופה" (סים לקפריסין / לבריטניה /
# לצ׳כיה: same Three UK SIM, same prices).
_SIMZOL_ADDON_RE = re.compile(r"^(?:דקות|תוספת|חבילת גלישה זוגית|חבילת eSIM לחו|סים ל)")

_SIMZOL_TAG_RE = re.compile(r"(?s)<(script|style)\b.*?</\1>|<[^>]+>")
_SIMZOL_ESIM_CAT_RE = re.compile(r"eSIM")   # kept for the re-export; no longer used


def _simzol_page_text(html_src):
    return re.sub(r"[\s\u00a0]+", " ", _html_unescape(_SIMZOL_TAG_RE.sub(" ", html_src)))


def _simzol_cell(s):
    return re.sub(r"\s+", " ", _html_unescape(re.sub(r"<[^>]+>", " ", s))).strip()


def _simzol_tiers(html_src, title=None, text=None):
    """Yield (data_gb|None, days, price) from a page's `table.szg-t` price tables.

    Row = <th>package</th><td>validity</td><td>price</td>...: the package is
    "5GB" or "ללא הגבלה", the validity "30 ימים", the price "59 ₪".
    """
    for tbl in re.findall(r'<table[^>]*class="szg-t"[^>]*>(.*?)</table>', html_src, re.S):
        body = re.search(r"<tbody>(.*?)</tbody>", tbl, re.S)
        for row in re.findall(r"<tr>(.*?)</tr>", body.group(1) if body else tbl, re.S):
            cells = [_simzol_cell(c) for c in re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", row, re.S)]
            if len(cells) < 3:
                continue
            pkg, valid, price_s = cells[0], cells[1], cells[2]
            m_days = re.search(r"(\d+)\s*(?:ימים|יום)", valid)
            m_price = re.search(r"(\d+(?:\.\d+)?)", price_s.replace(",", ""))
            if not (m_days and m_price):
                continue
            if "ללא הגבלה" in pkg:
                gb = None
            else:
                m_gb = re.search(r"(\d+(?:\.\d+)?)\s*GB", pkg, re.I)
                if not m_gb:
                    continue
                gb = float(m_gb.group(1))
            yield gb, int(m_days.group(1)), float(m_price.group(1))


def _simzol_unlimited_note(html_src):
    """'בכל 24 שעות 2GB במהירות מלאה ... במהירות של 2Mbps' -> a speed bullet."""
    m = re.search(r'<p[^>]*class="szg-n"[^>]*>(.*?)</p>', html_src, re.S)
    if not m:
        return None
    t = _simzol_cell(m.group(1))
    gb = re.search(r"(\d+(?:\.\d+)?)\s*GB\s*במהירות מלאה", t)
    slow = re.search(r"במהירות של\s*(\d+(?:\.\d+)?\s*[KkMm]bps)", t)
    if not gb:
        return None
    note = f"מהירות מלאה ל-{gb.group(1)}GB ביום"
    if slow:
        note += f", אחר כך {slow.group(1).replace(' ', '')}"
    return note


def _simzol_variations(html_src):
    """WooCommerce's variable-product form data: [{attrs{name: value}, price, in_stock}]."""
    import urllib.parse as _up
    m = re.search(r'data-product_variations="([^"]*)"', html_src)
    if not m:
        return []
    try:
        raw = _json.loads(_html_unescape(m.group(1)))
    except ValueError:
        return []
    out = []
    for v in raw if isinstance(raw, list) else []:
        attrs = {_up.unquote(k.replace("attribute_", "")): _up.unquote(str(val))
                 for k, val in (v.get("attributes") or {}).items()}
        out.append({"attrs": attrs, "price": v.get("display_price"),
                    "in_stock": v.get("is_in_stock", True) and v.get("is_purchasable", True)})
    return out


def _simzol_dest(product):
    m = re.search(r'data-name="([^"]*)"', product.get("short_description") or "")
    if not m:
        return None
    name = _html_unescape(_html_unescape(m.group(1))).strip()
    return _SIMZOL_DEST_FIX.get(name, name)


def _simzol_skip(product):
    name = (product.get("name") or "").strip()
    cats = {c.get("name") for c in product.get("categories") or []}
    return bool(_SIMZOL_ADDON_RE.search(name)) or "שיחות לישראל" in cats


def _simzol_add(best, title, dest, gb, days, price, esim=True, perks=()):
    if not days or not price or price <= 0:
        return
    extras = [dest]
    if gb is None:
        gb_str = "ללא הגבלה"
    else:
        gb = int(gb) if gb == int(gb) else gb
        gb_str = f"{gb}GB"
    extras.extend(p for p in perks if p)
    day_unit = "יום" if days == 1 else "ימים"
    plan_name = f"{title} – {gb_str} – {days} {day_unit}"
    if not esim:
        plan_name += " – סים פיזי"
        extras.append("סים פיזי")
    if plan_name in best and best[plan_name]["price"] <= price:
        return  # cheapest duplicate wins (UNIQUE(carrier, plan_name))
    best[plan_name] = core._make_global_plan(
        "simzol", plan_name, float(price), "ILS", float(price),
        data_gb=gb, days=days, esim=esim, extras=extras,
    )


def _simzol_products():
    products = []
    for page in range(1, 6):
        try:
            batch = _json.loads(core._esimo_fetch(SIMZOL_STORE_API.format(page=page), timeout=30))
        except Exception as e:
            if page == 1:
                logger.warning(f"Simzol: product list fetch failed ({e})")
                return None
            break
        if not isinstance(batch, list) or not batch:
            break
        products.extend(batch)
        if len(batch) < 100:
            break
    return products


def _simzol_special_rows(best, product, page_html, spec):
    title, dest, perks = spec
    text = _simzol_page_text(page_html)
    for v in _simzol_variations(page_html):
        if not v["in_stock"]:
            continue
        attrs = v["attrs"]
        sim_type = next((val for k, val in attrs.items() if "סוג" in k), "eSIM")
        esim = "פיזי" not in sim_type
        days_s = next((val for k, val in attrs.items() if k in ("ימים", "משך")), None)
        vol_s = next((val for k, val in attrs.items() if k == "נפח"), None)
        if days_s:
            m = re.search(r"(\d+)", days_s)
            if m:
                _simzol_add(best, title, dest, None, int(m.group(1)), v["price"], esim, perks)
        elif vol_s:
            m_gb = re.search(r"(\d+(?:\.\d+)?)\s*GB", vol_s, re.I)
            m_days = re.search(r"(?:ל-|למשך\s*)(\d+)\s*(?:ימים|יום)", text)
            if m_gb and m_days:
                _simzol_add(best, title, dest, float(m_gb.group(1)), int(m_days.group(1)),
                            v["price"], esim, perks)


def scrape_simzol_global(_page=None, usd_rate=None):
    """Scrape the Simzol (simzol.co.il) catalog: pure HTTP, ILS prices."""
    from concurrent.futures import ThreadPoolExecutor

    products = _simzol_products()
    if not products:
        if products is not None:
            logger.warning("Simzol: the store API listed no products")
        return []

    todo, best, unmapped = [], {}, []
    for p in products:
        name = (p.get("name") or "").strip()
        if _simzol_skip(p):
            continue
        m_us = _SIMZOL_US_UNL_RE.match(name)
        if m_us:
            price = (p.get("prices") or {}).get("price")
            try:
                _simzol_add(best, "ארצות הברית", "ארצות הברית", None, int(m_us.group(1)),
                            float(price), True, ())
            except (TypeError, ValueError):
                pass
            continue
        todo.append(p)

    def fetch(p):
        try:
            return p, core._esimo_fetch(p["permalink"], timeout=30)
        except Exception as e:
            logger.debug(f"Simzol: {p.get('slug')} fetch failed ({e})")
            return p, None

    failed = 0
    with ThreadPoolExecutor(max_workers=4) as ex:
        for p, page_html in ex.map(fetch, todo):
            if page_html is None:
                failed += 1
                continue
            name = (p.get("name") or "").strip()
            spec = SIMZOL_SPECIAL.get(name)
            if spec:
                _simzol_special_rows(best, p, page_html, spec)
                continue
            tiers = list(_simzol_tiers(page_html))
            dest = _simzol_dest(p)
            if not tiers or not dest:
                unmapped.append(name)
                continue
            note = _simzol_unlimited_note(page_html)
            for gb, days, price in tiers:
                _simzol_add(best, dest, dest, gb, days, price, True,
                            (note,) if gb is None and note else ())
    if failed:
        logger.warning(f"Simzol: {failed} product page(s) failed to load")
    if unmapped:
        logger.warning(f"Simzol: {len(unmapped)} product(s) with no price table and no mapping, "
                       f"e.g. {unmapped[:5]}")
    plans = list(best.values())
    logger.info(f"Simzol: {len(plans)} plans from {len(products)} products")
    return plans
