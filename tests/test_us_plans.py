"""US plan catalog (us_plans.py + /api/us/*): sync/change log, payload shape, beacon."""
import json

import pytest

import us_plans
from app import app as flask_app


def _row(carrier="mint", plan="Unlimited", p1=30, **kw):
    r = {"carrier": carrier, "plan_name": plan, "plan_type": "prepaid", "network": "tmobile",
         "price_by_lines": {"1": p1}, "data_gb": None, "verified_at": "2026-12-03"}
    r.update(kw)
    return r


def test_validate_rejects_unknown_carrier_and_missing_price():
    with pytest.raises(ValueError):
        us_plans.validate_row(_row(carrier="nope"))
    with pytest.raises(ValueError):
        us_plans.validate_row(_row(price_by_lines={"2": 20}))


def test_sync_logs_new_price_details_and_removed(tmp_path):
    db = str(tmp_path / "t.db")
    ch = us_plans.sync_plans([_row(), _row(plan="5GB", p1=15, data_gb=5)], db_path=db)
    assert sorted(c["change_type"] for c in ch) == ["new_plan", "new_plan"]
    # same data, new verified_at: no change
    assert us_plans.sync_plans([_row(verified_at="2026-12-04"), _row(plan="5GB", p1=15, data_gb=5)], db_path=db) == []
    # page_price only feeds the weekly price check: not a change either
    assert us_plans.sync_plans([_row(page_price=20), _row(plan="5GB", p1=15, data_gb=5)], db_path=db) == []
    ch = us_plans.sync_plans([_row(p1=25, hotspot_gb=10)], db_path=db)
    types = sorted(c["change_type"] for c in ch)
    assert types == ["details_change", "price_change", "removed_plan"]


def test_sync_scope_protects_other_carriers(tmp_path):
    db = str(tmp_path / "t.db")
    us_plans.sync_plans([_row(), _row(carrier="visible", plan="Visible", p1=25)], db_path=db)
    ch = us_plans.sync_plans([_row(p1=30)], db_path=db)  # only mint present
    assert ch == []
    assert len(us_plans.assemble(db)["plans"]) == 2


def test_assemble_lines_fill_and_cost_24(tmp_path):
    db = str(tmp_path / "t.db")
    us_plans.sync_plans([
        _row(carrier="verizon", plan="Unlimited Welcome", plan_type="postpaid", network="verizon",
             price_by_lines={"1": 65, "2": 55, "3": 40}),
        _row(intro_price=15, intro_months=3, regular_price=30, p1=15),
    ], db_path=db)
    out = us_plans.assemble(db)
    vz = next(p for p in out["plans"] if p["carrier"] == "verizon")
    assert vz["price_by_lines"] == {"1": 65.0, "2": 55.0, "3": 40.0, "4": None, "5": None}
    assert vz["multi_line"] is True and vz["cost_24"] == 65 * 24
    mint = next(p for p in out["plans"] if p["carrier"] == "mint")
    assert mint["cost_24"] == 15 * 3 + 30 * 21
    assert mint["multi_line"] is False
    assert mint["price_by_lines"]["5"] == 15.0
    assert {c["id"] for c in out["carriers"]} == {"verizon", "mint"}
    assert out["verified_at"] == "2026-12-03"


def test_catalog_file_is_valid():
    rows = us_plans.load_catalog()
    assert rows, "data/us_plans.json is empty"
    keys = [(r["carrier"], r["plan_name"]) for r in rows]
    assert len(keys) == len(set(keys)), "duplicate (carrier, plan_name) in data/us_plans.json"


@pytest.fixture
def client(tmp_path):
    db = str(tmp_path / "t.db")
    flask_app.config["TEST_DB_PATH"] = db
    flask_app.config["TESTING"] = True
    import app as core
    core._invalidate_plan_cache()
    us_plans.sync_plans([_row()], db_path=db)
    with flask_app.test_client() as c:
        yield c, db
    core._invalidate_plan_cache()
    flask_app.config.pop("TEST_DB_PATH", None)


def test_compare_endpoint(client):
    c, _ = client
    r = c.get("/api/us/compare")
    assert r.status_code == 200
    body = r.get_json()
    assert body["plans"][0]["carrier"] == "mint"
    assert body["carriers"][0]["url"].startswith("https://")


def test_event_endpoint(client):
    c, db = client
    assert c.post("/api/us/event", json={"type": "carrier_click", "carrier": "mint", "lines": 2}).status_code == 200
    assert c.post("/api/us/event", json={"type": "bogus"}).status_code == 400
    import db as dbm
    conn = dbm._connect(db)
    rows = conn.execute("SELECT event_type, carrier, lines FROM us_events").fetchall()
    conn.close()
    assert rows == [("carrier_click", "mint", 2)]
