"""Load data/us_plans.json (the hand-maintained US carrier plan catalog) into
SQLite and print what changed since the last run.

    python seed_us_plans.py            # sync and log changes to us_plan_changes
    python seed_us_plans.py --dry-run  # validate the JSON only

Edit data/us_plans.json when a carrier changes its plans: update the numbers,
the source_url and verified_at (the page shows that date on every card).
The running Flask serves the new data after its plan cache expires.
"""
import sys

import us_plans


def main():
    rows = us_plans.load_catalog()
    carriers = sorted({r["carrier"] for r in rows})
    print(f"{len(rows)} plans, {len(carriers)} carriers: {', '.join(carriers)}")
    if "--dry-run" in sys.argv:
        return
    changes = us_plans.sync_plans(rows)
    if not changes:
        print("no changes")
    for c in changes:
        print(f"  {c['change_type']:<15} {c['carrier']:<18} {c['plan_name']}")


if __name__ == "__main__":
    main()
