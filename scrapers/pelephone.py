"""pelephone scraper (extracted from scraper.py).

Extracted from scraper.py by scripts/split_monolith.py (2026-09).
Names defined in scraper.py are referenced as `core.<name>` (late-bound) so
monkeypatching `scraper.<name>` in tests keeps working; scraper.py re-exports
everything defined here.
"""
import scraper as core  # noqa: E402  (the monolith; imported at its bottom)
import re
logger = core.logger


_PELE_JOIN_URL = "https://www.pelephone.co.il/ds/heb/packages/mobile-packages/join-pelephone-online/"
_PELE_MORE_INFO = "/ds/heb/packages/mobile-packages/join-pelephone-online/more-info/?pid="

# The plan's official name is the heading of its "למידע נוסף" page, right before
# "עיקרי התוכנית" (e.g. "5G Max 2000GB NEXT Plus", "400GB Next"). The page text
# starts with skip links and an inline <style> block, hence the cut at the last "}".
_PELE_TITLE_RE = re.compile(r"([^{}]{2,90}?)\s*עיקרי התוכנית")
# The join page shows its first 3 cards and hides the rest until "show more" is
# clicked (`$(".border_5").eq(3).hide()` ... `.show_more`), so cards 4+ ("5G Max
# 2000GB NEXT" at 54.90 with no roaming, "5G Max 3000GB NEXT Plus") are display:none
# on load but on sale - never filter by visibility. The 54.90 card shares its headline
# with the 59.90 "NEXT Plus" plan (and its analytics label carries " צל"), which is
# why plan names come from the more-info <h1>, not from the headline. Until
# 2026-12-21 it was dropped as a "shadow" card by mistake.


def _pele_clean_title(title):
    """A more-info <h1> -> plan name, or None if it is not a plan title."""
    title = re.sub(r"[\s\u200b]+", " ", title or "").strip()
    # A real title always names the data volume; anything else is page chrome.
    if not re.search(r"\d+\s*GB", title, re.I) or len(title) > 60:
        return None
    return title


def _pele_title_from_info(text):
    """Fallback: the words right before "עיקרי התוכנית" in the page text."""
    m = _PELE_TITLE_RE.search(text or "")
    if not m:
        return None
    words = re.sub(r"\s+", " ", m.group(1)).strip().split(" ")
    # the skip links run straight into the title; keep the trailing words that hold the GB
    for i in range(len(words)):
        cand = _pele_clean_title(" ".join(words[i:]))
        if cand and not re.search(r"[\u0590-\u05ff]", cand):
            return cand
    return None


def _pele_card_lines(inc_groups):
    """`.inc > span` groups (each a list of text lines) -> extras.

    A roaming group arrives as lines ['חו"ל כלול', '3GB גלישה בחו"ל', '40 דקות ו SMS'];
    it is kept as ONE extra so its minutes are never read as domestic minutes."""
    extras = []
    for lines in inc_groups:
        lines = [re.sub(r"[\s\u200b]+", " ", l).strip() for l in lines]
        lines = [l for l in lines if l]
        if not lines:
            continue
        if len(lines) > 1 and 'חו"ל' in lines[0]:
            extras.append(f"{lines[0]}: " + ", ".join(lines[1:]))
        else:
            extras.append(" ".join(lines))
    return list(dict.fromkeys(extras))


def _pele_minutes(extras):
    for e in extras:
        if "דקות" in e and 'חו"ל' not in e:
            return core._parse_minutes(e)
    return None


def _build_pelephone_plans(cards):
    """Card dicts read from the page -> plan dicts. Pure, for tests.

    Each card: {superlative, gb, price, inc: [[lines]], free_apps, title, info, pdf}."""
    plans, seen = [], set()
    for c in cards:
        gb = core._parse_gb(c.get("gb") or "")
        price = core._parse_price(c.get("price") or "")
        if price is None or gb is None:
            continue
        name = (_pele_clean_title(c.get("title"))
                or _pele_title_from_info(c.get("info"))
                or (c.get("superlative") or "").strip()
                or f"{int(gb) if float(gb).is_integer() else gb}GB")
        if name in seen:
            logger.warning(f"scrape_pelephone: duplicate plan name {name!r} ({price}), keeping the first card")
            continue
        seen.add(name)
        extras = _pele_card_lines(c.get("inc") or [])
        fa = (c.get("free_apps") or "").strip()
        if fa and fa not in extras:
            extras.append(fa)
        plans.append({"carrier": "pelephone", "plan_name": name, "price": price,
                      "data_gb": gb, "minutes": _pele_minutes(extras), "extras": extras,
                      "url": c.get("pdf")})
    return plans


def scrape_pelephone(page):
    # domcontentloaded + selector wait: networkidle keeps breaking on carrier sites.
    page.goto(_PELE_JOIN_URL, timeout=45000, wait_until="domcontentloaded")
    page.wait_for_selector(".border_5 .item .price_line", timeout=20000)
    page.wait_for_timeout(1500)
    cards = page.evaluate("""async (moreInfo) => {
        const txt = el => el ? el.innerText.trim() : null;
        const cards = Array.from(document.querySelectorAll('.border_5 .item')).map(card => {
            let pid = null;
            for (const a of card.querySelectorAll('a[href*="pid="]')) {
                const m = a.href.match(/pid=(\\d+)/);
                if (m) { pid = m[1]; break; }
            }
            const onclicks = Array.from(card.querySelectorAll('[onclick]'))
                .map(a => a.getAttribute('onclick') || '').join(' ');
            return {
                pid,
                superlative: txt(card.querySelector('.superlative')),
                gb: txt(card.querySelector('.only_gb')),
                price: txt(card.querySelector('.price_line .c')),
                inc: Array.from(card.querySelectorAll('.mid_white .inc > span')).map(g => {
                    const inner = g.querySelector(':scope > span') || g;
                    return inner.innerText.split('\\n');
                }),
                free_apps: txt(card.querySelector('.free_apps span')),
                onclicks,
            };
        });
        await Promise.all(cards.map(c => !c.pid ? null :
            fetch(moreInfo + c.pid).then(r => r.text()).then(html => {
                const m = html.match(/https?:\\/\\/[^\\s"'<>]+\\.pdf/);
                c.pdf = m ? m[0] : null;
                const d = new DOMParser().parseFromString(html, 'text/html');
                d.querySelectorAll('style,script').forEach(n => n.remove());
                const h1 = d.querySelector('h1');
                c.title = h1 ? h1.innerText.trim() : null;
                c.info = (d.body.innerText || '').replace(/\\s+/g, ' ').slice(0, 600);
            }).catch(() => null)));
        return cards;
    }""", _PELE_MORE_INFO)
    return _build_pelephone_plans(cards)


# Pelephone roaming terms: each card's "מידע נוסף" modal (more-info/?socId=<id>) embeds the
# plan-specific "לתנאי החבילה והתוכנית" link (class icn_pack) → /abroad/terms/<slug>/ page.
# This regex pulls that exact URL — anchored on the "לתנאי" anchor text so it ignores the
# recurring nav/footer terms link that also appears on the page. Lets terms_url auto-populate
# for every present/future roaming plan (replaces the hardcoded PLAN_DETAILS_PDFS.pelephone map).
_PELE_ABROAD_TERMS_RE = re.compile(
    r'(https?://[^"\'\\<>\s]+/abroad/terms[^"\'\\<>\s]*)[^>]*?>\s*'
    "לתנאי"  # 'לתנאי' — start of "לתנאי החבילה והתוכנית"
)


# Manual corrections for auto-captured terms links. Pelephone clones a new plan's
# "מידע נוסף" page from an old plan's and sometimes leaves the old "לתנאי" link in
# place ABOVE the right one, so the first regex hit is wrong (מונדיאל 2026's page
# leads with חו"ל משפחתית's Family-Travel-Package link). Verified correct URL wins.
_PELE_ABROAD_TERMS_OVERRIDES = {
    "מונדיאל 2026": "https://www.pelephone.co.il/DigitalSite/heb/abroad/terms/mondial/",
}


def scrape_pelephone_abroad(page):
    page.goto("https://www.pelephone.co.il/digitalsite/heb/abroad/packages/",
              timeout=40000, wait_until="load")
    page.wait_for_timeout(3000)
    # The cookie-notice bar (.wrap_cookies-consent) sits over the "more packages"
    # button and swallowed every click from 2026-09-21 (30s timeout -> 0 plans for a
    # month). Drop the overlay instead of clicking its "הבנתי", and click through JS
    # so any other sticky bar can't intercept it either.
    page.evaluate("() => document.querySelectorAll('.wrap_cookies-consent').forEach(e => e.remove())")
    more_btn = page.query_selector(".btn_more_packs.more_show")
    if more_btn and more_btn.is_visible():
        more_btn.evaluate("el => el.click()")
        page.wait_for_timeout(1500)
    plans = []
    seen = set()
    soc_map = {}   # plan name → socId (from each card's "מידע נוסף" link)
    for card in page.query_selector_all(".package"):
        ttl_el = card.query_selector(".ttl")
        if not ttl_el:
            continue
        period_el = ttl_el.query_selector(".period")
        price_el  = ttl_el.query_selector(".price")
        period_text = period_el.inner_text().strip() if period_el else ""
        price_text  = price_el.inner_text().strip()  if price_el  else ""
        ttl_text = ttl_el.inner_text().strip()
        raw_name = ttl_text.replace(period_text, "").replace(price_text, "").replace("להזמנה", "").replace("›", "")
        raw_name = re.sub(r'₪\d+', '', raw_name)   # strip crossed-out prices like ₪319
        name = re.sub(r'\s+', ' ', raw_name).strip()
        price = core._parse_price(price_text)
        days  = core._parse_days(period_text)
        gb_el  = card.query_selector(".data .g_d_s .g")
        min_el = card.query_selector(".data .g_d_s .d")
        sms_el = card.query_selector(".data .g_d_s .s")
        gb      = core._parse_gb(gb_el.inner_text())       if gb_el  else None
        # Fallback: MB-tier plans store value elsewhere; search entire .data block
        if gb is None:
            data_el = card.query_selector(".data")
            if data_el:
                gb = core._parse_gb(data_el.inner_text())
        minutes = core._parse_minutes(min_el.inner_text()) if min_el else None
        sms     = core._parse_sms(sms_el.inner_text())     if sms_el else None
        extras = []
        for e_el in card.query_selector_all(".data .free_app"):
            t = e_el.inner_text().strip()
            if t:
                extras.append(t)
        if not name:
            continue
        # socId drives the per-plan terms link — resolved in one batch after the loop
        soc_id = None
        info_a = card.query_selector('a[href*="more-info/?socId="]')
        if info_a:
            m_soc = re.search(r'socId=(\d+)', info_a.get_attribute("href") or "")
            if m_soc:
                soc_id = m_soc.group(1)
        key = (name, days, price)
        if key in seen:
            continue
        seen.add(key)
        plans.append({"carrier": "pelephone", "plan_name": name, "price": price,
                      "days": days, "data_gb": gb, "minutes": minutes,
                      "sms": sms, "extras": extras, "_soc": soc_id})

    # ── Auto-capture terms_url (the "עיקרי התוכנית" link) per plan ───────────
    # Each plan's "מידע נוסף" modal embeds its "לתנאי החבילה והתוכנית" link. Fetch all
    # more-info pages in-page (reuses the browser session — anti-bot-safe) and map
    # socId→terms_url, so every present/future roaming plan resolves automatically.
    soc_ids = sorted({p["_soc"] for p in plans if p.get("_soc")})
    terms_by_soc = {}
    if soc_ids:
        try:
            raw = page.evaluate("""async (socIds) => {
                const out = {};
                await Promise.all(socIds.map(soc =>
                    fetch('/digitalsite/heb/abroad/more-info/?socId=' + soc + '&mode=open')
                        .then(r => r.text()).then(html => { out[soc] = html; })
                        .catch(() => { out[soc] = ''; })
                ));
                return out;
            }""", soc_ids)
            for soc, html in (raw or {}).items():
                # A more-info page can carry a leftover terms link from the plan it
                # was CMS-cloned from (e.g. מונדיאל 2026's page leads with חו"ל
                # משפחתית's link before its own). Log multi-link pages so clone
                # leftovers surface; overrides below pin the correct URL.
                found = list(dict.fromkeys(m.group(1) for m in _PELE_ABROAD_TERMS_RE.finditer(html or "")))
                if found:
                    terms_by_soc[str(soc)] = found[0]
                    if len(found) > 1:
                        logger.warning(f"scrape_pelephone_abroad: socId {soc} has {len(found)} distinct terms links {found} — possible CMS clone leftover, verify/override")
        except Exception as exc:
            logger.warning(f"scrape_pelephone_abroad: terms capture failed: {exc}")
    for p in plans:
        auto = terms_by_soc.get(str(p.pop("_soc", None)))
        p["terms_url"] = _PELE_ABROAD_TERMS_OVERRIDES.get(p["plan_name"], auto)
    return plans

# -- Own browser session for pelephone.co.il (same pattern as scrapers/mobile019.py) --
_PELE_UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")

_parse_pelephone = scrape_pelephone
_parse_pelephone_abroad = scrape_pelephone_abroad


def _pelephone_session(parse_fn):
    from playwright_stealth import Stealth
    with Stealth().use_sync(core.sync_playwright()) as pw:
        browser = pw.chromium.launch(
            headless=True, args=["--disable-blink-features=AutomationControlled"])
        try:
            ctx = browser.new_context(user_agent=_PELE_UA, locale="he-IL",
                                      viewport={"width": 1366, "height": 900})
            return parse_fn(ctx.new_page())
        finally:
            browser.close()


def scrape_pelephone(_page=None):
    return _pelephone_session(_parse_pelephone)


def scrape_pelephone_abroad(_page=None):
    return _pelephone_session(_parse_pelephone_abroad)
