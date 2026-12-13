"""Anonymous statistics of the bills read on /mobile-deals ("ניתוח חשבון").

Every bill that is scanned (or typed in) leaves ONE row in `bill_stats` and one
row per subscriber line in `bill_stat_lines`, built from the NORMALIZED bill
(bill_scan.normalize_bill - its schema has no field for a name, number, ID,
address or account, and its free text is scrubbed of digit runs and e-mails)
plus the recommendation the visitor got.

Deliberately NOT stored: the file, the time of day (only the date), the IP,
the browser-session id, the user agent, the reading's `notes`, and anything
that ties a row to a visitor or to a mobile_events row. The only link back is a
random `edit_key` handed to the browser, so a correction made in the same visit
replaces the row instead of adding a second one; it is erased after
EDIT_HOURS, after which nobody can find "their" row again.

This module is pure (rows in, rows / numbers out); storage lives in db.py
(save_bill_stat / update_bill_stat / get_bill_stat_rows) and the endpoints in
api/mobile.py.
"""
from __future__ import annotations

import ipaddress
import statistics
from collections import Counter, defaultdict
from datetime import date, timedelta

EDIT_HOURS = 6              # a same-visit correction may replace its row this long
MIN_GROUP = 3               # breakdown rows with fewer bills show counts only
MANUAL_DAILY_CAP = 300      # typed bills stored per day (scans have their own caps)

BILL_COLUMNS = (
    "day", "source", "corrected", "carrier", "carrier_other", "billing_period",
    "lines", "priced_lines", "total_amount", "plans_monthly", "addons_monthly",
    "devices_monthly", "roaming_amount", "current_annual", "best_annual",
    "saving_annual", "verdict", "best_single_carrier", "best_single_saving",
    "confidence", "lang", "is_test",
)
LINE_COLUMNS = (
    "idx", "line_type", "plan_name", "monthly_price", "list_price", "discount_end",
    "discount_months_left", "data_allowance_gb", "data_unlimited", "data_used_gb",
    "minutes_used", "is_5g", "addons_count", "addons_monthly", "addon_names",
    "device_installment", "device_installments_left", "roaming_charges", "need_gb",
    "need_basis", "verdict", "rec_carrier", "rec_plan", "rec_reason", "rec_annual",
    "current_annual", "saving_annual", "alternatives",
)


# ── building rows ─────────────────────────────────────────────────────────

def is_test_ip(ip):
    """Loopback / private address = the operator testing from the box or the
    LAN, not a visitor (public traffic arrives through the tunnel with the
    visitor's address in CF-Connecting-IP / X-Forwarded-For)."""
    if not ip:
        return True
    try:
        a = ipaddress.ip_address(ip.strip())
    except ValueError:
        return False
    return a.is_loopback or a.is_private


def _sum(values):
    vals = [v for v in values if v is not None]
    return round(sum(vals), 2) if vals else None


def _months_left(end_month, today):
    if not end_month:
        return None
    try:
        y, m = (int(x) for x in end_month.split("-"))
    except ValueError:
        return None
    return max(0, (y * 12 + m) - (today.year * 12 + today.month) + 1)


def bill_row(bill, result, source, lang=None, is_test=False, today=None, corrected=False):
    """The bill_stats row for a normalized bill and its recommendation."""
    today = today or date.today()
    lines = bill.get("lines") or []
    hh = (result or {}).get("household") or {}
    single = hh.get("best_single") or {}
    priced = [ln for ln in lines if ln.get("monthly_price") is not None]
    return {
        "day": today.isoformat(),
        "source": "manual" if source == "manual" else "scan",
        "corrected": 1 if corrected else 0,
        "carrier": bill.get("carrier"),
        "carrier_other": 1 if bill.get("carrier_other") else 0,
        "billing_period": bill.get("billing_period"),
        "lines": len(lines),
        "priced_lines": len(priced),
        "total_amount": bill.get("total_amount"),
        "plans_monthly": _sum(ln.get("monthly_price") for ln in priced),
        "addons_monthly": _sum(a.get("monthly_price") for ln in lines for a in ln.get("addons") or []),
        "devices_monthly": _sum(ln.get("device_installment") for ln in lines),
        "roaming_amount": _sum(ln.get("roaming_charges") for ln in lines),
        "current_annual": hh.get("current_annual"),
        "best_annual": hh.get("best_annual"),
        "saving_annual": hh.get("saving_annual"),
        "verdict": hh.get("verdict"),
        "best_single_carrier": single.get("carrier"),
        "best_single_saving": single.get("saving_annual"),
        "confidence": bill.get("confidence") if source != "manual" else None,
        "lang": (lang or "")[:5] or None,
        "is_test": 1 if is_test else 0,
    }


def line_rows(bill, result, today=None):
    """One bill_stat_lines row per line (without bill_id)."""
    today = today or date.today()
    outs = (result or {}).get("lines") or []
    rows = []
    for i, ln in enumerate(bill.get("lines") or []):
        lo = outs[i] if i < len(outs) else {}
        rec = lo.get("recommended") or {}
        addons = ln.get("addons") or []
        rows.append({
            "idx": i,
            "line_type": ln.get("line_type") or "phone",
            "plan_name": (ln.get("plan_name") or "")[:80] or None,
            "monthly_price": ln.get("monthly_price"),
            "list_price": ln.get("list_price"),
            "discount_end": ln.get("discount_end"),
            "discount_months_left": _months_left(ln.get("discount_end"), today),
            "data_allowance_gb": ln.get("data_allowance_gb"),
            "data_unlimited": 1 if ln.get("data_unlimited") else 0,
            "data_used_gb": ln.get("data_used_gb"),
            "minutes_used": ln.get("minutes_used"),
            "is_5g": 1 if ln.get("is_5g") else 0,
            "addons_count": len(addons),
            "addons_monthly": _sum(a.get("monthly_price") for a in addons),
            # service names only (Norton, ringback tone...), joined with ' | '; scrubbed upstream
            "addon_names": " | ".join(a["name"] for a in addons if a.get("name"))[:300] or None,
            "device_installment": ln.get("device_installment"),
            "device_installments_left": ln.get("device_installments_left"),
            "roaming_charges": ln.get("roaming_charges"),
            "need_gb": lo.get("need_gb"),
            "need_basis": lo.get("need_basis"),
            "verdict": lo.get("verdict"),
            "rec_carrier": rec.get("carrier"),
            "rec_plan": (rec.get("plan_name") or "")[:80] or None,
            "rec_reason": lo.get("reason"),
            "rec_annual": rec.get("annual"),
            "current_annual": lo.get("current_annual"),
            "saving_annual": rec.get("saving_annual"),
            "alternatives": len(lo.get("alternatives") or []),
        })
    return rows


# ── summary ───────────────────────────────────────────────────────────────

def _r(v, nd=1):
    return None if v is None else round(v, nd)


def _avg(values, nd=1):
    vals = [v for v in values if v is not None]
    return _r(sum(vals) / len(vals), nd) if vals else None


def _median(values, nd=1):
    vals = [v for v in values if v is not None]
    return _r(statistics.median(vals), nd) if vals else None


def _pct(values, q, nd=1):
    vals = sorted(v for v in values if v is not None)
    if not vals:
        return None
    if len(vals) == 1:
        return _r(vals[0], nd)
    k = (len(vals) - 1) * q
    lo, hi = int(k), min(int(k) + 1, len(vals) - 1)
    return _r(vals[lo] + (vals[hi] - vals[lo]) * (k - lo), nd)


def _share(part, whole):
    return round(part / whole, 3) if whole else None


def _week(day):
    """Sunday that starts the Israeli week of an ISO day string."""
    d = date.fromisoformat(day)
    return (d - timedelta(days=(d.weekday() + 1) % 7)).isoformat()


# Neutral keys; the page puts them into words.
PRICE_BUCKETS = ((0, 30, "<30"), (30, 50, "30-50"), (50, 70, "50-70"),
                 (70, 100, "70-100"), (100, None, "100+"))
GB_BUCKETS = ((0, 50, "<50"), (50, 200, "50-200"), (200, 500, "200-500"),
              (500, None, "500+"))


def _bucket(v, buckets):
    for lo, hi, label in buckets:
        if v >= lo and (hi is None or v < hi):
            return label
    return None


def summarize(bills, lines, today=None, min_group=MIN_GROUP):
    """Aggregate numbers for the super-admin page. `bills` = bill_stats rows
    (dicts with `id`), `lines` = bill_stat_lines rows (dicts with `bill_id`)."""
    today = today or date.today()
    by_id = {b["id"]: b for b in bills}
    lines = [ln for ln in lines if ln.get("bill_id") in by_id]
    priced = [ln for ln in lines if ln.get("monthly_price") is not None]
    phone_like = [ln for ln in priced if ln.get("line_type") != "kosher"]
    capped = [ln for ln in phone_like if not ln.get("data_unlimited") and ln.get("data_allowance_gb")]
    util = [ln["data_used_gb"] / ln["data_allowance_gb"] for ln in capped if ln.get("data_used_gb") is not None]
    disc = [ln for ln in priced if ln.get("list_price") is not None]
    ending = [ln for ln in disc if ln.get("discount_months_left") is not None and ln["discount_months_left"] <= 12]
    dev = [ln for ln in lines if ln.get("device_installment")]
    add = [ln for ln in lines if ln.get("addons_count")]
    roam = [ln for ln in lines if ln.get("roaming_charges")]
    hh = [b for b in bills if b.get("current_annual") is not None]
    saving_hh = [b for b in hh if (b.get("saving_annual") or 0) > 0]
    verdicts = Counter(b.get("verdict") or "unknown" for b in bills)
    days = sorted(b["day"] for b in bills)

    # by issuing carrier
    groups = defaultdict(list)
    for b in bills:
        groups[b.get("carrier") or ("other" if b.get("carrier_other") else "unknown")].append(b)
    lines_of = defaultdict(list)
    for ln in priced:
        b = by_id[ln["bill_id"]]
        lines_of[b.get("carrier") or ("other" if b.get("carrier_other") else "unknown")].append(ln)
    by_carrier = []
    for carrier, bs in groups.items():
        ls = lines_of.get(carrier, [])
        row = {"carrier": carrier, "bills": len(bs), "lines": sum(b.get("lines") or 0 for b in bs),
               "suppressed": len(bs) < min_group}
        if not row["suppressed"]:
            caps = [ln for ln in ls if not ln.get("data_unlimited") and ln.get("data_allowance_gb")]
            bh = [b for b in bs if b.get("current_annual") is not None]
            row.update({
                "avg_price": _avg(ln["monthly_price"] for ln in ls),
                "median_price": _median(ln["monthly_price"] for ln in ls),
                "avg_total": _avg(b.get("total_amount") for b in bs),
                "median_allowance": _median(ln["data_allowance_gb"] for ln in caps),
                "unlimited_share": _share(sum(1 for ln in ls if ln.get("data_unlimited")), len(ls)),
                "five_g_share": _share(sum(1 for ln in ls if ln.get("is_5g")), len(ls)),
                "switch_share": _share(sum(1 for b in bh if b.get("verdict") == "switch"), len(bh)),
                "avg_saving": _avg((b.get("saving_annual") for b in bh), 0),
            })
        by_carrier.append(row)
    by_carrier.sort(key=lambda r: (-r["bills"], r["carrier"]))

    rec_to = Counter(ln["rec_carrier"] for ln in lines if ln.get("rec_carrier") and ln.get("verdict") == "switch")
    flows = Counter()
    for ln in lines:
        if ln.get("verdict") == "switch" and ln.get("rec_carrier"):
            b = by_id[ln["bill_id"]]
            flows[(b.get("carrier") or "unknown", ln["rec_carrier"])] += 1

    addons = defaultdict(list)
    for ln in add:
        for name in (ln.get("addon_names") or "").split(" | "):
            if name.strip():
                addons[name.strip()].append(ln)
    addons_top = []
    for name, ls in sorted(addons.items(), key=lambda kv: -len(kv[1]))[:12]:
        addons_top.append({"name": name, "lines": len(ls)})

    weekly = defaultdict(list)
    for b in bills:
        weekly[_week(b["day"])].append(b)
    week_rows = []
    for wk in sorted(weekly):
        ids = {b["id"] for b in weekly[wk]}
        wl = [ln for ln in priced if ln["bill_id"] in ids]
        week_rows.append({"week": wk, "bills": len(weekly[wk]),
                          "avg_line_price": _avg(ln["monthly_price"] for ln in wl),
                          "avg_total": _avg(b.get("total_amount") for b in weekly[wk])})

    price_b = Counter(_bucket(ln["monthly_price"], PRICE_BUCKETS) for ln in priced)
    gb_b = Counter(_bucket(ln["data_allowance_gb"], GB_BUCKETS) for ln in capped)
    gb_b["unlimited"] = sum(1 for ln in phone_like if ln.get("data_unlimited"))

    return {
        "range": {"from": days[0] if days else None, "to": days[-1] if days else None},
        "counts": {
            "bills": len(bills),
            "lines": len(lines),
            "scan": sum(1 for b in bills if b.get("source") == "scan"),
            "manual": sum(1 for b in bills if b.get("source") == "manual"),
            "corrected": sum(1 for b in bills if b.get("corrected")),
            "low_confidence": sum(1 for b in bills if b.get("confidence") == "low"),
        },
        "household": {
            "avg_total": _avg(b.get("total_amount") for b in bills),
            "median_total": _median(b.get("total_amount") for b in bills),
            "avg_plans_monthly": _avg(b.get("plans_monthly") for b in bills),
            "median_plans_monthly": _median(b.get("plans_monthly") for b in bills),
            "avg_lines": _avg((b.get("lines") for b in bills), 2),
            "multi_line_share": _share(sum(1 for b in bills if (b.get("lines") or 0) >= 2), len(bills)),
        },
        "line": {
            "priced": len(priced),
            "avg_price": _avg(ln["monthly_price"] for ln in priced),
            "median_price": _median(ln["monthly_price"] for ln in priced),
            "p25_price": _pct([ln["monthly_price"] for ln in priced], 0.25),
            "p75_price": _pct([ln["monthly_price"] for ln in priced], 0.75),
            "unlimited_share": _share(sum(1 for ln in phone_like if ln.get("data_unlimited")), len(phone_like)),
            "median_allowance": _median(ln["data_allowance_gb"] for ln in capped),
            "median_used": _median(ln.get("data_used_gb") for ln in phone_like),
            "avg_used": _avg(ln.get("data_used_gb") for ln in phone_like),
            "median_utilization": _median(util, 3),
            "five_g_share": _share(sum(1 for ln in priced if ln.get("is_5g")), len(priced)),
            "kosher_share": _share(sum(1 for ln in priced if ln.get("line_type") == "kosher"), len(priced)),
            "data_only_share": _share(sum(1 for ln in priced if ln.get("line_type") == "data_only"), len(priced)),
            "discount_share": _share(len(disc), len(priced)),
            "avg_discount": _avg(ln["list_price"] - ln["monthly_price"] for ln in disc),
            "discount_ending_share": _share(len(ending), len(disc)),
            "device_share": _share(len(dev), len(lines)),
            "avg_device": _avg(ln["device_installment"] for ln in dev),
            "addons_share": _share(len(add), len(lines)),
            "avg_addons": _avg(ln.get("addons_monthly") for ln in add),
            "roaming_share": _share(len(roam), len(lines)),
            "avg_roaming": _avg(ln["roaming_charges"] for ln in roam),
        },
        "savings": {
            "verdicts": dict(verdicts),
            "save_share": _share(len(saving_hh), len(hh)),
            "avg_saving": _avg((b["saving_annual"] for b in saving_hh), 0),
            "median_saving": _median((b["saving_annual"] for b in saving_hh), 0),
            "total_saving": _r(sum(b["saving_annual"] for b in saving_hh), 0) if saving_hh else None,
        },
        "by_carrier": by_carrier,
        "recommended_to": [{"carrier": c, "lines": n} for c, n in rec_to.most_common()],
        "flows": [{"from": f, "to": t, "lines": n} for (f, t), n in flows.most_common(15)],
        "price_buckets": [{"label": label, "lines": price_b.get(label, 0)} for _, _, label in PRICE_BUCKETS],
        "allowance_buckets": ([{"label": label, "lines": gb_b.get(label, 0)} for _, _, label in GB_BUCKETS]
                              + [{"label": "unlimited", "lines": gb_b["unlimited"]}]),
        "addons_top": addons_top,
        "weekly": week_rows,
        "min_group": min_group,
    }
