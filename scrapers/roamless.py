"""Roamless scraper (roamless.com, added 2026-12-20).

Pure HTTP, one request. The storefront (Next.js) loads its whole catalogue from a
public, auth-free JSON endpoint of its own API - the same document the
/destinations page embeds in its React-Query state:

    GET https://api.roamless.com/account/v2/destinations/default-destinations?platform=WEB

payload.destinations = 203 countries + 8 regions (destinationType COUNTRY / REGION),
each with alpha2Code (regions: RGER, RGAS, ... RGGL), currencyCode USD and
data[0] (customerType "RWR") holding:
  - rate                pay-as-you-go price per GB (credits) - NOT a package, skipped
  - plans[]             fixed Data Plans: rate (USD), dataCapGb, expirationDays (30)
  - unlimited[]         day bands {minDays, maxDays, gbRate, unlimitedWindowSizeGB,
                        throttleSpeedMbps}. gbRate is the price per GB of the DAILY
                        full-speed window: the site shows per day =
                        round(gbRate*100) * window / 100 and total = per day x days
                        (JS on the product page, 2026-12-20). Bands run 1-2 .. 46-90
                        days; we store ROAMLESS_UNLIMITED_DAYS only, like GigSky.
A region also carries availableDestinations (ISO2 list) = the countries the bundle
covers; ROAMLESS_REGION_MAP in globalCountries.js mirrors those lists in Hebrew -
regenerate it from this endpoint, never by hand.
"""
import scraper as core  # noqa: E402  (the monolith; imported at its bottom)
logger = core.logger

ROAMLESS_API_URL = ("https://api.roamless.com/account/v2/destinations/"
                    "default-destinations?platform=WEB")
_ROAMLESS_UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")

# ISO2 -> canonical Hebrew destination. VenterraSIM's map already extends eSIMo's;
# these are the codes Roamless sells that neither does.
ROAMLESS_CODE_TO_HEBREW = {
    "BI": "בורונדי",
    "KK": "קפריסין הצפונית",      # Roamless' own code for Northern Cyprus
    "MP": "איי מריאנה הצפוניים",
    "NC": "קלדוניה החדשה",
    "ST": "סאו טומה ופרינסיפה",
    "SX": "סנט מארטן",            # Dutch side; _DEST_NORM folds it into סן מרטן
    "TL": "טימור לסטה",
}

# Not ingested on purpose: Palestine (GigSky / eSIM Genius precedent - db._DEST_NORM
# would fold it into ישראל, listing Jawwal 2G prices as Israel plans).
ROAMLESS_SKIP_CODES = {"PS"}

# Region code -> (plan_name title, canonical extras[0] destination)
ROAMLESS_REGIONS = {
    "RGER": ("אירופה", "אירופה"),
    "RGAS": ("אסיה ואוקיאניה", "אסיה ואוקיאניה"),
    "RGAF": ("אפריקה", "אפריקה"),
    "RGME": ("המזרח התיכון", "המזרח התיכון"),
    "RGNA": ("צפון אמריקה", "צפון אמריקה"),
    "RGLA": ("אמריקה הלטינית", "אמריקה הלטינית"),
    "RGCR": ("קריביים", "קריביים"),
    "RGGL": ("גלובלי", "גלובלי"),
}

# Durations stored for the per-day-priced Unlimited plan (same set as GigSky).
ROAMLESS_UNLIMITED_DAYS = (1, 3, 5, 7, 10, 15, 20, 30)


def _roamless_code_hebrew(code):
    from scrapers.venterrasim import VENTERRA_CODE_TO_HEBREW
    return ROAMLESS_CODE_TO_HEBREW.get(code) or VENTERRA_CODE_TO_HEBREW.get(code)


def _roamless_gb_str(gb):
    if gb < 1:
        return f"{int(round(gb * 1024))}MB"
    return f"{int(gb)}GB" if gb == int(gb) else f"{gb:g}GB"


def _roamless_unlimited_offers(bands):
    """[(days, usd_total, window_gb, throttle_mbps)] for ROAMLESS_UNLIMITED_DAYS,
    priced exactly as the product page does (cents of gbRate x window x days)."""
    out = []
    for days in ROAMLESS_UNLIMITED_DAYS:
        band = next((b for b in bands or []
                     if (b.get("minDays") or 0) <= days <= (b.get("maxDays") or 0)), None)
        if not band:
            continue
        try:
            cents = round(100 * float(band.get("gbRate") or 0))
            window = float(band.get("unlimitedWindowSizeGB") or 0)
        except (TypeError, ValueError):
            continue
        if cents <= 0 or window <= 0:
            continue
        total = round(cents * window * days) / 100
        out.append((days, total, window, band.get("throttleSpeedMbps")))
    return out


def _roamless_speed_note(window, mbps):
    w = f"{window:g}GB"
    if mbps:
        m = float(mbps)
        speed = f"{m:g}Mbps" if m >= 1 else f"{int(round(m * 1000))}kbps"
        return f"מהירות מלאה ל-{w} ביום, אחר כך {speed}"
    return f"מהירות מלאה ל-{w} ביום"


def parse_roamless_catalog(payload, usd_rate):
    """Plan dicts from the default-destinations payload (pure, tested offline)."""
    plans, seen, unmapped = [], set(), set()
    for d in (payload or {}).get("destinations") or []:
        code = (d.get("alpha2Code") or "").strip().upper()
        if code in ROAMLESS_SKIP_CODES:
            continue
        if (d.get("currencyCode") or "USD").upper() != "USD":
            unmapped.add(f"{code}:{d.get('currencyCode')}")
            continue
        if (d.get("destinationType") or "").upper() == "REGION":
            td = ROAMLESS_REGIONS.get(code)
            if not td:
                unmapped.add(f"{code}={d.get('destination')}")
                continue
            title, dest = td
        else:
            dest = _roamless_code_hebrew(code)
            if not dest:
                unmapped.add(f"{code}={d.get('destination')}")
                continue
            title = dest

        data = next((x for x in d.get("data") or [] if x.get("customerType") == "RWR"),
                    None) or ((d.get("data") or [None])[0]) or {}

        def _add(plan_name, usd, data_gb, days, extras):
            if plan_name in seen:   # UNIQUE(carrier, plan_name)
                return
            seen.add(plan_name)
            plans.append(core._make_global_plan(
                "roamless", plan_name, round(usd * usd_rate, 2), "USD", usd,
                data_gb=data_gb, days=days, esim=True, extras=extras,
            ))

        for p in data.get("plans") or []:
            try:
                gb = float(p.get("dataCapGb") or 0)
                usd = float(p.get("rate") or 0)
                days = int(p.get("expirationDays") or p.get("fixPlanDays") or 0)
            except (TypeError, ValueError):
                continue
            if gb <= 0 or usd <= 0 or days <= 0:
                continue
            day_unit = "יום" if days == 1 else "ימים"
            _add(f"{title} – {_roamless_gb_str(gb)} – {days} {day_unit}",
                 usd, gb, days, [dest])

        for days, usd, window, mbps in _roamless_unlimited_offers(data.get("unlimited")):
            day_unit = "יום" if days == 1 else "ימים"
            _add(f"{title} – ללא הגבלה – {days} {day_unit}", usd, None, days,
                 [dest, _roamless_speed_note(window, mbps)])
    if unmapped:
        logger.warning(f"Roamless: skipped unmapped destinations {sorted(unmapped)}")
    return plans


def scrape_roamless_global(_page=None, usd_rate=None):
    """Scrape the full Roamless catalog (countries + regions + global) - pure HTTP."""
    import requests
    if usd_rate is None:
        usd_rate = core._get_usd_to_ils()
    try:
        r = requests.get(ROAMLESS_API_URL, timeout=40,
                         headers={"User-Agent": _ROAMLESS_UA, "Accept": "application/json"})
        r.raise_for_status()
        payload = (r.json() or {}).get("payload") or {}
    except Exception as exc:
        logger.warning(f"Roamless scraper failed: {exc}")
        return []
    plans = parse_roamless_catalog(payload, usd_rate)
    logger.info(f"Roamless: {len(plans)} plans from "
                f"{len(payload.get('destinations') or [])} destinations")
    return plans
