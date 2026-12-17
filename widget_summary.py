"""One small payload for the iPhone Home Screen widget (ios-widget/, outside git).

The widget refreshes every hour through the ngrok edge, whose free plan allows
20,000 requests a month (spent on 2026-11-27). So everything the widget shows
comes from ONE request, `GET /api/widget-summary`, instead of one per feed:

- `items`: the moves of the last WINDOW_DAYS days, newest first - the domestic,
  roaming, reseller (below-the-line) and content change logs plus the banner
  campaign switches. Global eSIM is left out on purpose (hundreds of moves a
  day would bury the rest). Repeats and launch+removal flaps are netted out
  the same way the /setup alerts do (`dashboard_setup._net_changes`).
- `counts`: the full number of moves in the last WINDOW_DAYS days and per week
  for the last WEEKS weeks (oldest first), counted before `items` is capped, so
  the widget's "30 days" number and its 8-week bars are not limited to the rows
  it keeps.
- `cheapest`: the cheapest plan now in a few fixed buckets, from the same
  normalized feed /mobile-deals uses, for the widget's quiet days.

Pure: the route in app.py reads the tables and passes rows in.
"""
from datetime import date, datetime, timedelta

WINDOW_DAYS = 30
WEEKS = 8
FETCH_DAYS = WEEKS * 7      # what the route reads, for the weekly counts
MAX_ITEMS = 120
CATEGORIES = ("domestic", "abroad", "resellers", "content")

_KIND = {"new_plan": "add", "removed_plan": "gone", "trial_change": "terms"}

# The quiet-day buckets: (key, label, test on a /mobile-deals feed plan).
# 10GB+ keeps "cheapest" off the 100MB starter packs, and the buckets were
# chosen on the live rate cards (2026-12-17) to land on three different plans.
_GB = lambda p, n: bool(p.get("unlimited") or (p.get("data_gb") or 0) >= n)
BUCKETS = (
    ("any", "הכי זול", lambda p: _GB(p, 10)),
    ("5g", "דור 5", lambda p: p["facets"].get("five_g")),
    ("big", "1000GB ומעלה", lambda p: _GB(p, 1000)),
)


def _num(v):
    try:
        return float(str(v).replace(",", "").strip())
    except (TypeError, ValueError):
        return None


def _kind(change):
    t = change.get("change_type")
    if t == "price_change":
        old, new = _num(change.get("old_val")), _num(change.get("new_val"))
        if old is None or new is None or old == new:
            return None
        return "up" if new > old else "down"
    return _KIND.get(t)


def _clean(s, limit=160):
    return " ".join(str(s or "").split())[:limit]


def change_items(changes, reseller_names=None):
    """Change-log rows (oldest first, as db.get_changes_since returns them) ->
    widget items, newest first. Rows that are not a launch, a removal, a real
    price move or (content) a benefit change are dropped."""
    from dashboard_setup import _net_changes
    names = reseller_names or {}
    out = []
    for c in _net_changes([c for c in changes if c.get("category") in CATEGORIES]):
        k = _kind(c)
        if not k or (k == "terms" and c["category"] != "content"):
            continue
        # A reseller offer that ends is routine (one site restyling its page drops
        # a dozen rows in a run) and would bury the rest: keep its launches and
        # price moves only.
        if k == "gone" and c["category"] == "resellers":
            continue
        item = {"cat": c["category"], "c": c.get("carrier"), "p": _clean(c.get("plan_name")),
                "k": k, "o": c.get("old_val"), "n": c.get("new_val"), "at": c.get("changed_at")}
        if c.get("reseller_id"):
            item["src"] = _clean(names.get(c["reseller_id"], c["reseller_id"]), 60)
        if item["c"] and item["p"] and item["at"]:
            out.append(item)
    out.sort(key=lambda i: i["at"], reverse=True)
    return out


def campaign_items(rows, sources):
    """banner_vision.recent_changes rows -> widget items. `sources` is
    {banner_key: {carrier, kind, name}} of the banners to keep (domestic)."""
    out = []
    for r in rows:
        src = sources.get(r.get("banner_key"))
        head = _clean(r.get("headline") or r.get("offer"), 120)
        if not src or not head or r.get("confidence") == "low":
            continue
        out.append({"cat": "campaign", "c": r.get("carrier") or src["carrier"], "p": head, "k": "campaign",
                    "o": None, "n": _clean(r.get("price_text"), 40) or None, "at": r.get("first_seen_at"),
                    "store": src.get("kind") == "store"})
    return [i for i in out if i["at"]]


def cheapest(plans, carriers):
    """The cheapest plan now in each of BUCKETS, among plans a person can simply
    buy: a known carrier, a price, data, no kosher / voice-only / data-only line,
    and no price that holds only with several lines."""
    ok = [p for p in plans
          if p.get("carrier") in carriers and (p.get("price") or 0) > 0
          and not p.get("voice_only") and not p.get("price_conditional")
          and not p["facets"].get("kosher") and not p["facets"].get("data_only")]
    out = []
    for key, label, test in BUCKETS:
        best = min((p for p in ok if test(p)), key=lambda p: (p["price"], -(p.get("data_gb") or 1e6)), default=None)
        if best:
            out.append({"key": key, "label": label, "c": best["carrier"], "p": _clean(best["plan_name"], 80),
                        "price": best["price"], "gb": None if best.get("unlimited") else best.get("data_gb")})
    return out


def _day(at):
    try:
        return date.fromisoformat(str(at)[:10])
    except ValueError:
        return None


def counts(items, today):
    """{"days": moves in the last WINDOW_DAYS days (today included),
    "weeks": WEEKS counts, oldest first, each a 7-day stretch ending today}."""
    weeks, days = [0] * WEEKS, 0
    for i in items:
        d = _day(i["at"])
        if d is None or d > today:
            continue
        back = (today - d).days
        if back < WINDOW_DAYS:
            days += 1
        if back // 7 < WEEKS:
            weeks[WEEKS - 1 - back // 7] += 1
    return {"days": days, "weeks": weeks}


def build(changes, campaigns, plans, carriers, sources, reseller_names=None, now=None):
    """`changes` / `campaigns` cover FETCH_DAYS days (for the weekly counts);
    `items` keeps the last WINDOW_DAYS of them. `carriers` = the carrier ids to
    show (the route leaves out a workspace's hidden self-carrier here, so the
    cheapest buckets fall to the next carrier)."""
    now = now or datetime.now()
    every = [i for i in change_items(changes, reseller_names) + campaign_items(campaigns, sources)
             if i["c"] in carriers]
    every.sort(key=lambda i: i["at"], reverse=True)
    since = (now - timedelta(days=WINDOW_DAYS)).isoformat()
    items = [i for i in every if i["at"] >= since]
    return {"generated_at": now.isoformat(timespec="seconds"),
            "window_days": WINDOW_DAYS, "items": items[:MAX_ITEMS],
            "counts": counts(every, now.date()),
            "cheapest": cheapest(plans, carriers)}

