"""Anonymous bill statistics (bill_stats.py + db + /api/mobile/bill-stats):
what a row holds (and never holds), the same-visit correction, the summary
numbers and the endpoints. No network: the Claude call is mocked."""
import base64
from datetime import date

import pytest

import bill_scan as bs
import bill_stats as st
from tests.test_bill_scan import FEED, HOSTS, TODAY, line

PERSONAL = ("name", "phone", "email", "ip", "sid", "address", "account", "customer",
            "notes", "user_agent", "created_at", "time")


def _bill(**kw):
    raw = {"carrier": "pelephone", "billing_period": "2026-11", "total_amount": 210.5,
           "confidence": "high", "notes": "page 2 is cut",
           "lines": [line(plan_name="5G MAX 054-1234567", monthly_price=79.9, list_price=99.9,
                          discount_end="2027-03", data_allowance_gb=2000, data_used_gb=20, is_5g=True,
                          addons=[{"name": "נורטון", "monthly_price": 9.9}],
                          device_installment=55, device_installments_left=10),
                     line(plan_name="קו כשר", monthly_price=29.9, line_type="kosher")]}
    raw.update(kw)
    return bs.normalize_bill(raw)


def _rows(bill=None, source="scan", **kw):
    bill = bill or _bill()
    result = bs.recommend(bill, FEED, HOSTS, today=TODAY)
    return st.bill_row(bill, result, source, today=TODAY, **kw), st.line_rows(bill, result, today=TODAY)


def test_rows_hold_plan_facts_and_nothing_personal():
    b, lines = _rows(lang="he")
    assert b["day"] == "2026-12-05" and b["carrier"] == "pelephone" and b["lines"] == 2
    assert b["plans_monthly"] == 109.8 and b["devices_monthly"] == 55 and b["addons_monthly"] == 9.9
    assert b["verdict"] == "switch" and b["saving_annual"] > 0
    first = lines[0]
    assert first["plan_name"] == "5G MAX"                      # the phone number was scrubbed upstream
    assert first["discount_months_left"] == 4 and first["addon_names"] == "נורטון"
    assert first["rec_carrier"] and first["verdict"] == "switch"
    assert lines[1]["line_type"] == "kosher"
    for key in list(b) + list(lines[0]):
        assert not any(w == key or key.startswith(w + "_") for w in PERSONAL), key
    assert "page 2" not in repr((b, lines))                    # the reading's notes are not kept


def test_db_columns_have_no_personal_field(tmp_path):
    from db import init_db, _connect
    db = str(tmp_path / "t.db")
    init_db(db_path=db)
    conn = _connect(db)
    cols = [r[1] for t in ("bill_stats", "bill_stat_lines")
            for r in conn.execute(f"PRAGMA table_info({t})")]
    conn.close()
    assert "day" in cols and "monthly_price" in cols
    for c in cols:
        assert not any(w == c or c.startswith(w + "_") for w in PERSONAL), c


def test_save_correct_and_expire(tmp_path):
    from db import init_db, _connect, save_bill_stat, update_bill_stat, get_bill_stat_rows
    db = str(tmp_path / "t.db")
    init_db(db_path=db)
    b, lines = _rows(lang="he")
    key = save_bill_stat(b, lines, db_path=db)
    assert key and len(key) >= 20
    # the visitor fixes the price of line 1; the browser copy has no total / period / confidence
    fixed = _bill(total_amount=None, billing_period=None, confidence=None)
    fixed["lines"][0]["monthly_price"] = 69.9
    b2, l2 = _rows(fixed)
    assert update_bill_stat(key, b2, l2, db_path=db)
    bills, rows = get_bill_stat_rows(include_test=True, db_path=db)
    assert len(bills) == 1 and len(rows) == 2
    row = bills[0]
    assert row["corrected"] == 1 and row["source"] == "scan" and row["lang"] == "he"
    assert row["total_amount"] == 210.5 and row["billing_period"] == "2026-11" and row["confidence"] == "high"
    assert rows[0]["monthly_price"] == 69.9
    assert "edit_key" not in row and "edit_until" not in row
    # once the window is over the key is dead and gets erased by the next save
    conn = _connect(db)
    conn.execute("UPDATE bill_stats SET edit_until = '2020-01-01T00:00:00+00:00'")
    conn.commit()
    assert not update_bill_stat(key, b2, l2, db_path=db)
    save_bill_stat(b, lines, db_path=db)
    assert conn.execute("SELECT COUNT(*) FROM bill_stats WHERE edit_key = ?", (key,)).fetchone()[0] == 0
    conn.close()
    assert not update_bill_stat("short", b2, l2, db_path=db)


def test_test_rows_are_left_out_by_default(tmp_path):
    from db import init_db, save_bill_stat, get_bill_stat_rows
    db = str(tmp_path / "t.db")
    init_db(db_path=db)
    for is_test in (True, False):
        b, lines = _rows(is_test=is_test)
        save_bill_stat(b, lines, db_path=db)
    assert len(get_bill_stat_rows(db_path=db)[0]) == 1
    assert len(get_bill_stat_rows(include_test=True, db_path=db)[0]) == 2
    assert st.is_test_ip("127.0.0.1") and st.is_test_ip("192.168.1.7") and st.is_test_ip("")
    assert not st.is_test_ip("31.154.10.20")


def test_summary_numbers_and_small_group_suppression():
    bills, lines = [], []
    specs = [("pelephone", 79.9, 2000), ("pelephone", 59.9, 500), ("pelephone", 49.9, None),
             ("cellcom", 39.9, 800)]
    for i, (carrier, price, gb) in enumerate(specs, 1):
        bill = bs.normalize_bill({"carrier": carrier, "total_amount": price + 10, "lines": [
            line(monthly_price=price, data_allowance_gb=gb, data_unlimited=gb is None, data_used_gb=40)]})
        b, ls = _rows(bill)
        b["id"] = i
        bills.append(b)
        lines += [dict(ln, bill_id=i) for ln in ls]
    s = st.summarize(bills, lines, today=TODAY)
    assert s["counts"]["bills"] == 4 and s["counts"]["lines"] == 4
    assert s["line"]["avg_price"] == round((79.9 + 59.9 + 49.9 + 39.9) / 4, 1)
    assert s["line"]["median_price"] == round((59.9 + 49.9) / 2, 1)
    assert s["household"]["avg_total"] == round((89.9 + 69.9 + 59.9 + 49.9) / 4, 1)
    assert s["line"]["unlimited_share"] == 0.25
    pel = next(r for r in s["by_carrier"] if r["carrier"] == "pelephone")
    cel = next(r for r in s["by_carrier"] if r["carrier"] == "cellcom")
    assert not pel["suppressed"] and pel["avg_price"] == round((79.9 + 59.9 + 49.9) / 3, 1)
    assert cel["suppressed"] and "avg_price" not in cel            # 1 bill: counts only
    assert sum(b["lines"] for b in s["price_buckets"]) == 4
    assert s["weekly"][0]["week"] == "2026-11-29"                   # the Sunday before 2026-12-05
    assert st.summarize([], [])["counts"]["bills"] == 0


PNG = base64.b64encode(b"\x89PNG\r\n\x1a\n" + b"0" * 64).decode()
PUBLIC = {"X-Forwarded-For": "31.154.10.20"}


@pytest.fixture
def client(tmp_path, monkeypatch):
    import app as core
    from db import init_db
    db = str(tmp_path / "t.db")
    core.app.config["TEST_DB_PATH"] = db
    core.app.config["TESTING"] = True
    init_db(db_path=db)
    monkeypatch.setattr(core.limiter, "enabled", False)
    monkeypatch.setattr(core, "_cached_plans", lambda key, fn: {"plans": FEED, "updated_at": "2026-12-05T07:30:00"})
    monkeypatch.setattr(core, "load_config", lambda: {"anthropic_api_key": "k", "bill_stats_manual_daily_cap": 2})
    monkeypatch.setattr(core, "_record_claude_call", lambda *a, **k: None)
    monkeypatch.setattr(core, "_get_api_key", lambda: "secret-key")
    with core.app.test_client() as c:
        yield c, db


def _reading():
    return {"is_mobile_bill": True, "carrier": "pelephone", "billing_period": "2026-11", "total_amount": 94.3,
            "amounts_include_vat": True, "confidence": "high", "notes": "",
            "lines": [line(plan_name="5G MAX", monthly_price=79.9, data_used_gb=20, data_allowance_gb=2000)]}


def test_scan_stores_one_row_and_a_correction_replaces_it(client, monkeypatch):
    c, db = client
    monkeypatch.setattr(bs, "read_bill", lambda *a, **k: _reading())
    j = c.post("/api/mobile/bill/scan", headers=PUBLIC,
               json={"consent": True, "lang": "he", "files": [{"type": "image/png", "data": PNG}]}).get_json()
    key = j["stat_key"]
    bill = j["bill"]
    bill["lines"][0]["monthly_price"] = 59.9
    r = c.post("/api/mobile/bill/recommend", headers=PUBLIC,
               json={"bill": bill, "mode": "scan", "stat_key": key}).get_json()
    assert r["stat_key"] == key
    # an expired / unknown key on a scan correction never adds a second bill
    assert "stat_key" not in c.post("/api/mobile/bill/recommend", headers=PUBLIC,
                                    json={"bill": bill, "mode": "scan", "stat_key": "x" * 24}).get_json()
    from db import get_bill_stat_rows
    bills, lines = get_bill_stat_rows(db_path=db)
    assert len(bills) == 1 and bills[0]["corrected"] == 1 and bills[0]["is_test"] == 0
    assert lines[0]["monthly_price"] == 59.9


def test_manual_bills_are_stored_capped_and_test_callers_flagged(client):
    c, db = client
    body = {"bill": {"carrier": "cellcom", "lines": [{"monthly_price": 45, "data_allowance_gb": 300}]},
            "mode": "manual", "track": True}
    k1 = c.post("/api/mobile/bill/recommend", headers=PUBLIC, json=body).get_json()["stat_key"]
    # recomputing the same typed bill replaces its row
    assert c.post("/api/mobile/bill/recommend", headers=PUBLIC, json=dict(body, stat_key=k1)).get_json()["stat_key"] == k1
    c.post("/api/mobile/bill/recommend", json=body)                       # from localhost -> is_test
    assert "stat_key" not in c.post("/api/mobile/bill/recommend", headers=PUBLIC, json=body).get_json()  # cap 2/day
    # no mode (an old browser) -> nothing stored
    assert "stat_key" not in c.post("/api/mobile/bill/recommend", headers=PUBLIC,
                                    json={"bill": body["bill"]}).get_json()
    from db import get_bill_stat_rows
    real, _ = get_bill_stat_rows(db_path=db)
    everything, _ = get_bill_stat_rows(include_test=True, db_path=db)
    assert len(real) == 1 and real[0]["source"] == "manual" and len(everything) == 2


def test_stats_endpoint_is_super_admin_only(client):
    c, _ = client
    c.post("/api/mobile/bill/recommend", headers=PUBLIC, json={
        "bill": {"carrier": "cellcom", "lines": [{"monthly_price": 45, "data_allowance_gb": 300}]}, "mode": "manual"})
    assert c.get("/api/mobile/bill-stats").status_code in (401, 403)
    r = c.get("/api/mobile/bill-stats?days=0&rows=1", headers={"X-API-Key": "secret-key"})
    assert r.status_code == 200
    j = r.get_json()
    assert j["summary"]["counts"]["bills"] == 1 and j["summary"]["line"]["avg_price"] == 45
    assert len(j["bills"]) == 1 and "edit_key" not in j["bills"][0]
