"""The /esim-deals feed must contain the cheapest deal for every trip the page
can ask for (2026-12-03: the 6-rung size ladder hid ByteSim Cyprus 5GB/7d,
Terminal USA 5GB/30d and BNESIM UAE 5GB/30d). Shapes below are the real rows."""
import app

STAYS = [3, 7, 14, 30]          # EsimComparePage t.days chips
NEEDS = [3, 10, 20, "unl"]      # EsimComparePage t.data chips


def _row(carrier, gb, days, price):
    return {"carrier": carrier, "data_gb": gb, "days": days, "price": price,
            "original_price": price, "currency": "ILS", "esim": True,
            "plan_name": f"{carrier} {gb}GB {days}d", "scraped_at": "2026-12-03T17:15:40"}


def _eligible(deals, stay, need):
    """Mirror of EsimComparePage `fitsData` + `eligible` (banded duration)."""
    by_data = [d for d in deals if d["gb"] is None
               or (d["gb"] >= 50 if need == "unl" else d["gb"] >= need)]
    i = STAYS.index(stay)
    upper = STAYS[i + 1] if i < len(STAYS) - 1 else float("inf")
    band = [d for d in by_data if d["days"] is None or stay <= d["days"] < upper]
    return band or [d for d in by_data if d["days"] is None or d["days"] >= stay]


def _cheapest(deals, stay, need):
    return min((d["price"] for d in _eligible(deals, stay, need)), default=None)


BYTESIM_CYPRUS = [  # cheapest 5GB is a 3-day plan; the week needs the 7-day one
    _row("bytesim", 0.4883, 1, 9.45), _row("bytesim", 2.0, 1, 12.71),
    _row("bytesim", None, 1, 12.71), _row("bytesim", 5.0, 3, 15.97),
    _row("bytesim", 5.0, 7, 17.92), _row("bytesim", 5.0, 10, 19.23),
    _row("bytesim", 5.0, 15, 20.2), _row("bytesim", 10.0, 1, 15.97),
    _row("bytesim", 10.0, 7, 27.5), _row("bytesim", 30.0, 3, 55.07),
]
BNESIM_UAE = [  # 8 sizes: the 6-rung sample dropped 5GB entirely
    _row("bnesim", 1.0, 30, 7.02), _row("bnesim", 3.0, 30, 15.83),
    _row("bnesim", 5.0, 30, 21.12), _row("bnesim", 10.0, 30, 35.23),
    _row("bnesim", 20.0, 30, 59.91), _row("bnesim", 50.0, 30, 150.0),
    _row("bnesim", None, 3, 52.9), _row("bnesim", 100.0, 30, 264.45),
]
TERMINAL_USA = [  # a no-validity 5GB row masked the 30-day 10GB / 5GB rows
    _row("terminalesim", 0.0977, 7, 0.98), _row("terminalesim", 1.0, None, 2.64),
    _row("terminalesim", 2.0, 15, 4.72), _row("terminalesim", 5.0, None, 9.68),
    _row("terminalesim", 5.0, 30, 10.79), _row("terminalesim", 10.0, None, 18.02),
    _row("terminalesim", 10.0, 30, 19.68), _row("terminalesim", 15.0, 30, 27.7),
    _row("terminalesim", 20.0, 30, 37.77), _row("terminalesim", 50.0, 30, 90.0),
    _row("terminalesim", 70.0, 30, 120.0), _row("terminalesim", 100.0, 10, 227.78),
]


def _feed(monkeypatch, rows, **kw):
    monkeypatch.setattr(app, "get_esim_deals_for_destination", lambda dest, db_path=None: rows)
    deals, _, _ = app._assemble_guest_deals(destination="X", include_local=False, **kw)
    return deals


def _truth(rows):
    return [{"gb": r["data_gb"], "days": r["days"], "price": r["price"]} for r in rows]


def test_trip_complete_feed_keeps_the_cheapest_deal_for_every_trip(monkeypatch):
    rows = BYTESIM_CYPRUS + BNESIM_UAE + TERMINAL_USA
    feed = _feed(monkeypatch, rows, trip_complete=True)
    for stay in STAYS:
        for need in NEEDS:
            assert _cheapest(feed, stay, need) == _cheapest(_truth(rows), stay, need), (stay, need)


def test_the_three_reported_deals_are_in_the_feed(monkeypatch):
    feed = _feed(monkeypatch, BYTESIM_CYPRUS + BNESIM_UAE + TERMINAL_USA, trip_complete=True)
    got = {(d["provider"], d["gb"], d["days"], d["price"]) for d in feed}
    assert ("bytesim", 5.0, 7, 17.92) in got
    assert ("bnesim", 5.0, 30, 21.12) in got


def test_old_ladder_misses_them_and_hotel_portal_keeps_it(monkeypatch):
    """The hotel guest portal still uses the compact ladder (<= 6 per provider)."""
    feed = _feed(monkeypatch, BYTESIM_CYPRUS + BNESIM_UAE)
    got = {(d["provider"], d["gb"], d["days"]) for d in feed}
    assert ("bytesim", 5.0, 7) not in got and ("bnesim", 5.0, 30) not in got
    for prov in ("bytesim", "bnesim"):
        assert sum(d["provider"] == prov for d in feed) <= 6


def test_dominance_rules():
    a = _row("p", 10.0, 7, 20.0)
    assert app._undominated_deals([a, _row("p", 5.0, 7, 25.0)]) == [a]       # more GB, cheaper
    longer = _row("p", 10.0, 30, 15.0)                                       # longer never replaces shorter
    assert len(app._undominated_deals([a, longer])) == 2
    open_ended = _row("p", None, None, 15.0)                                 # no days + unlimited beats all
    assert app._undominated_deals([a, longer, open_ended]) == [open_ended]
    assert len(app._undominated_deals([a, dict(a)])) == 1                    # exact duplicate collapses
