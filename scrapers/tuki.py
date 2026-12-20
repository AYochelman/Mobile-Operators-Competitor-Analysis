"""tuki scraper (extracted from scraper.py).

Extracted from scraper.py by scripts/split_monolith.py (2026-09).
Names defined in scraper.py are referenced as `core.<name>` (late-bound) so
monkeypatching `scraper.<name>` in tests keeps working; scraper.py re-exports
everything defined here.
"""
import scraper as core  # noqa: E402  (the monolith; imported at its bottom)
logger = core.logger


_TUKI_API = "https://www.tuki-esim.co.il/ds/api/globalsim/data/?lcid=1037&pageControlId=21412"

# Multi-country zone (API English name) -> the Hebrew region label already stored
# in global_plans, so plan_name keys and their price history carry over.
TUKI_ZONE_TO_HEBREW = {
    "Africa":            "אפריקה",                                      # אפריקה
    "Asia":              "אסיה",                                              # אסיה
    "Central America":   "אמריקה הלטינית",          # אמריקה הלטינית
    "Europe-multi-IMSI": "אירופה",                                      # אירופה
    "GLOBAL":            "גלובלי",                                      # גלובלי
    "North America":     "צפון אמריקה",                    # צפון אמריקה
    "Oceania":           "אוקיאניה",                                # אוקיאניה
    "South America":     "אמריקה הדרומית",          # אמריקה הדרומית
}


# Unlimited packages (2026-12-20): Tuki started selling "ללא הגבלה" packages
# (e.g. United States). Every reader below used to skip a package whose
# gigaDataByte was not a positive number, so they never reached the DB.
# The API shape of those packages could not be read from the cloud session
# (Incapsula), so detection is deliberately strict: an explicit "unlimited"
# flag field, an "unlimited" word in the data field itself, a >= 9999 GB
# sentinel (the domestic convention), or - only when there is no data figure
# at all - an "unlimited" word in the package's own text. Anything else with
# no data figure is skipped and LOGGED with its fields, so the next scrape on
# the box shows what the API sends (scripts/tuki_dump.py prints it on demand).
_TUKI_UNLIMITED_WORDS = ("\u05dc\u05dc\u05d0 \u05d4\u05d2\u05d1\u05dc\u05d4",  # ללא הגבלה
                         "\u05d1\u05dc\u05ea\u05d9 \u05de\u05d5\u05d2\u05d1\u05dc",  # בלתי מוגבל
                         "unlimited", "\u221e")
_TUKI_FALSY = (None, False, 0, "", "0", "false", "False", "no")


def _tuki_says_unlimited(value):
    return isinstance(value, str) and any(w in value.lower() for w in _TUKI_UNLIMITED_WORDS)


def _tuki_package_gb(pkg):
    """(data_gb, ok) for one API package: GB as a number, None = unlimited.

    ok=False means the package has no usable data figure and must be skipped.
    """
    for key, val in pkg.items():
        if "unlimit" in str(key).lower() and val not in _TUKI_FALSY:
            return None, True
    raw = pkg.get("gigaDataByte")
    if _tuki_says_unlimited(raw):
        return None, True
    try:
        gb = float(raw or 0)
    except (ValueError, TypeError):
        gb = 0.0
    if gb >= 9999:
        return None, True
    if gb > 0:
        return gb, True
    if any(_tuki_says_unlimited(v) for v in pkg.values()):
        return None, True
    return None, False


def _tuki_log_skipped(skipped, where):
    """One warning per run with a sample of the packages that had no data figure."""
    if not skipped:
        return
    import json as _json
    sample = _json.dumps(skipped[0], ensure_ascii=False)[:600]
    logger.warning(f"Tuki {where}: skipped {len(skipped)} package(s) with no data figure "
                   f"(not recognised as unlimited). First one: {sample}")


def _tuki_tier_name(gb):
    """The data part of a plan name: '10GB' or 'ללא הגבלה' (same wording as 7G)."""
    return "\u05dc\u05dc\u05d0 \u05d4\u05d2\u05d1\u05dc\u05d4" if gb is None else f"{gb:g}GB"


def _tuki_fetch_data():
    """Tuki's whole catalog in one public JSON(P) document: countries, zones, packages."""
    import urllib.request, json as _json
    ua = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124"
    req = urllib.request.Request(_TUKI_API, headers={"User-Agent": ua})
    raw = urllib.request.urlopen(req, timeout=30).read().decode("utf-8")
    # Response is a JS assignment: datasource.globalsimData={...}
    return _json.loads(raw.split("=", 1)[1])


def _tuki_zone_packages(data):
    """{Hebrew region: {(gb, days): usd}} for the multi-country zones of the API."""
    out = {}
    unknown = []
    skipped = []
    for zone in data.get("zones", []):
        if len(zone.get("countries") or []) < 2 or zone.get("isHide"):
            continue
        heb = TUKI_ZONE_TO_HEBREW.get(zone.get("name"))
        if not heb:
            unknown.append(zone.get("name"))
            continue
        tiers = {}
        for pkg in data.get("packages", []):
            if pkg.get("locationZoneId") != zone.get("id"):
                continue
            gb, ok = _tuki_package_gb(pkg)
            try:
                days = int(pkg.get("validityPeriodDays") or 0)
                usd = float(pkg.get("price") or 0)
            except (ValueError, TypeError):
                continue
            if not ok:
                skipped.append(pkg)
                continue
            if days > 0 and usd > 0:
                if gb is not None and gb == int(gb):
                    gb = int(gb)
                key = (gb, days)
                # Two unlimited packages of the same length (e.g. different
                # speed caps) would share one plan name: keep the cheaper.
                if key not in tiers or usd < tiers[key]:
                    tiers[key] = usd
        if tiers:
            out[heb] = tiers
    _tuki_log_skipped(skipped, "zones")
    if unknown:
        logger.warning(f"Tuki: unmapped zones {unknown} - add them to TUKI_ZONE_TO_HEBREW")
    return out


def _tuki_regions_live():
    """Live zone price table, or the last-known static one if the API is down."""
    try:
        live = _tuki_zone_packages(_tuki_fetch_data())
        if live:
            return live, True
        logger.warning("Tuki: API returned no zone packages - using the static table")
    except Exception as e:
        logger.warning(f"Tuki zones API failed ({e}) - using the static table")
    return TUKI_REGIONS, False


def scrape_tuki_global(page, usd_rate):
    """Tuki's GLOBAL zone as the "Tuki Global" rows (139-country coverage card).

    Read from the catalog API since 2026-11: the Playwright scrape of the
    regional-packages page returned 0 cards on some runs (17:00 on 2026-11-12),
    leaving these rows to age. `page` is unused and kept for the call signature.
    """
    regions, _live = _tuki_regions_live()
    plans = []
    for (gb, days), usd_val in regions.get("גלובלי", {}).items():  # גלובלי
        tier = "Unlimited" if gb is None else f"{gb:g}GB"
        plans.append(core._make_global_plan(
            "tuki", f"Tuki Global {tier} {days}d", round(usd_val * usd_rate, 2), "USD", usd_val,
            None if gb is None else float(gb), days, extras=["139 מדינות", "eSIM בלבד"]
        ))
    logger.info(f"Tuki global: {len(plans)} plans")
    return plans


# Fallback only (API down). Last synced with the API 2026-11-12: Tuki dropped the
# 2GB/15-day tier everywhere on 2026-10-25, but this table kept emitting it for
# two more weeks as plans nobody could buy.
TUKI_REGIONS = {
    "אוקיאניה": {  # אוקיאניה
        (1, 7): 12.0, (3, 30): 33.0, (5, 30): 46.5, (10, 30): 69.3, (20, 30): 115.5,
    },
    "אירופה": {  # אירופה
        (1, 7): 5.0, (3, 30): 13.0, (5, 30): 20.0, (10, 30): 37.0, (20, 30): 49.0, (50, 90): 100.0, (100, 180): 185.0,
    },
    "אמריקה הדרומית": {  # אמריקה הדרומית
        (1, 7): 15.0, (3, 30): 39.0, (5, 30): 60.0,
    },
    "אמריקה הלטינית": {  # אמריקה הלטינית (Central/Caribbean)
        (1, 7): 6.5, (3, 30): 17.0, (5, 30): 25.5, (10, 30): 46.0, (20, 30): 65.0,
    },
    "צפון אמריקה": {  # צפון אמריקה
        (1, 7): 6.5, (3, 30): 17.0, (5, 30): 25.5, (10, 30): 46.0,
    },
    "אסיה": {  # אסיה
        (1, 7): 5.0, (3, 30): 13.0, (5, 30): 20.0, (10, 30): 37.0, (20, 30): 49.0, (50, 90): 100.0, (100, 180): 185.0,
    },
    "אפריקה": {  # אפריקה
        (1, 30): 27.0, (3, 30): 59.0,
    },
    "גלובלי": {  # גלובלי
        (1, 7): 9.0, (3, 30): 24.0, (5, 60): 35.0, (10, 180): 59.0, (20, 365): 69.0,
    },
}


def scrape_tuki_regions(page, usd_rate):
    """Tuki regional eSIM plans (USD) from the catalog API's multi-country zones."""
    all_plans = []
    regions, live = _tuki_regions_live()
    for region_heb, plans_data in regions.items():
        for (gb, days), price_usd in plans_data.items():
            price_ils = round(price_usd * usd_rate, 2)
            plan_name = f"{region_heb} – {_tuki_tier_name(gb)} – {days} ימים"
            all_plans.append(core._make_global_plan(
                "tuki", plan_name, price_ils, "USD", price_usd,
                data_gb=gb, days=days, esim=True, extras=[region_heb]
            ))
    logger.info(f"Tuki regions: {len(all_plans)} plans from {len(regions)} regions ({'API' if live else 'static table'})")
    return all_plans


def scrape_tuki_local(page, usd_rate):
    """Scrape Tuki per-country eSIM plans via their JSON API."""
    all_plans = []

    try:
        data = _tuki_fetch_data()

        countries = data.get("countries", [])
        packages = data.get("packages", [])

        # Build package lookup by id
        pkg_by_id = {p["id"]: p for p in packages}
        by_name = {}
        skipped = []

        # Normalize country names to match other providers
        _tuki_name_fix = {
            "\u05d0\u05d9\u05d9 \u05d1\u05d4\u05d0\u05de\u05d4": "\u05d0\u05d9\u05d9 \u05d4\u05d1\u05d4\u05d0\u05de\u05d4",  # איי בהאמה -> איי הבהאמה
            "\u05d0\u05d9\u05d9 \u05d4\u05d1\u05ea\u05d5\u05dc\u05d4 \u05d4\u05d1\u05e8\u05d9\u05d8\u05d9\u05d9\u05dd": "\u05d0\u05d9\u05d9 \u05d4\u05d1\u05ea\u05d5\u05dc\u05d4 (\u05d1\u05e8\u05d9\u05d8\u05e0\u05d9\u05d4)",  # איי הבתולה (בריטניה) -> איי הבתולה (בריטניה)
            "\u05d0\u05d9\u05d9 \u05d4\u05d1\u05ea\u05d5\u05dc\u05d4 \u05d4\u05d0\u05de\u05e8\u05d9\u05e7\u05e0\u05d9\u05dd": "\u05d0\u05d9\u05d9 \u05d4\u05d1\u05ea\u05d5\u05dc\u05d4 (\u05d0\u05e8\u05d4\"\u05d1)",  # איי הבתולה האמריקנים -> איי הבתולה (ארה"ב)
            "\u05e0\u05d5\u05e8\u05d5\u05d5\u05d2\u05d9\u05d4": "\u05e0\u05d5\u05e8\u05d1\u05d2\u05d9\u05d4",  # נורווגיה -> נורבגיה
            "\u05e9\u05d5\u05d5\u05d3\u05d9\u05d4": "\u05e9\u05d1\u05d3\u05d9\u05d4",  # שוודיה -> שבדיה
            "\u05e9\u05d5\u05d5\u05d9\u05d9\u05e5": "\u05e9\u05d5\u05d5\u05d9\u05e5",  # שווייץ -> שוויץ
            "\u05d0\u05d9\u05d7\u05d5\u05d3 \u05d4\u05d0\u05de\u05d9\u05e8\u05d5\u05d9\u05d5\u05ea \u05d4\u05e2\u05e8\u05d1\u05d9\u05d5\u05ea": "\u05d0\u05d9\u05d7\u05d5\u05d3 \u05d4\u05d0\u05de\u05d9\u05e8\u05d5\u05d9\u05d5\u05ea",  # איחוד האמירויות -> איחוד האמירויות
            "\u05d0\u05d9\u05d9 \u05d8\u05d5\u05e8\u05e7 \u05d5\u05e7\u05d9\u05d9\u05e7\u05d5\u05e1": "\u05d0\u05d9\u05d9 \u05d8\u05d5\u05e8\u05e7\u05e1 \u05d5\u05e7\u05d0\u05d9\u05e7\u05d5\u05e1",  # איי טורק וקייקוס -> איי טורקס וקאיקוס
            "\u05d0\u05d9\u05d9 \u05d8\u05d5\u05e8\u05e7\u05e1 \u05d5\u05e7\u05d9\u05d9\u05e7\u05d5\u05e1": "\u05d0\u05d9\u05d9 \u05d8\u05d5\u05e8\u05e7\u05e1 \u05d5\u05e7\u05d0\u05d9\u05e7\u05d5\u05e1",  # איי טורקס וקייקוס -> איי טורקס וקאיקוס
            "\u05d0\u05d9\u05d9 \u05d8\u05e8\u05e7\u05e1 \u05d5\u05e7\u05d9\u05d9\u05e7\u05d5\u05e1": "\u05d0\u05d9\u05d9 \u05d8\u05d5\u05e8\u05e7\u05e1 \u05d5\u05e7\u05d0\u05d9\u05e7\u05d5\u05e1",  # איי טרקס וקייקוס -> איי טורקס וקאיקוס
        }
        for country in countries:
            raw_name = country.get("nameHeb", "").strip()
            country_heb = _tuki_name_fix.get(raw_name, raw_name)
            pkg_ids = country.get("countryPackagesIds", [])
            if not country_heb or not pkg_ids:
                continue

            for pid in pkg_ids:
                pkg = pkg_by_id.get(pid)
                if not pkg:
                    continue
                gb, ok = _tuki_package_gb(pkg)
                try:
                    days = int(pkg.get("validityPeriodDays", 30))
                    price_usd = float(pkg.get("price", 0))
                except (ValueError, TypeError):
                    continue
                if not ok:
                    skipped.append(pkg)
                    continue
                if price_usd <= 0:
                    continue

                if gb is None:
                    tier = _tuki_tier_name(None)
                else:
                    tier = f"{int(gb)}GB"   # unchanged key format for the GB tiers
                plan_name = f"{country_heb} \u2013 {tier} \u2013 {days} \u05d9\u05de\u05d9\u05dd"
                prev = by_name.get(plan_name)
                if prev is not None and prev["original_price"] <= price_usd:
                    continue  # same name twice (e.g. two unlimited speed caps): keep the cheaper
                price_ils = round(price_usd * usd_rate, 2)
                by_name[plan_name] = core._make_global_plan(
                    "tuki", plan_name, price_ils, "USD", price_usd,
                    data_gb=gb, days=days, esim=True, extras=[country_heb]
                )

        all_plans = list(by_name.values())
        _tuki_log_skipped(skipped, "local")
        unlimited = sum(1 for p in all_plans if p["data_gb"] is None)
        logger.info(f"Tuki local: {len(all_plans)} per-country plans ({unlimited} unlimited) "
                    f"from {len(countries)} countries")
    except Exception as e:
        logger.error(f"Tuki local API failed: {e}", exc_info=True)

    return all_plans
