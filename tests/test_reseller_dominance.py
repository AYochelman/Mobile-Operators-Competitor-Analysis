"""Dominance filter of the resellers tab (db.filter_undominated_reseller_plans).

2026-12-12: at an EQUAL price a campaign row is kept when it adds what the
carrier's rate card lacks - a price locked beyond a year or bundled roaming
(Pelephone's 49.90 ₪ / 1000GB ad: fixed for 3 years, roaming every month, vs
the rate card's "חבילת דור 5" at 49.9 ₪ / 1000GB)."""
import db


def _rows(tmp_path, *offers):
    path = str(tmp_path / "t.db")
    db.init_db(db_path=path)
    conn = db._connect(path)
    conn.execute("INSERT INTO plans (carrier, plan_name, price, data_gb) VALUES (?,?,?,?)",
                 ("pelephone", "חבילת דור 5", 49.9, 1000))
    conn.commit()
    conn.close()
    plans = [{"reseller_id": "fb_pelephone_join", "carrier": "pelephone", "plan_name": f"p{i}",
              "price": price, "data_gb": gb, "extras": extras}
             for i, (price, gb, extras) in enumerate(offers)]
    return [p["plan_name"] for p in db.filter_undominated_reseller_plans(plans, db_path=path)]


def test_equal_price_with_three_year_lock_and_roaming_is_kept(tmp_path):
    assert _rows(tmp_path, (49.9, 1000, ["מחיר קבוע ל-3 שנים", "דור 5",
                                         'חבילת חו"ל כלולה ומתחדשת בכל חודש'])) == ["p0"]


def test_each_edge_alone_is_enough(tmp_path):
    assert _rows(tmp_path,
                 (49.9, 1000, ["מחיר קבוע ל-3 שנים"]),
                 (49.9, 1000, ["מחיר נעול ל-24 חודשים"]),
                 (49.9, 1000, ["מחיר קבוע לשנתיים"]),
                 (49.9, 1000, ['חבילת חו"ל כלולה'])) == ["p0", "p1", "p2", "p3"]


def test_equal_price_without_edge_or_with_one_year_lock_is_hidden(tmp_path):
    assert _rows(tmp_path,
                 (49.9, 1000, ["דור 5"]),
                 (49.9, 1000, ["מחיר קבוע לשנה"]),
                 (49.9, 1000, ["מחיר קבוע ל-12 חודשים"])) == []


def test_a_strictly_cheaper_rate_card_still_hides_an_edge(tmp_path):
    assert _rows(tmp_path, (59.9, 1000, ["מחיר קבוע ל-3 שנים"])) == []


def test_cheaper_or_bigger_than_the_rate_card_is_kept(tmp_path):
    assert _rows(tmp_path, (39.9, 1000, []), (49.9, 2000, [])) == ["p0", "p1"]
