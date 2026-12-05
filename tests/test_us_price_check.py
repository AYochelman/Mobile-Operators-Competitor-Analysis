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


def test_failed_fetch_keeps_last_good_state():
    out = u.check([_plan()], fetcher=lambda url: (False, "timeout"),
                  state={"https://x.test/plans": [15.0]})
    assert out["state"] == {"https://x.test/plans": [15.0]}
