"""widget_summary.py: the iPhone widget's one-request payload (pure, no DB)."""
import widget_summary as ws

CARRIERS = {"partner", "pelephone", "hotmobile", "cellcom", "golan"}


def ch(cat, carrier, plan, ctype, old=None, new=None, at="2026-12-16T07:31:00", rid=None):
    row = {"category": cat, "carrier": carrier, "plan_name": plan, "change_type": ctype,
           "old_val": old, "new_val": new, "changed_at": at}
    if rid:
        row["reseller_id"] = rid
    return row


def plan(carrier, name, price, gb=None, unlimited=False, **facets):
    return {"carrier": carrier, "plan_name": name, "price": price, "data_gb": gb, "unlimited": unlimited,
            "voice_only": facets.pop("voice_only", False), "price_conditional": facets.pop("conditional", False),
            "facets": {"five_g": False, "kosher": False, "data_only": False, **facets}}


def test_change_kinds_and_categories():
    items = ws.change_items([
        ch("domestic", "partner", "A", "price_change", "50", "45", at="2026-12-16T07:00:00"),
        ch("abroad", "cellcom", "B", "new_plan", None, "49.9", at="2026-12-16T08:00:00"),
        ch("content", "hotmobile", "נורטון", "trial_change", "x", "y", at="2026-12-16T09:00:00"),
        ch("domestic", "golan", "C", "extras_change", "[]", "['a']"),
        ch("domestic", "golan", "D", "price_change", "30", "30"),
        ch("global", "airalo", "E", "price_change", "5", "4"),
    ])
    assert [(i["cat"], i["k"]) for i in items] == [("content", "terms"), ("abroad", "add"), ("domestic", "down")]


def test_flap_and_round_trip_are_netted_out():
    items = ws.change_items([
        ch("domestic", "partner", "A", "price_change", "50", "45", at="2026-12-10T07:00:00"),
        ch("domestic", "partner", "A", "price_change", "45", "50", at="2026-12-11T07:00:00"),
        ch("resellers", "pelephone", "F", "new_plan", None, "25", at="2026-12-12T08:00:00", rid="tiber"),
        ch("resellers", "pelephone", "F", "removed_plan", "25", None, at="2026-12-13T08:00:00", rid="tiber"),
        ch("resellers", "pelephone", "G", "price_change", "30", "25", at="2026-12-14T08:00:00", rid="tiber"),
    ], {"tiber": "טיבר"})
    assert len(items) == 1 and items[0]["p"] == "G" and items[0]["src"] == "טיבר" and items[0]["k"] == "down"


def test_reseller_removals_are_left_out():
    items = ws.change_items([ch("resellers", "partner", "H", "removed_plan", "30", None, rid="tiber"),
                             ch("domestic", "partner", "I", "removed_plan", "30", None)])
    assert [(i["cat"], i["k"]) for i in items] == [("domestic", "gone")]


def test_campaigns_keep_domestic_readable_switches():
    sources = {"partner": {"carrier": "partner", "kind": "home"},
               "partner_store": {"carrier": "partner", "kind": "store"}}
    rows = [{"banner_key": "partner_store", "carrier": "partner", "headline": "  מבצע   סוף שנה ", "price_text": "",
             "confidence": "high", "first_seen_at": "2026-12-16T07:54:00"},
            {"banner_key": "partner", "carrier": "partner", "headline": "x", "confidence": "low",
             "first_seen_at": "2026-12-15T07:54:00"},
            {"banner_key": "airalo_global", "carrier": "airalo", "headline": "y", "confidence": "high",
             "first_seen_at": "2026-12-15T07:54:00"}]
    items = ws.campaign_items(rows, sources)
    assert items == [{"cat": "campaign", "c": "partner", "p": "מבצע סוף שנה", "k": "campaign", "o": None,
                      "n": None, "at": "2026-12-16T07:54:00", "store": True}]


def test_cheapest_skips_plans_a_person_cannot_simply_buy():
    plans = [plan("golan", "כשר", 14.9, voice_only=True, kosher=True),
             plan("pelephone", "4 קווים", 20, 400, conditional=True),
             plan("cellcom", "דאטה", 15, 20, data_only=True),
             plan("partner", "בסיס", 29.9, 10),
             plan("hotmobile", "5G", 39.9, 50, five_g=True),
             plan("golan", "ענק", 49.9, unlimited=True),
             plan("cellcom", "קטן", 9.9, 0.5),
             plan("xphone", "לא ברשימה", 1, 100)]
    out = {c["key"]: (c["c"], c["price"], c["gb"]) for c in ws.cheapest(plans, CARRIERS)}
    assert out == {"any": ("partner", 29.9, 10), "5g": ("hotmobile", 39.9, 50), "big": ("golan", 49.9, None)}


def test_build_leaves_out_a_hidden_carrier_everywhere():
    changes = [ch("domestic", "partner", "A", "new_plan", None, "29.9"),
               ch("domestic", "cellcom", "B", "new_plan", None, "39.9", at="2026-12-15T07:00:00")]
    plans = [plan("partner", "בסיס", 29.9, 10), plan("cellcom", "בסיס", 35, 10)]
    out = ws.build(changes, [], plans, CARRIERS - {"partner"}, {})
    assert [i["c"] for i in out["items"]] == ["cellcom"]
    assert [c["c"] for c in out["cheapest"]] == ["cellcom"]


def test_counts_cover_30_days_and_8_weeks_before_the_cap():
    from datetime import datetime
    now = datetime(2026, 12, 17, 12, 0)
    changes = [ch("domestic", "partner", f"P{n}", "new_plan", None, "30", at=at)
               for n, at in enumerate(["2026-12-17T08:00:00", "2026-12-11T08:00:00", "2026-12-10T08:00:00",
                                       "2026-11-18T08:00:00", "2026-11-17T08:00:00", "2026-10-23T08:00:00",
                                       "2026-10-22T08:00:00"])]
    out = ws.build(changes, [], [], CARRIERS, {}, now=now)
    # Days back: 0 and 6 -> this week; 7 -> the week before; 29 and 30 -> 4 weeks back;
    # 55 -> 7 weeks back (the oldest bar); 56 -> outside the 8 weeks.
    assert out["counts"]["weeks"] == [1, 0, 0, 2, 0, 0, 1, 2]
    # 30 days back from 12-17 reaches 11-18 (29 days back); 11-17 is 30 days back.
    assert out["counts"]["days"] == 4
    assert [i["p"] for i in out["items"]] == ["P0", "P1", "P2", "P3"]


def test_counts_include_campaigns():
    from datetime import datetime
    sources = {"partner": {"carrier": "partner", "kind": "home"}}
    rows = [{"banner_key": "partner", "carrier": "partner", "headline": "x", "confidence": "high",
             "first_seen_at": "2026-12-16T07:54:00"}]
    out = ws.build([], rows, [], CARRIERS, sources, now=datetime(2026, 12, 17, 12, 0))
    assert out["counts"] == {"days": 1, "weeks": [0, 0, 0, 0, 0, 0, 0, 1]}
