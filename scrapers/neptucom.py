"""neptucom scraper (extracted from scraper.py).

Extracted from scraper.py by scripts/split_monolith.py (2026-09).
Names defined in scraper.py are referenced as `core.<name>` (late-bound) so
monkeypatching `scraper.<name>` in tests keeps working; scraper.py re-exports
everything defined here.

Rewritten 2026-12-21: until then this returned a static list "last verified April
2026" with a fresh scraped_at on every run, so the catalog drifted unseen (HighWave
69 ₪ had become SurfWave 59 ₪, BreezeWave's roaming went from 12GB to 15GB a year)
and the freshness check could never flag it. It now reads the server-rendered
Elementor cards of neptucom.com/cellular-plans/ (pure HTTP).
"""
import html as _html
import re

import scraper as core  # noqa: E402  (the monolith; imported at its bottom)

logger = core.logger

_NEPTUCOM_URL = "https://neptucom.com/cellular-plans/"
_NEPTUCOM_PDF = "https://neptucom.com/wp-content/uploads/pdfn327/{}.pdf"
_NEPTUCOM_PLAN_PAGE = "https://neptucom.com/{}/"
_NEPTUCOM_UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")

H = 'חו"ל'
_CARD_SPLIT = 'data-elementor-type="loop-item"'
_HEADER_RE = re.compile(r'<div class="wave_header"[^>]*data-availability="([^"]*)"[^>]*>(.*?)</div>', re.S)
_GB_RE = re.compile(r"(\d[\d,]*(?:\.\d+)?)\s*GB", re.I)
_NUM_RE = re.compile(r"(\d[\d,]*)")
_PRICE_RE = re.compile(r"^\d+(?:\.\d+)?$")
_JOIN_FEE_RE = re.compile(r"דמי הצטרפות\s*(\d+(?:\.\d+)?)")


def _strip(fragment):
    """HTML fragment -> clean text lines (block tags become line breaks)."""
    t = re.sub(r"<(script|style)\b.*?</\1>", " ", fragment, flags=re.S | re.I)
    t = re.sub(r"<br\s*/?>|</div>|</p>|</li>|</a>|</h\d>", "\n", t, flags=re.I)
    t = re.sub(r"<[^>]+>", "", t)
    t = _html.unescape(t).replace("\u200b", "").replace("”", '"').replace("“", '"')
    lines = [re.sub(r"\s+", " ", l).strip() for l in t.split("\n")]
    return [l for l in lines if l]


def _num(s):
    m = _NUM_RE.search(s or "")
    return int(m.group(1).replace(",", "")) if m else None


def _parse_card(chunk):
    """One Elementor loop item -> plan dict (without url), or None."""
    hm = _HEADER_RE.search(chunk)
    if not hm:
        return None
    availability = hm.group(1).strip().lower()
    name = "".join(_strip(hm.group(2))).replace(" ", "")
    if not name:
        return None
    if availability and availability != "available":
        logger.info(f"scrape_neptucom: {name} marked {availability!r}, skipped")
        return None
    lines = _strip(chunk[hm.end():])

    price = None
    for i, l in enumerate(lines):
        if _PRICE_RE.match(l) and i + 1 < len(lines) and lines[i + 1].startswith("₪"):
            price = float(l)
            break
    if price is None:
        return None

    # Sections: "בארץ:" ... "בחו"ל:" ... "לתנאי התוכנית" ... trailing notes
    section, home, abroad, notes = None, [], [], []
    for l in lines:
        if l == "בארץ:":
            section = "home"
            continue
        if l == f"ב{H}:":
            section = "abroad"
            continue
        if l.startswith("לתנאי התוכנית"):
            section = "notes"
            continue
        if _PRICE_RE.match(l) or l.startswith("₪"):
            break
        if section == "home":
            home.append(l)
        elif section == "abroad":
            abroad.append(l)
        elif section == "notes":
            notes.append(l)

    data_gb = minutes = None
    extras = []
    for l in home:
        if data_gb is None and _GB_RE.search(l) and "בישראל" in l:
            data_gb = float(_GB_RE.search(l).group(1).replace(",", ""))
            data_gb = int(data_gb) if data_gb.is_integer() else data_gb
        elif minutes is None and "דקות שיחה" in l and "בישראל" in l and H not in l:
            minutes = _num(l)
        else:
            extras.append(l)
    if data_gb is None:
        return None

    has_roaming_data = any(_GB_RE.search(l) for l in abroad)
    for l in abroad:
        extras.append(l if H in l else f"ב{H}: {l}")
    for l in notes:
        fee = _JOIN_FEE_RE.search(l)
        if fee:
            extras.append(f"דמי הצטרפות: {fee.group(1)} ₪")
        elif "VOLTE" in l.upper():
            extras.append("VoLTE ו-WiFi Calling")
        elif not l.startswith("*"):
            extras.append(l)
    if "דור 5" in " ".join(lines):
        extras.insert(0, "תומך דור 5")
    if has_roaming_data:
        extras.append(f"{H} כלול")

    return {"carrier": "neptucom", "plan_name": name, "price": price,
            "data_gb": data_gb, "minutes": minutes,
            "extras": list(dict.fromkeys(extras))}


def _parse_neptucom_html(page_html):
    """Whole cellular-plans page -> plan dicts (cards appear twice: desktop + mobile)."""
    plans, seen = [], set()
    for chunk in page_html.split(_CARD_SPLIT)[1:]:
        p = _parse_card(chunk)
        if p and p["plan_name"] not in seen:
            seen.add(p["plan_name"])
            plans.append(p)
    return plans


def _neptucom_terms_url(name, state):
    """The plan's terms PDF when it exists, else its own page on the site.

    The PDFs follow pdfn327/<Name>.pdf, but a renamed plan has none (SurfWave.pdf
    301s to the home page). After a network error stop checking and keep the PDF
    pattern (offline fixture replay must not wait on every plan)."""
    pdf = _NEPTUCOM_PDF.format(name)
    if state.get("offline"):
        return pdf
    import requests
    try:
        r = requests.head(pdf, timeout=6, allow_redirects=False,
                          headers={"User-Agent": _NEPTUCOM_UA})
    except Exception:
        state["offline"] = True
        return pdf
    return pdf if r.status_code == 200 else _NEPTUCOM_PLAN_PAGE.format(name.lower())


def scrape_neptucom(_page=None):
    """Neptucom plans (neptucom.com) - eSIM-only carrier, roaming included in most plans."""
    import requests
    try:
        r = requests.get(_NEPTUCOM_URL, timeout=30, headers={
            "User-Agent": _NEPTUCOM_UA, "Accept-Language": "he-IL,he;q=0.9"})
        r.raise_for_status()
    except Exception as exc:
        logger.warning(f"scrape_neptucom: fetch failed: {exc}")
        return []
    plans = _parse_neptucom_html(r.text)
    if not plans:
        logger.warning("scrape_neptucom: page fetched but no plan card parsed (layout change?)")
        return []
    state = {}
    for p in plans:
        p["url"] = _neptucom_terms_url(p["plan_name"], state)
    return plans
