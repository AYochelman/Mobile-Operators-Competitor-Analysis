"""us_price_check: price extraction, matching (with/without AutoPay), report."""
from datetime import date

import us_price_check as u


def _plan(**kw):
    p = {"carrier": "mint", "plan_name": "5GB", "price_by_lines": {"1": 15},
         "source_url": "https://x.test/plans", "verified_at": "2026-12-03"}
    p.update(kw)
    return p


def test_page_prices_reads_markup_and_split_cents():
    html = ('<div>$15<sup>.00</sup>/mo</div><p>From $ 30</p>'
            '<script>{"p":"$45.99"}</script><style>.a{content:"$9"}</style>')
    assert u.page_prices(html) == {15.0, 30.0, 45.99}


def test_match_ok_mismatch_and_autopay():
    plans = [_plan(), _plan(plan_name="10GB", price_by_lines={"1": 20}),
             _plan(plan_name="Unl", price_by_lines={"1": 30}, autopay_discount=5)]
    out = u.check(plans, fetcher=lambda url: (True, "$15 $35"), today=date(2026, 12, 5))
    st = {r["plan_name"]: r["status"] for r in out["results"]}
    assert st == {"5GB": "ok", "10GB": "mismatch", "Unl": "ok"}  # $35 = $30 + $5 AutoPay


def test_page_price_counts_for_the_1_line_price():
    # Verizon prints $30 (after a $15 switch promo) for a catalog $45 plan
    vz = _plan(carrier="verizon", plan_name="Simplicity", price_by_lines={"1": 45},
               autopay_discount=10, page_price=30)
    st = lambda html: u.check([vz], fetcher=lambda url: (True, html),  # noqa: E731
                              today=date(2026, 12, 5))["results"][0]
    assert st("$30 /month")["status"] == "ok"
    assert st("$45 /month")["status"] == "ok"   # promo ended: the catalog price still counts
    assert st("$40 /month")["status"] == "ok"   # page price before AutoPay ($30 + $10)
    r = st("$35 /month")
    assert r["status"] == "mismatch" and r["missing"] == ["1-line price $45 (page price $30)"]


def test_page_price_does_not_cover_intro_or_upfront():
    p = _plan(price_by_lines={"1": 15}, intro_price=15, upfront_total=45, page_price=20)
    r = u.check([p], fetcher=lambda url: (True, "$20"), today=date(2026, 12, 5))["results"][0]
    assert r["missing"] == ["intro price $15", "upfront total $45"]


def test_unreadable_page_is_unchecked_never_ok():
    out = u.check([_plan()], fetcher=lambda url: (False, "HTTP 403"), today=date(2026, 12, 5))
    assert out["results"][0]["status"] == "unchecked"
    out = u.check([_plan()], fetcher=lambda url: (True, "<div>no prices</div>"), today=date(2026, 12, 5))
    assert out["results"][0]["status"] == "unchecked"


def test_stale_and_changed_pages_in_report():
    out = u.check([_plan(verified_at="2026-09-01")], fetcher=lambda url: (True, "$15 $99"),
                  today=date(2026, 12, 5), state={"https://x.test/plans": [15.0]})
    assert out["results"][0]["stale"]
    assert out["changed_pages"] == ["https://x.test/plans"]
    msg = u.format_report(out)
    assert "Not verified in 45+ days" in msg and "changed since last week" in msg


def test_browser_retries_only_pages_http_could_not_read():
    plans = [_plan(), _plan(carrier="tmobile", plan_name="T-Mix", source_url="https://y.test/p",
                            price_by_lines={"1": 45})]
    asked = []

    def browser(urls):
        asked.extend(urls)
        return {x: (True, "<div>$45</div>") for x in urls}

    http = lambda url: (True, "$15") if url == "https://x.test/plans" else (False, "HTTP 403")  # noqa: E731
    out = u.check(plans, fetcher=http, browser_fetcher=browser, today=date(2026, 12, 5))
    assert asked == ["https://y.test/p"]
    assert [r["status"] for r in out["results"]] == ["ok", "ok"]
    assert out["pages"]["https://y.test/p"]["via"] == "browser"
    assert out["state"]["https://y.test/p"] == [45.0]
    assert "read with a headless browser" in u.format_report(out)


def test_browser_failure_stays_unchecked_with_both_reasons():
    out = u.check([_plan()], fetcher=lambda url: (False, "HTTP 403"),
                  browser_fetcher=lambda urls: {x: (False, "bot-wall challenge in the browser too") for x in urls},
                  today=date(2026, 12, 5), state={"https://x.test/plans": [15.0]})
    r = out["results"][0]
    assert r["status"] == "unchecked"
    assert r["reason"] == "HTTP 403; bot-wall challenge in the browser too"
    assert out["state"] == {"https://x.test/plans": [15.0]}  # last good set kept
    # a rendered page with no dollar amounts is not OK either
    out = u.check([_plan()], fetcher=lambda url: (False, "HTTP 403"),
                  browser_fetcher=lambda urls: {x: (True, "<div>loading</div>") for x in urls})
    assert out["results"][0]["status"] == "unchecked"


def test_use_browser_false_skips_the_browser():
    def boom(urls):
        raise AssertionError("browser must not run")
    out = u.check([_plan()], fetcher=lambda url: (False, "HTTP 403"), browser_fetcher=boom,
                  use_browser=False)
    assert out["results"][0]["status"] == "unchecked"


def test_challenge_titles():
    assert u._is_challenge("Just a moment...")
    assert not u._is_challenge("Phone Plans | Mint Mobile")


def test_failed_fetch_keeps_last_good_state():
    out = u.check([_plan()], fetcher=lambda url: (False, "timeout"),
                  state={"https://x.test/plans": [15.0]})
    assert out["state"] == {"https://x.test/plans": [15.0]}
