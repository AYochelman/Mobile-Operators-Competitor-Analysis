"""Intro-price ("מבצע") parsing shared by the domestic scrapers (2026-12-21).

Convention (Golan's since 2026-11, every carrier's since 2026-12-21, operator's
decision): `price` = the REGULAR monthly price, and an intro offer is stored as
`promo_price` + `promo_months`. Until then Cellcom / Partner / We-Com stored the
intro price as `price`, so the competitor board compared two-month prices with
regular ones. The first-year cost (`bill_scan.first_year_cost`, /agent-desk) and
the PlanCard / /mobile-deals promo line already read these two fields.

Pure functions, no scraper import, so the carrier modules and the tests can use
them freely.
"""
import re

_NUM = r"(\d+(?:\.\d+)?)"


def promo_months(text):
    """Length of an intro period in months from Hebrew copy, or None.

    "לחודשיים הראשונים" -> 2, "לשנה הראשונה" -> 12, "למשך 3 חודשים" -> 3,
    "בחודש הראשון" -> 1, "לשנתיים" -> 24."""
    t = (text or "").replace("־", "-")
    m = re.search(r"(\d+)\s*חודשים", t)
    if m:
        return int(m.group(1))
    if "שנתיים" in t:
        return 24
    if "חודשיים" in t:
        return 2
    if re.search(r"\bשנה\b|לשנה|השנה", t):
        return 12
    if re.search(r"חודש\s*(?:ה)?ראשון|החודש הראשון", t):
        return 1
    return None


def after_price(text):
    """The monthly price once the intro ends, or None.

    "ולאחר מכן 59.9 ₪ לחודש", "מהחודש השלישי 35 ש"ח לחודש",
    "49.9 לחודש למנוי מהחודש ה-4"."""
    t = (text or "").replace("־", "-")
    # "<price> לחודש ... מהחודש ה-4": the price comes BEFORE the month word.
    m = re.search(_NUM + r"\s*(?:₪|ש\"ח|ש״ח)?\s*לחודש[^\n\d]{0,20}מה(?:חודש|שנה)", t)
    if m:
        return float(m.group(1))
    # "ולאחר מכן 59.9 ₪" / "מהחודש השלישי 35 ש"ח": the price comes after. The month
    # word must be whole ("ה-4" / "השלישי") so its own digit is never read as a price.
    m = re.search(r"(?:ולאחר מכן|לאחר מכן|אחר כך|מה(?:חודש|שנה)\s+(?:ה-?\d+|[א-ת]+)(?![\d-]))"
                  r"[^\d\n]{0,12}?" + _NUM, t)
    if m:
        return float(m.group(1))
    return None


def apply_promo(plan, intro_price, months, regular):
    """Move an intro offer into promo_price / promo_months, price = regular.

    Applied only when it makes sense (regular above the intro, 1-36 months);
    otherwise the plan is left as it is and False is returned."""
    try:
        intro_price, regular = float(intro_price), float(regular)
    except (TypeError, ValueError):
        return False
    if not months or not (1 <= int(months) <= 36) or regular <= intro_price:
        return False
    plan["price"] = regular
    plan["promo_price"] = intro_price
    plan["promo_months"] = int(months)
    return True
