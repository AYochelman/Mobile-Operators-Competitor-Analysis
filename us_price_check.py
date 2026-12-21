"""Weekly freshness check of the hand-kept US plan catalog (data/us_plans.json).

US carriers change prices and promos every few weeks, and the catalog is typed
in by hand, so nothing tells us when a listed price stopped being true. Every
Monday this check:

  1. fetches each plan's source_url (one request per distinct URL),
  2. collects every dollar amount on the page ("$25", "$25/mo", "$ 30.00"),
  3. flags a plan whose catalog price (1-line price, plus intro / regular price
     when set) is NOT among them, with or without its AutoPay discount - the
     carrier probably changed it,
     A plan whose page prints the 1-line price differently (e.g. Verizon shows
     it after a $15/line switch promo: $30 instead of the catalog's $45) can
     set `page_price` to that printed number; either one then counts as found,
  4. flags a plan not re-verified for STALE_DAYS days,

and sends one Telegram summary. It changes nothing: the operator checks the
page, fixes data/us_plans.json (and its verified_at), runs
`python seed_us_plans.py`, and rebuilds the standalone site.

Pages that cannot be read over plain HTTP (403 bot walls, JavaScript-only
prices) get a second try in one headless Chromium session (fetch_browser):
T-Mobile, Mint and Tello answer 403 to requests but render fine in a browser
(verified 2026-12-07). A page that fails both ways (Consumer Cellular sits
behind a Cloudflare challenge) is reported as "could not check", never as OK -
it needs a manual look. The browser step never tries to get past a challenge.
The previous run's price set per URL is kept in data/us_price_check_state.json,
so "this page's prices changed since last week" is reported too.

    python us_price_check.py              # print the report
    python us_price_check.py --notify     # and send it to Telegram
    python us_price_check.py --no-browser # plain HTTP only
"""
import argparse
import html as _html
import json
import os
import re
import time
from datetime import date, datetime, timezone

import us_plans

HERE = os.path.dirname(os.path.abspath(__file__))
STATE_PATH = os.path.join(HERE, "data", "us_price_check_state.json")
STALE_DAYS = 45
TIMEOUT = 20
BROWSER_TIMEOUT_MS = 45000
BROWSER_SETTLE_MS = 6000  # prices render client-side after DOMContentLoaded
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")

_PRICE_RE = re.compile(r"\$\s?(\d{1,3}(?:\.\d{1,2})?)(?!\d)")
_TAG_RE = re.compile(r"<[^>]+>")
_SCRIPTISH_RE = re.compile(r"<(style|noscript)\b.*?</\1>", re.S | re.I)


def page_prices(text):
    """Every dollar amount in a page (HTML or text), as a set of floats.
    Script blocks are KEPT: many carrier pages ship their prices in an embedded
    JSON state, not in the visible markup."""
    t = _SCRIPTISH_RE.sub(" ", text)
    t = _html.unescape(_TAG_RE.sub(" ", t))
    # "$25<sup>.00</sup>" and "$<span>25</span>" become "$ 25 .00" after tag removal
    t = re.sub(r"(\d)\s+\.(\d)", r"\1.\2", t)
    return {round(float(m), 2) for m in _PRICE_RE.findall(t)}


def expected_prices(plan):
    """The catalog prices that should appear on the plan's page."""
    out = {}
    p1 = (plan.get("price_by_lines") or {}).get("1")
    if isinstance(p1, (int, float)):
        out["1-line price"] = round(float(p1), 2)
    for key, label in (("intro_price", "intro price"), ("regular_price", "regular price")):
        v = plan.get(key)
        if isinstance(v, (int, float)):
            out[label] = round(float(v), 2)
    if isinstance(plan.get("upfront_total"), (int, float)):
        out["upfront total"] = round(float(plan["upfront_total"]), 2)
    return out


def _matches(value, found):
    # $25 on the page also matches a catalog 25.0; allow a cent of rounding
    return any(abs(value - f) < 0.011 for f in found)


def fetch(url, session=None):
    """(ok, text_or_reason)."""
    import requests
    s = session or requests
    try:
        r = s.get(url, timeout=TIMEOUT, headers={"User-Agent": UA, "Accept-Language": "en-US,en;q=0.9"})
    except Exception as e:  # noqa: BLE001 - any network failure is "could not check"
        return False, type(e).__name__
    if r.status_code != 200:
        return False, f"HTTP {r.status_code}"
    return True, r.text


def _is_challenge(title):
    t = (title or "").lower()
    return "just a moment" in t or "attention required" in t or "access denied" in t


def fetch_browser(urls):
    """{url: (ok, html_or_reason)} for pages plain HTTP could not read, loaded in
    ONE headless Chromium session. `domcontentloaded` + a fixed settle, not
    `networkidle` (carrier pages never go idle, see CLAUDE.md). A bot-wall
    challenge page is a failure; nothing here tries to get past it."""
    if not urls:
        return {}
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return {u: (False, "browser unavailable (playwright not installed)") for u in urls}
    out = {}
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True)
            ctx = browser.new_context(user_agent=UA, locale="en-US",
                                      viewport={"width": 1366, "height": 900})
            for url in urls:
                page = ctx.new_page()
                try:
                    resp = page.goto(url, wait_until="domcontentloaded", timeout=BROWSER_TIMEOUT_MS)
                    page.wait_for_timeout(BROWSER_SETTLE_MS)
                    status = resp.status if resp else None
                    if _is_challenge(page.title()):
                        out[url] = (False, f"bot-wall challenge in the browser too (HTTP {status})")
                    elif status and status >= 400:
                        out[url] = (False, f"HTTP {status} in the browser too")
                    else:
                        out[url] = (True, page.content())
                except Exception as e:  # noqa: BLE001 - one bad page must not stop the rest
                    out[url] = (False, f"browser {type(e).__name__}")
                finally:
                    page.close()
            browser.close()
    except Exception as e:  # noqa: BLE001 - e.g. Chromium not installed
        for u in urls:
            out.setdefault(u, (False, f"browser failed to start ({type(e).__name__})"))
    return out


def age_days(verified_at, today=None):
    try:
        return ((today or date.today()) - datetime.strptime(verified_at, "%Y-%m-%d").date()).days
    except (TypeError, ValueError):
        return None


def check(plans=None, fetcher=None, today=None, state=None, pause=1.0,
          browser_fetcher=None, use_browser=True):
    """Run the check. fetcher(url) -> (ok, text) and browser_fetcher(urls) ->
    {url: (ok, text)} are injectable for tests. With an injected fetcher the
    browser step runs only when browser_fetcher is given too."""
    plans = plans if plans is not None else us_plans.load_catalog()
    state = state if state is not None else {}
    if fetcher is None:
        import requests
        session = requests.Session()
        fetcher = lambda u: fetch(u, session)  # noqa: E731
        sleep = pause
        if browser_fetcher is None and use_browser:
            browser_fetcher = fetch_browser
    else:
        sleep = 0
    if not use_browser:
        browser_fetcher = None
    pages, new_state = {}, {}
    urls = sorted({p.get("source_url") for p in plans if p.get("source_url")})
    for url in urls:
        ok, text = fetcher(url)
        found = page_prices(text) if ok else None
        if ok and not found:
            ok, text = False, "no prices in the HTML (JavaScript-only page?)"
        pages[url] = {"ok": ok, "reason": None if ok else text, "found": found, "via": "http"}
        if sleep:
            time.sleep(sleep)
    retry = [u for u in urls if not pages[u]["ok"]]
    if browser_fetcher and retry:
        got = browser_fetcher(retry)
        for url in retry:
            ok, text = got.get(url, (False, "browser skipped the page"))
            found = page_prices(text) if ok else None
            if ok and found:
                pages[url] = {"ok": True, "reason": None, "found": found, "via": "browser"}
            else:
                why = text if not ok else "no prices in the rendered page"
                pages[url]["reason"] = f"{pages[url]['reason']}; {why}"
    for url in urls:
        ok, found = pages[url]["ok"], pages[url]["found"]
        if ok:
            new_state[url] = sorted(found)
        elif url in state:
            new_state[url] = state[url]  # keep last good set for next week's comparison
    results = []
    for p in plans:
        url = p.get("source_url")
        page = pages.get(url) or {"ok": False, "reason": "no source_url", "found": None}
        age = age_days(p.get("verified_at"), today)
        res = {"carrier": p["carrier"], "plan_name": p["plan_name"], "url": url,
               "verified_at": p.get("verified_at"), "age_days": age,
               "stale": age is None or age > STALE_DAYS, "missing": [], "status": "ok"}
        if not page["ok"]:
            res["status"], res["reason"] = "unchecked", page["reason"]
        else:
            # catalog prices include AutoPay; many pages print the price before it
            ap = p.get("autopay_discount") if isinstance(p.get("autopay_discount"), (int, float)) else 0
            pp = p.get("page_price") if isinstance(p.get("page_price"), (int, float)) else None
            res["missing"] = []
            for label, v in expected_prices(p).items():
                accepted = [v] + ([round(float(pp), 2)] if pp is not None and label == "1-line price" else [])
                if any(_matches(a, page["found"])
                       or (ap and label != "upfront total" and _matches(a + ap, page["found"]))
                       for a in accepted):
                    continue
                shown = f" (page price ${pp:g})" if len(accepted) > 1 else ""
                res["missing"].append(f"{label} ${v:g}{shown}")
            if res["missing"]:
                res["status"] = "mismatch"
        results.append(res)
    changed_pages = [u for u, info in pages.items()
                     if info["ok"] and u in state and sorted(info["found"]) != state[u]]
    return {"results": results, "pages": pages, "changed_pages": changed_pages, "state": new_state}


def format_report(out, carrier_names=None):
    names = carrier_names or {k: v["name"] for k, v in us_plans.CARRIERS.items()}
    res = out["results"]
    mism = [r for r in res if r["status"] == "mismatch"]
    unch = [r for r in res if r["status"] == "unchecked"]
    stale = [r for r in res if r["stale"]]
    ok = [r for r in res if r["status"] == "ok"]
    lines = ["\U0001F1FA\U0001F1F8 US Plan Compare - weekly price check",
             f"{len(res)} plans: {len(ok)} price found on the page, {len(mism)} mismatch, "
             f"{len(unch)} could not check, {len(stale)} not verified in {STALE_DAYS} days"]
    via_browser = sorted(u for u, i in (out.get("pages") or {}).items() if i.get("via") == "browser")
    if via_browser:
        lines.append(f"({len(via_browser)} page{'s' if len(via_browser) > 1 else ''} read with a "
                     f"headless browser after plain HTTP was refused)")
    if mism:
        lines.append("")
        lines.append("⚠️ Catalog price NOT on the carrier page (probably changed):")
        for r in mism:
            lines.append(f"- {names.get(r['carrier'], r['carrier'])} / {r['plan_name']}: {', '.join(r['missing'])}")
            lines.append(f"  {r['url']}")
    if out.get("changed_pages"):
        lines.append("")
        lines.append("\U0001F504 Prices on these pages changed since last week:")
        lines.extend(f"- {u}" for u in out["changed_pages"])
    if unch:
        lines.append("")
        lines.append("❓ Could not check (bot wall / JavaScript page) - check by hand:")
        by_url = {}
        for r in unch:
            by_url.setdefault((r["url"], r.get("reason")), []).append(r)
        for (url, reason), rs in by_url.items():
            who = names.get(rs[0]["carrier"], rs[0]["carrier"])
            lines.append(f"- {who} ({len(rs)} plan{'s' if len(rs) > 1 else ''}, {reason}): {url}")
    if stale:
        lines.append("")
        lines.append(f"⏳ Not verified in {STALE_DAYS}+ days:")
        for r in stale:
            lines.append(f"- {names.get(r['carrier'], r['carrier'])} / {r['plan_name']} "
                         f"(verified {r['verified_at'] or 'never'})")
    if not (mism or unch or stale or out.get("changed_pages")):
        lines.append("All catalog prices were found on the carriers' pages.")
    return "\n".join(lines)


def load_state(path=STATE_PATH):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f).get("pages", {})
    except (OSError, ValueError):
        return {}


def save_state(state, path=STATE_PATH):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"checked_at": datetime.now(timezone.utc).isoformat(), "pages": state}, f, indent=1)


def run(notify=False, config=None, use_browser=True):
    out = check(state=load_state(), use_browser=use_browser)
    save_state(out["state"])
    message = format_report(out)
    sent = False
    if notify:
        import notifier
        if config is None:
            import app
            config = app.load_config()
        if config.get("telegram_bot_token"):
            sent = notifier.send_notification(message, config)
    counts = {s: sum(1 for r in out["results"] if r["status"] == s) for s in ("ok", "mismatch", "unchecked")}
    counts["stale"] = sum(1 for r in out["results"] if r["stale"])
    return {"message": message, "sent": sent, "counts": counts, "changed_pages": out["changed_pages"]}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Weekly US catalog price check")
    ap.add_argument("--notify", action="store_true", help="send the report to Telegram")
    ap.add_argument("--no-browser", action="store_true",
                    help="skip the headless-browser retry of pages plain HTTP could not read")
    a = ap.parse_args()
    r = run(notify=a.notify, use_browser=not a.no_browser)
    print(r["message"])
