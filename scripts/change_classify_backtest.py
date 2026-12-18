"""Replay the archive snapshots through change_detector and show what the
rename / promo classification would have logged differently.

Read-only. For every carrier, consecutive daily snapshots (archive_snapshots,
plan_type domestic / abroad) are diffed twice - raw (classify=False) and
classified - and every day where the two differ is printed.

    python scripts/change_classify_backtest.py [--days 180] [--type domestic|abroad|all]
"""
import argparse
import json
import os
import sqlite3
import sys
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import db  # noqa: E402
from change_detector import detect_changes  # noqa: E402


def _snapshots(conn, plan_type, since):
    rows = conn.execute(
        "SELECT carrier, snapshot_date, plans_json FROM archive_snapshots "
        "WHERE plan_type = ? AND snapshot_date >= ? ORDER BY carrier, snapshot_date",
        (plan_type, since)).fetchall()
    by_carrier = {}
    for carrier, day, blob in rows:
        try:
            plans = json.loads(db._archive_decode(blob))
        except (ValueError, TypeError):
            continue
        if isinstance(plans, list) and plans:
            by_carrier.setdefault(carrier, []).append((day, plans))
    return by_carrier


def _line(c):
    ct = c["change_type"]
    note = f"   [{c['note']}]" if c.get("note") else ""
    if ct == "new_plan":
        return f"+ {c['plan_name']} ({c['new_val']}){note}"
    if ct == "removed_plan":
        return f"- {c['plan_name']} ({c['old_val']}){note}"
    return f"{ct}: {c['plan_name']}: {c['old_val']} -> {c['new_val']}{note}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=180)
    ap.add_argument("--type", default="all", choices=["domestic", "abroad", "all"])
    ap.add_argument("--db", default=os.environ.get("MOCA_DB") or
                    os.path.join(os.path.dirname(db.__file__), "data", "plans.db"))
    args = ap.parse_args()
    since = (date.today() - timedelta(days=args.days)).isoformat()
    conn = sqlite3.connect(f"file:{args.db}?mode=ro", uri=True)
    types = ["domestic", "abroad"] if args.type == "all" else [args.type]
    totals = {"raw": {}, "classified": {}}
    for plan_type in types:
        print(f"\n===== {plan_type} (since {since}) =====")
        for carrier, snaps in sorted(_snapshots(conn, plan_type, since).items()):
            for (d0, old), (d1, new) in zip(snaps, snaps[1:]):
                raw = detect_changes(old, new, classify=False)
                cls = detect_changes(old, new)
                for c in raw:
                    totals["raw"][c["change_type"]] = totals["raw"].get(c["change_type"], 0) + 1
                for c in cls:
                    k = c["change_type"] + ("+note" if c.get("note") else "")
                    totals["classified"][k] = totals["classified"].get(k, 0) + 1
                if [(_line(c)) for c in raw] == [(_line(c)) for c in cls]:
                    continue
                print(f"\n{carrier} {d0} -> {d1}")
                print("  raw:")
                for c in raw:
                    if c["change_type"] in ("new_plan", "removed_plan"):
                        print("    " + _line(c))
                print("  classified:")
                for c in cls:
                    if c["change_type"] in ("new_plan", "removed_plan") or c.get("note"):
                        print("    " + _line(c))
    print("\n===== totals =====")
    for k in ("raw", "classified"):
        print(k, dict(sorted(totals[k].items())))


if __name__ == "__main__":
    main()
