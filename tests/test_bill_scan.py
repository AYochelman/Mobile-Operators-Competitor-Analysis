"""Bill check (bill_scan.py + /api/mobile/bill/*): reading hygiene, the
recommendation rules and the public endpoints. No network: the Claude call is
mocked."""
import base64
import json
from datetime import date

import pytest

import bill_scan as bs

TODAY = date(2026, 12, 5)
HOSTS = {"partner": ("partner",), "cellcom": ("cellcom",), "pelephone": ("pelephone",),
         "hotmobile": ("hotmobile",), "golan": ("cellcom",), "rami_levy": ("pelephone",),
         "mobile019": ("partner",), "xphone": ("hotmobile",), "wecom": ("cellcom",),
         "neptucom": ("partner", "pelephone")}


def P(carrier, name, price, gb, promo=None, months=None, unlimited=False, minutes="5000",
      five_g=False, cond=False, kosher=False, voice_only=False, data_only=False, roaming=False):
    return {"id": f"{carrier}|{name}", "carrier": carrier, "plan_name": name, "price": price,
            "promo_price": promo, "promo_months": months, "data_gb": None if unlimited else gb,
            "unlimited": unlimited, "voice_only": voice_only, "minutes": minutes, "extras": [],
            "info": None, "terms_url": None, "price_conditional": cond,
            "facets": {"five_g": five_g, "kosher": kosher, "data_only": data_only, "roaming": roaming}}


FEED = [
    P("pelephone", "חבילת דור 5", 39.9, 1000, five_g=True),
    P("pelephone", "חבילה משפחתית", 33.0, 400),
    P("rami_levy", "250GB MAX", 26.9, 250),
    P("rami_levy", "800GB ULTRA", 26.0, 800),
    P("rami_levy", "4 קווים ב 100₪", 22.0, 300, cond=True),
    P("rami_levy", "זול להיות בקשר - כשר", 14.9, None, kosher=True, voice_only=True),
    P("mobile019", "בול בפוני!", 21.9, 30),
    P("mobile019", "הגזמנו", 25.9, 170),
    P("golan", "גולן 750GB", 49.0, 750, promo=39.0, months=3, five_g=True),
    P("hotmobile", "20GB Data only", 10.9, 20, data_only=True, minutes=None),
    P("cellcom", "5G", 39.9, 800, five_g=True),
    P("wecom", "גלישה חופשית 5G", 35.0, None, unlimited=True, five_g=True),
]


def line(**kw):
    base = {"plan_name": "", "monthly_price": None, "list_price": None, "discount_end": None,
            "data_allowance_gb": None, "data_unlimited": False, "data_used_gb": None,
            "minutes_used": None, "line_type": "phone", "is_5g": False, "roaming_charges": None,
            "addons": [], "device_installment": None, "device_installments_left": None}
    base.update(kw)
    return base


# ── hygiene ──────────────────────────────────────────────────────────────

def test_scrub_text_drops_numbers_and_emails_keeps_plan_names():
    assert bs.scrub_text("5G 1000GB") == "5G 1000GB"
    assert bs.scrub_text("חבילת 400GB 054-1234567") == "חבילת 400GB"
    assert bs.scrub_text("ת.ז. 012345678 Norton") == "ת.ז. Norton"
    assert "@" not in bs.scrub_text("a.b@example.com הגנת סייבר")
    assert bs.scrub_text(None) == ""


def test_normalize_applies_vat_only_when_bill_is_pre_vat():
    raw = {"is_mobile_bill": True, "carrier": "cellcom", "amounts_include_vat": False,
           "billing_period": "11/2026", "total_amount": 120.5,
           "lines": [line(monthly_price=50, list_price=60, discount_end="03/27",
                          addons=[{"name": "Norton", "monthly_price": 10}])]}
    b = bs.normalize_bill(raw, vat_rate=0.18)
    ln = b["lines"][0]
    assert ln["monthly_price"] == 59.0 and ln["list_price"] == 70.8
    assert ln["discount_end"] == "2027-03" and ln["addons"][0]["monthly_price"] == 11.8
    assert b["billing_period"] == "2026-11" and b["total_amount"] == 120.5   # total is as printed
    # the browser's edited copy is final shekels: no VAT twice
    again = bs.normalize_bill(b, vat_rate=None)
    assert again["lines"][0]["monthly_price"] == 59.0


def test_normalize_rejects_junk_and_guesses_nothing():
    raw = {"carrier": "other", "lines": [line(monthly_price="₪39.90", list_price=30,
                                              data_allowance_gb=10000, line_type="weird")] * 12}
    b = bs.normalize_bill(raw)
    assert b["carrier"] is None and b["carrier_other"] is True
    assert len(b["lines"]) == bs.MAX_LINES
    ln = b["lines"][0]
    assert ln["monthly_price"] == 39.9
    assert ln["list_price"] is None and ln["discount_end"] is None   # "list" below the price = not a discount
    assert ln["data_unlimited"] is True and ln["data_allowance_gb"] is None
    assert ln["line_type"] == "phone"
    assert bs.normalize_bill("nope")["lines"] == []


# ── needs and costs ──────────────────────────────────────────────────────

def test_line_need_rules():
    assert bs.line_need(line(data_used_gb=20)) == (30.0, "usage")
    assert bs.line_need(line(data_used_gb=1)) == (4.0, "usage")
    assert bs.line_need(line(data_used_gb=290, data_allowance_gb=300)) == (300.0, "usage")  # capped at today's allowance
    assert bs.line_need(line(data_allowance_gb=400)) == (400.0, "allowance")
    assert bs.line_need(line(data_unlimited=True))[1] == "unlimited_guess"
    assert bs.line_need(line())[1] == "default"
    assert bs.line_need(line(line_type="kosher")) == (0.0, "kosher")


def test_costs_count_promo_and_discount_months_only():
    assert bs.first_year_cost(P("golan", "x", 49.0, 750, promo=39.0, months=3)) == 39 * 3 + 49 * 9
    ln = line(monthly_price=40, list_price=70, discount_end="2027-02")
    assert bs.months_left("2027-02", TODAY) == 3                          # Dec, Jan, Feb
    assert bs.line_year_cost(ln, TODAY) == 40 * 3 + 70 * 9
    assert bs.required_lines(P("rami_levy", "4 קווים ב 100₪", 1, 1)) == 4
    assert bs.required_lines(P("rami_levy", "זוג קווים ב 55 ₪", 1, 1)) == 2


# ── recommendation ───────────────────────────────────────────────────────

def test_switch_prefers_same_network_when_close_to_cheapest():
    bill = {"carrier": "pelephone", "lines": [line(plan_name="5G MAX", monthly_price=79.9, data_used_gb=20,
                                                    data_allowance_gb=2000)]}
    r = bs.recommend(bill, FEED, HOSTS, today=TODAY)
    lo = r["lines"][0]
    assert lo["need_gb"] == 30.0
    assert lo["options"]["cheapest"]["carrier"] == "mobile019"            # 21.9, 30GB
    assert lo["options"]["same_network"]["carrier"] == "rami_levy"        # 26.0 on Pelephone's network
    assert lo["recommended"]["carrier"] == "rami_levy" and lo["reason"] == "same_network"
    assert lo["verdict"] == "switch"
    assert lo["recommended"]["saving_annual"] == round(79.9 * 12 - 26.0 * 12, 2)
    # conditional 4-line price and the data-only SIM never serve a single phone line
    names = {o["plan_name"] for o in lo["alternatives"]}
    assert "4 קווים ב 100₪" not in names and "20GB Data only" not in names
    assert lo["options"]["same_carrier"]["plan_name"] == "חבילה משפחתית"


def test_cheapest_wins_when_same_network_is_far_more_expensive():
    hosts = dict(HOSTS, rami_levy=("cellcom",))       # nothing cheap on Pelephone's network now
    bill = {"carrier": "pelephone", "lines": [line(monthly_price=79.9, data_used_gb=20)]}
    lo = bs.recommend(bill, FEED, hosts, today=TODAY)["lines"][0]
    assert lo["recommended"]["carrier"] == "mobile019" and lo["reason"] == "cheapest"
    assert lo["recommended"]["same_network"] is False


def test_stay_when_already_cheap():
    bill = {"carrier": "mobile019", "lines": [line(monthly_price=21.9, data_used_gb=10, data_allowance_gb=30)]}
    r = bs.recommend(bill, FEED, HOSTS, today=TODAY)
    assert r["lines"][0]["verdict"] == "stay" and r["lines"][0]["recommended"] is None
    assert r["household"]["verdict"] == "stay"


def test_kosher_line_only_gets_kosher_plans():
    bill = {"carrier": "partner", "lines": [line(monthly_price=29.9, line_type="kosher")]}
    lo = bs.recommend(bill, FEED, HOSTS, today=TODAY)["lines"][0]
    assert lo["recommended"]["plan_name"] == "זול להיות בקשר - כשר"
    assert all(o["carrier"] == "rami_levy" for o in lo["alternatives"])


def test_minutes_used_filters_small_minute_caps():
    feed = FEED + [P("partner", "tiny minutes", 9.9, 500, minutes="100")]
    bill = {"carrier": "cellcom", "lines": [line(monthly_price=59.9, data_used_gb=50, minutes_used=400)]}
    lo = bs.recommend(bill, feed, HOSTS, today=TODAY)["lines"][0]
    assert lo["options"]["cheapest"]["plan_name"] != "tiny minutes"


def test_household_of_four_sees_the_multi_line_deal_and_one_carrier_total():
    lines_ = [line(monthly_price=49.9, data_used_gb=40) for _ in range(4)]
    r = bs.recommend({"carrier": "partner", "lines": lines_}, FEED, HOSTS, today=TODAY)
    # one line alone can never meet "4 lines": the per-line answer skips that price
    for lo in r["lines"]:
        assert all(o["plan_name"] != "4 קווים ב 100₪" for o in lo["alternatives"])
        assert lo["recommended"]["conditional_lines"] is None
    hh = r["household"]
    assert hh["lines"] == 4 and hh["current_annual"] == round(49.9 * 12 * 4, 2)
    assert hh["best_single"]["carrier"] == "rami_levy" and hh["best_single"]["saving_annual"] > 0
    assert [p["plan_name"] for p in hh["best_single"]["picks"]] == ["4 קווים ב 100₪"] * 4
    assert hh["best_single"]["annual"] == round(22.0 * 12 * 4, 2)
    assert hh["verdict"] == "switch"


TRIO = [P("pelephone", "3 קווים ב 75₪", 25.0, 500, cond=True),
        P("pelephone", "קו בודד", 55.0, 500)]


def test_multi_line_price_is_not_sold_to_one_line_of_a_cheap_household():
    # the reported bill: 50 + 10 + 10 a month. Moving only the 50 line to
    # "25 a line for 3" is not a real offer, and moving all three costs more.
    lines_ = [line(monthly_price=50, data_used_gb=20), line(monthly_price=10, data_used_gb=5),
              line(monthly_price=10, data_used_gb=5)]
    r = bs.recommend({"carrier": "cellcom", "lines": lines_}, TRIO, HOSTS, today=TODAY)
    lo = r["lines"][0]
    assert lo["recommended"] is None and lo["verdict"] == "stay"
    assert lo["alternatives"] == [] and lo["options"]["cheapest"]["plan_name"] == "קו בודד"
    hh = r["household"]
    assert hh["current_annual"] == 840 and hh["saving_annual"] == 0 and hh["verdict"] == "stay"
    assert hh["best_single"] is None                 # 3 x 25 x 12 = 900 > 840


def test_multi_line_price_counts_only_when_enough_lines_take_it():
    lines_ = [line(monthly_price=60, data_used_gb=20) for _ in range(3)]
    hh = bs.recommend({"carrier": "cellcom", "lines": lines_}, TRIO, HOSTS, today=TODAY)["household"]
    assert hh["best_single"]["annual"] == 25 * 12 * 3
    assert {p["plan_name"] for p in hh["best_single"]["picks"]} == {"3 קווים ב 75₪"}
    # two lines cannot use a 3-line price: single-line plans only
    two = bs.recommend({"carrier": "cellcom", "lines": lines_[:2]}, TRIO, HOSTS, today=TODAY)["household"]
    assert two["best_single"] is None or all(p["plan_name"] == "קו בודד" for p in two["best_single"]["picks"])


def test_household_numbers_withheld_when_a_line_has_no_price():
    lines_ = [line(monthly_price=79.9, data_used_gb=20), line(data_used_gb=10)]
    r = bs.recommend({"carrier": "pelephone", "lines": lines_}, FEED, HOSTS, today=TODAY)
    assert r["lines"][0]["verdict"] == "switch" and r["lines"][1]["verdict"] == "missing_price"
    hh = r["household"]
    assert hh["partial"] is True and hh["missing_price_lines"] == 1
    assert hh["current_annual"] is None and hh["saving_annual"] is None and hh["best_single"] is None


def test_insights_cover_discount_device_roaming_addons_and_unknown_usage():
    bill = {"carrier": "cellcom", "lines": [
        line(monthly_price=30, list_price=60, discount_end="2027-03", device_installment=89.9,
             device_installments_left=14, roaming_charges=45.5,
             addons=[{"name": "Norton", "monthly_price": 14.9}]),
        line(monthly_price=40, data_used_gb=5, data_allowance_gb=1000),
    ]}
    r = bs.recommend(bill, FEED, HOSTS, today=TODAY)
    kinds = {i["kind"] for i in r["insights"]}
    assert {"discount_ends", "device", "roaming", "addons", "usage_unknown", "oversized"} <= kinds
    # the discount ending in March makes the year cost 4 x 30 + 8 x 60
    assert r["lines"][0]["current_annual"] == 30 * 4 + 60 * 8


def test_missing_price_line_is_reported_not_guessed():
    r = bs.recommend({"carrier": "cellcom", "lines": [line(data_used_gb=10)]}, FEED, HOSTS, today=TODAY)
    assert r["lines"][0]["verdict"] == "missing_price" and r["household"] is None


# ── the Claude call ──────────────────────────────────────────────────────

class _Resp:
    def __init__(self, status, payload):
        self.status_code, self._p, self.text = status, payload, json.dumps(payload)

    def json(self):
        return self._p


def test_read_bill_sends_pdf_and_schema_and_parses(monkeypatch):
    sent = {}
    reading = {"is_mobile_bill": True, "carrier": "partner", "lines": []}

    def fake_post(url, timeout, json, headers):
        sent.update(json=json, headers=headers)
        return _Resp(200, {"stop_reason": "end_turn", "content": [{"type": "text", "text": __import__("json").dumps(reading)}]})

    monkeypatch.setattr(bs.requests, "post", fake_post)
    logged = []
    out = bs.read_bill([{"type": "application/pdf", "data": "QQ=="}, {"type": "image/jpeg", "data": "QQ=="}],
                       "k", record=lambda m, b: logged.append(m), today=TODAY)
    assert out == reading and logged == [bs.DEFAULT_MODEL]
    content = sent["json"]["messages"][0]["content"]
    assert content[0]["type"] == "document" and content[1]["type"] == "image" and content[2]["type"] == "text"
    assert sent["json"]["output_config"]["format"]["schema"] is bs.SCHEMA
    assert sent["json"]["fallbacks"] == "default"
    # the schema can't carry personal identifiers: no such property anywhere
    keys = set()

    def walk(node):
        if isinstance(node, dict):
            keys.update((node.get("properties") or {}).keys())
            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for v in node:
                walk(v)
    walk(bs.SCHEMA)
    assert "plan_name" in keys
    for k in keys:
        assert not any(w in k for w in ("phone", "id_", "address", "account", "customer", "card", "email")), k
    assert not ({"name", "full_name", "owner"} & keys - {"name"}) and "name" in keys   # only the add-on's name


@pytest.mark.parametrize("status,payload,code", [
    (500, {"error": "x"}, "failed"),
    (200, {"stop_reason": "refusal", "content": []}, "declined"),
    (200, {"stop_reason": "max_tokens", "content": []}, "failed"),
    (200, {"stop_reason": "end_turn", "content": [{"type": "text", "text": "not json"}]}, "failed"),
])
def test_read_bill_errors(monkeypatch, status, payload, code):
    monkeypatch.setattr(bs.requests, "post", lambda *a, **k: _Resp(status, payload))
    with pytest.raises(bs.BillScanError) as e:
        bs.read_bill([{"type": "image/png", "data": "QQ=="}], "k")
    assert e.value.code == code


# ── endpoints ────────────────────────────────────────────────────────────

PNG = base64.b64encode(b"\x89PNG\r\n\x1a\n" + b"0" * 64).decode()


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
    monkeypatch.setattr(core, "load_config", lambda: {"anthropic_api_key": "k", "bill_scan_daily_cap": 2})
    monkeypatch.setattr(core, "_record_claude_call", lambda *a, **k: None)
    with core.app.test_client() as c:
        yield c, db


def _reading(**kw):
    r = {"is_mobile_bill": True, "carrier": "pelephone", "billing_period": "2026-11", "total_amount": 94.3,
         "amounts_include_vat": True, "confidence": "high", "notes": "",
         "lines": [line(plan_name="5G MAX", monthly_price=79.9, data_used_gb=20, data_allowance_gb=2000)]}
    r.update(kw)
    return r


def test_scan_requires_consent_and_a_real_file(client, monkeypatch):
    c, _ = client
    assert c.post("/api/mobile/bill/scan", json={"files": [{"type": "image/png", "data": PNG}]}).get_json()["error"] == "consent"
    r = c.post("/api/mobile/bill/scan", json={"consent": True, "files": [{"type": "image/png",
                                                                         "data": base64.b64encode(b"GIF89a....").decode()}]})
    assert r.status_code == 400 and r.get_json()["error"] == "bad_type"      # declared PNG, bytes say otherwise
    r = c.post("/api/mobile/bill/scan", json={"consent": True, "files": [{"type": "text/html", "data": PNG}]})
    assert r.get_json()["error"] == "bad_type"
    assert c.post("/api/mobile/bill/scan", json={"consent": True, "files": []}).get_json()["error"] == "no_files"


def test_scan_happy_path_then_daily_cap(client, monkeypatch):
    c, db = client
    import bill_scan
    monkeypatch.setattr(bill_scan, "read_bill", lambda *a, **k: _reading())
    body = {"consent": True, "sid": "s1", "lang": "he", "files": [{"type": "image/png", "data": PNG}]}
    r = c.post("/api/mobile/bill/scan", json=body)
    assert r.status_code == 200 and r.headers["Cache-Control"] == "no-store"
    j = r.get_json()
    assert j["bill"]["carrier"] == "pelephone"
    assert j["result"]["lines"][0]["recommended"]["carrier"] == "rami_levy"
    # nothing of the file is stored: only anonymous events
    from db import _connect
    conn = _connect(db)
    events = conn.execute("SELECT event_type, tab, carrier FROM mobile_events ORDER BY id").fetchall()
    conn.close()
    assert [tuple(e) for e in events] == [("bill_scan", "bill", None), ("bill_result", "ok", "pelephone")]
    assert c.post("/api/mobile/bill/scan", json=body).status_code == 200
    r = c.post("/api/mobile/bill/scan", json=body)                     # cap = 2 per day
    assert r.status_code == 429 and r.get_json()["error"] == "busy"


def test_scan_not_a_bill_and_declined(client, monkeypatch):
    c, _ = client
    import bill_scan
    body = {"consent": True, "files": [{"type": "image/png", "data": PNG}]}
    monkeypatch.setattr(bill_scan, "read_bill", lambda *a, **k: _reading(is_mobile_bill=False))
    r = c.post("/api/mobile/bill/scan", json=body)
    assert r.status_code == 422 and r.get_json()["error"] == "not_bill"

    def boom(*a, **k):
        raise bill_scan.BillScanError("declined")
    monkeypatch.setattr(bill_scan, "read_bill", boom)
    assert c.post("/api/mobile/bill/scan", json=body).get_json()["error"] == "declined"


def test_recommend_endpoint_takes_a_typed_bill(client):
    c, _ = client
    r = c.post("/api/mobile/bill/recommend", json={"bill": {"carrier": "pelephone", "lines": [
        {"monthly_price": "79.9", "data_used_gb": 20}]}, "track": True})
    assert r.status_code == 200
    assert r.get_json()["result"]["lines"][0]["verdict"] == "switch"
    assert c.post("/api/mobile/bill/recommend", json={"bill": {"lines": []}}).status_code == 400
