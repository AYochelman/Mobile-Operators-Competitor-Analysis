"""US carrier plan catalog for the public US comparison page (/us-plans).

v1 data source: data/us_plans.json, a hand-maintained catalog of each carrier's
OFFICIAL published consumer plans (Big 3 postpaid, their prepaid brands and the
main MVNOs). `python seed_us_plans.py` loads it into SQLite through
`sync_plans`, which diffs against what is stored and logs every price / terms
change to `us_plan_changes`, so the page can show "verified on" dates and a
price history the same way the Israeli pages do. Live scrapers for the carriers
whose pages are reachable over plain HTTP can later call `sync_plans` with the
same row shape.

Row shape (one dict per plan, keys as in data/us_plans.json):
  carrier, plan_name, plan_type (postpaid|prepaid), network, term_months,
  upfront_total, price_by_lines {"1": usd, "2": usd ...} (PER LINE, per month,
  with AutoPay where offered), autopay_discount, intro_price, intro_months,
  regular_price, price_lock_years, data_gb (None = unlimited), priority_data_gb
  (number | "unlimited" | None), hotspot_gb, video_quality, five_g,
  international, perks [..], taxes_included, requires, source_url,
  source_official, verified_at (YYYY-MM-DD), notes, page_price (optional: the
  1-line price as the carrier page prints it when that differs from the catalog
  price, e.g. after a switch promo - used only by us_price_check.py).

All prices are USD.
"""
import json
import os
from datetime import datetime, timezone

import db

CATALOG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "us_plans.json")

# Display metadata. url = the carrier's own plans page (click-out target).
CARRIERS = {
    "verizon":           {"name": "Verizon",           "network": "verizon", "kind": "major",   "color": "#cd040b", "url": "https://www.verizon.com/plans/unlimited/"},
    "att":               {"name": "AT&T",              "network": "att",     "kind": "major",   "color": "#009fdb", "url": "https://www.att.com/plans/unlimited-data-plans/"},
    "tmobile":           {"name": "T-Mobile",          "network": "tmobile", "kind": "major",   "color": "#e20074", "url": "https://www.t-mobile.com/cell-phone-plans"},
    "visible":           {"name": "Visible",           "network": "verizon", "kind": "prepaid", "color": "#1800ff", "url": "https://www.visible.com/plans"},
    "total_wireless":    {"name": "Total Wireless",    "network": "verizon", "kind": "prepaid", "color": "#0a2d6e", "url": "https://www.totalwireless.com/plans"},
    "straight_talk":     {"name": "Straight Talk",     "network": "verizon", "kind": "prepaid", "color": "#c8102e", "url": "https://www.straighttalk.com/plans"},
    "cricket":           {"name": "Cricket",           "network": "att",     "kind": "prepaid", "color": "#00953a", "url": "https://www.cricketwireless.com/cell-phone-plans"},
    "metro":             {"name": "Metro by T-Mobile", "network": "tmobile", "kind": "prepaid", "color": "#6c2bd9", "url": "https://www.metrobyt-mobile.com/cell-phone-plans"},
    "mint":              {"name": "Mint Mobile",       "network": "tmobile", "kind": "mvno",    "color": "#2db37c", "url": "https://www.mintmobile.com/plans/"},
    "us_mobile":         {"name": "US Mobile",         "network": "multi",   "kind": "mvno",    "color": "#1f4fff", "url": "https://www.usmobile.com/plans"},
    "google_fi":         {"name": "Google Fi",         "network": "tmobile", "kind": "mvno",    "color": "#4285f4", "url": "https://fi.google.com/about/plans"},
    "boost":             {"name": "Boost Mobile",      "network": "boost",   "kind": "mvno",    "color": "#f7941d", "url": "https://www.boostmobile.com/plans"},
    "tello":             {"name": "Tello",             "network": "tmobile", "kind": "mvno",    "color": "#ee3a6a", "url": "https://tello.com/plans"},
    "consumer_cellular": {"name": "Consumer Cellular", "network": "multi",   "kind": "mvno",    "color": "#0b6e4f", "url": "https://www.consumercellular.com/shopping/choose/plan"},
    "xfinity":           {"name": "Xfinity Mobile",    "network": "verizon", "kind": "cable",   "color": "#6138f5", "url": "https://www.xfinity.com/mobile/plans"},
    "spectrum":          {"name": "Spectrum Mobile",   "network": "verizon", "kind": "cable",   "color": "#0099d8", "url": "https://www.spectrum.com/mobile/plans"},
}

NETWORKS = {"verizon": "Verizon", "att": "AT&T", "tmobile": "T-Mobile", "boost": "Boost (own + AT&T)", "multi": "Multiple networks"}

_SCHEMA = """
CREATE TABLE IF NOT EXISTS us_plans (
    carrier     TEXT NOT NULL,
    plan_name   TEXT NOT NULL,
    data        TEXT NOT NULL,      -- the full row as JSON
    price_1     REAL,               -- 1-line monthly price, for change detection / SQL
    verified_at TEXT,
    updated_at  TEXT NOT NULL,
    PRIMARY KEY (carrier, plan_name)
);
CREATE TABLE IF NOT EXISTS us_plan_changes (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    carrier     TEXT NOT NULL,
    plan_name   TEXT NOT NULL,
    change_type TEXT NOT NULL,      -- new_plan | removed_plan | price_change | details_change
    old_val     TEXT,
    new_val     TEXT,
    changed_at  TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_us_plan_changes_at ON us_plan_changes(changed_at);
CREATE TABLE IF NOT EXISTS us_events (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    sid         TEXT,
    event_type  TEXT NOT NULL,      -- page_view | carrier_click | lines_pick
    carrier     TEXT,
    plan_name   TEXT,
    lines       INTEGER,
    src         TEXT,
    campaign    TEXT,
    referrer    TEXT,
    ip_hash     TEXT,
    created_at  TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_us_events_at ON us_events(created_at);
"""

# Fields whose change is a "price_change"; any other differing field is "details_change".
_PRICE_FIELDS = ("price_by_lines", "intro_price", "intro_months", "regular_price", "upfront_total", "autopay_discount")
# Bookkeeping fields that never count as a change.
_IGNORED_FIELDS = ("verified_at", "source_url", "source_official", "notes", "page_price")


def ensure_schema(db_path=None):
    conn = db._connect(db_path)
    try:
        conn.executescript(_SCHEMA)
        conn.commit()
    finally:
        conn.close()


def load_catalog(path=CATALOG_PATH):
    with open(path, encoding="utf-8") as f:
        rows = json.load(f)
    return [validate_row(r) for r in rows]


def validate_row(r):
    """Light schema check so a typo in the catalog fails the seed, not the page."""
    for key in ("carrier", "plan_name", "plan_type", "price_by_lines"):
        if not r.get(key):
            raise ValueError(f"us_plans row missing {key}: {r.get('carrier')} / {r.get('plan_name')}")
    if r["carrier"] not in CARRIERS:
        raise ValueError(f"unknown US carrier id {r['carrier']!r} (add it to us_plans.CARRIERS)")
    if r["plan_type"] not in ("postpaid", "prepaid"):
        raise ValueError(f"bad plan_type {r['plan_type']!r} for {r['carrier']} / {r['plan_name']}")
    lines = r["price_by_lines"]
    if "1" not in lines or not isinstance(lines["1"], (int, float)):
        raise ValueError(f"price_by_lines needs a numeric '1' for {r['carrier']} / {r['plan_name']}")
    return r


def _price_1(r):
    return float(r["price_by_lines"]["1"])


def sync_plans(rows, db_path=None, now=None, scope_carriers=None):
    """UPSERT `rows`, log changes to us_plan_changes, delete plans of carriers
    present in `rows` that are no longer listed. Returns the list of changes.

    scope_carriers: carriers this sync is authoritative for (default: every
    carrier that appears in `rows`), so a partial scraper never deletes the
    rest of the catalog."""
    ensure_schema(db_path)
    now = now or datetime.now(timezone.utc).isoformat()
    scope = set(scope_carriers or {r["carrier"] for r in rows})
    conn = db._connect(db_path)
    changes = []
    try:
        stored = {(c, p): json.loads(d) for c, p, d in
                  conn.execute("SELECT carrier, plan_name, data FROM us_plans")}
        seen = set()
        for r in rows:
            key = (r["carrier"], r["plan_name"])
            seen.add(key)
            old = stored.get(key)
            if old is None:
                changes.append((key, "new_plan", None, json.dumps(r["price_by_lines"])))
            else:
                diff_price = {f for f in _PRICE_FIELDS if old.get(f) != r.get(f)}
                diff_other = {f for f in set(old) | set(r)
                              if f not in _PRICE_FIELDS and f not in _IGNORED_FIELDS and old.get(f) != r.get(f)}
                if diff_price:
                    changes.append((key, "price_change",
                                    json.dumps({f: old.get(f) for f in sorted(diff_price)}),
                                    json.dumps({f: r.get(f) for f in sorted(diff_price)})))
                if diff_other:
                    changes.append((key, "details_change",
                                    json.dumps({f: old.get(f) for f in sorted(diff_other)}),
                                    json.dumps({f: r.get(f) for f in sorted(diff_other)})))
            conn.execute(
                "INSERT INTO us_plans (carrier, plan_name, data, price_1, verified_at, updated_at) "
                "VALUES (?, ?, ?, ?, ?, ?) ON CONFLICT(carrier, plan_name) DO UPDATE SET "
                "data=excluded.data, price_1=excluded.price_1, verified_at=excluded.verified_at, "
                "updated_at=excluded.updated_at",
                (r["carrier"], r["plan_name"], json.dumps(r, ensure_ascii=False), _price_1(r),
                 r.get("verified_at"), now))
        for key, old in stored.items():
            if key[0] in scope and key not in seen:
                changes.append((key, "removed_plan", json.dumps(old.get("price_by_lines")), None))
                conn.execute("DELETE FROM us_plans WHERE carrier=? AND plan_name=?", key)
        for (carrier, plan), ctype, old_v, new_v in changes:
            conn.execute(
                "INSERT INTO us_plan_changes (carrier, plan_name, change_type, old_val, new_val, changed_at) "
                "VALUES (?, ?, ?, ?, ?, ?)", (carrier, plan, ctype, old_v, new_v, now))
        conn.commit()
    finally:
        conn.close()
    return [{"carrier": k[0], "plan_name": k[1], "change_type": t, "old_val": o, "new_val": n}
            for k, t, o, n in changes]


def _lines_prices(lines_map):
    """Per-line price for 1..5 lines. A plan that lists ONLY the 1-line price is
    priced the same per line (no multi-line ladder). A plan with a ladder keeps
    None for every line count the carrier does not publish (AT&T shows only 1
    and 4 lines): the page says "not published" instead of guessing."""
    listed = {k: float(v) for k, v in lines_map.items() if isinstance(v, (int, float))}
    if set(listed) == {"1"}:
        return {str(n): listed["1"] for n in range(1, 6)}
    return {str(n): listed.get(str(n)) for n in range(1, 6)}


def _cost_24(r):
    """Total cost of one line over 24 months (intro period, then regular price)."""
    p1 = _price_1(r)
    intro, months, regular = r.get("intro_price"), r.get("intro_months"), r.get("regular_price")
    if intro is not None and months and regular is not None:
        m = min(int(months), 24)
        return round(intro * m + regular * (24 - m), 2)
    return round(p1 * 24, 2)


def assemble(db_path=None):
    """Public payload for /api/us/compare."""
    ensure_schema(db_path)
    conn = db._connect(db_path)
    try:
        rows = conn.execute("SELECT data, updated_at FROM us_plans").fetchall()
        recent = conn.execute(
            "SELECT carrier, plan_name, change_type, old_val, new_val, changed_at FROM us_plan_changes "
            "WHERE change_type IN ('price_change', 'new_plan') ORDER BY changed_at DESC LIMIT 400").fetchall()
    finally:
        conn.close()
    last_change = {}
    for c, p, t, o, n, at in recent:
        last_change.setdefault((c, p), {"type": t, "at": at})
    plans, updated = [], None
    for data, upd in rows:
        r = json.loads(data)
        meta = CARRIERS.get(r["carrier"], {})
        lines = _lines_prices(r["price_by_lines"])
        unlimited = r.get("data_gb") is None
        p1 = lines["1"]
        plans.append({
            "id": f"{r['carrier']}|{r['plan_name']}",
            "carrier": r["carrier"],
            "plan_name": r["plan_name"],
            "plan_type": r["plan_type"],
            "network": r.get("network") or meta.get("network"),
            # rows sharing a group (e.g. Mint's 3/6/12-month terms of one plan)
            # render as ONE card with a term switch
            "group": r.get("group"),
            "term_months": r.get("term_months") or 1,
            "upfront_total": r.get("upfront_total"),
            "price_by_lines": lines,
            "multi_line": len([v for v in r["price_by_lines"].values() if isinstance(v, (int, float))]) > 1,
            "autopay_discount": r.get("autopay_discount"),
            "intro_price": r.get("intro_price"),
            "intro_months": r.get("intro_months"),
            "regular_price": r.get("regular_price"),
            "cost_24": _cost_24(r),
            "price_lock_years": r.get("price_lock_years"),
            "data_gb": r.get("data_gb"),
            "unlimited": unlimited,
            "price_per_gb": None if unlimited or not r.get("data_gb") else round(p1 / r["data_gb"], 2),
            "priority_data_gb": r.get("priority_data_gb"),
            "hotspot_gb": r.get("hotspot_gb"),       # number | "unlimited" | None
            "hotspot_note": r.get("hotspot_note"),   # e.g. speed cap "up to 5 Mbps"
            "video_quality": r.get("video_quality"),
            "five_g": bool(r.get("five_g")),
            "international": r.get("international"),
            "perks": r.get("perks") or [],
            "taxes_included": bool(r.get("taxes_included")),
            "requires": r.get("requires"),
            "source_url": r.get("source_url") or meta.get("url"),
            "verified_at": r.get("verified_at"),
            "last_change": last_change.get((r["carrier"], r["plan_name"])),
        })
        if upd and (updated is None or upd > updated):
            updated = upd
    plans.sort(key=lambda p: (p["price_by_lines"]["1"] or 0))
    carriers = []
    for cid, meta in CARRIERS.items():
        mine = [p for p in plans if p["carrier"] == cid]
        if not mine:
            continue
        carriers.append({"id": cid, "name": meta["name"], "network": meta["network"],
                         "network_name": NETWORKS.get(meta["network"]), "kind": meta["kind"],
                         "color": meta["color"], "url": meta["url"], "count": len(mine),
                         "min_price": min(p["price_by_lines"]["1"] for p in mine)})
    verified = [p["verified_at"] for p in plans if p["verified_at"]]
    return {"plans": plans, "carriers": carriers, "networks": NETWORKS,
            "verified_at": max(verified) if verified else None,
            "updated_at": updated or datetime.now(timezone.utc).isoformat()}


US_EVENT_TYPES = ("page_view", "carrier_click", "lines_pick")


def log_event(event_type, sid=None, carrier=None, plan_name=None, lines=None, src=None,
              campaign=None, referrer=None, ip_hash=None, db_path=None):
    if event_type not in US_EVENT_TYPES:
        return False
    if carrier is not None and carrier not in CARRIERS:
        carrier = None
    try:
        lines = int(lines) if lines is not None else None
        if lines is not None and not 1 <= lines <= 10:
            lines = None
    except (TypeError, ValueError):
        lines = None
    ensure_schema(db_path)
    conn = db._connect(db_path)
    try:
        conn.execute(
            "INSERT INTO us_events (sid, event_type, carrier, plan_name, lines, src, campaign, referrer, ip_hash, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            ((sid or "")[:40] or None, event_type, carrier, (plan_name or "")[:120] or None, lines,
             (src or "")[:60] or None, (campaign or "")[:80] or None, (referrer or "")[:120] or None,
             ip_hash, datetime.now(timezone.utc).isoformat()))
        conn.commit()
    finally:
        conn.close()
    return True
