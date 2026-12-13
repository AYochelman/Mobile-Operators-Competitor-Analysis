"""Export the US Plan Compare data as static files for the standalone site.

The standalone site (npm run build:us -> dist-us/) is served by Netlify on its
own domain and must not depend on the Flask box at home (ngrok's free plan is
20,000 requests a month, and the box can be off). So the two read endpoints are
baked into plain files at build time:

  <out>/data/us-compare.json        = the /api/us/compare payload (us_plans.assemble)
  <out>/data/cov/<3 digits>.json    = the ZIP areas of data/us_coverage.json.gz,
                                      split by the first 3 digits of the ZIP
                                      (~900 files, a few KB each), so a coverage
                                      check downloads one small file and the
                                      full ZIP never reaches any server log

The plans come from data/us_plans.json (the hand-kept catalog, the source of
truth), run through the same us_plans.assemble the API uses, in a throw-away
database - so a build gives the same result on any machine or checkout. --db
reads an existing SQLite database instead (the live one carries the price-change
history behind the "Price changed <date>" note).

    python scripts/export_us_static.py mass-market-app/dist-us
    python scripts/export_us_static.py mass-market-app/dist-us --db data/plans.db
"""
import argparse
import gzip
import json
import os
import sys
import tempfile
from datetime import date, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

import us_coverage  # noqa: E402
import us_plans  # noqa: E402

STALE_DAYS = 45


def _write_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, separators=(",", ":"))


def compare_payload(db_path=None):
    if db_path:
        return us_plans.assemble(db_path)
    with tempfile.TemporaryDirectory() as tmp:
        tmp_db = os.path.join(tmp, "us.db")
        us_plans.sync_plans(us_plans.load_catalog(), db_path=tmp_db)
        payload = us_plans.assemble(tmp_db)
    for p in payload["plans"]:
        p["last_change"] = None  # a fresh seed marks every plan "new"; that is not news
    return payload


def coverage_shards(cov_path=None):
    """{prefix: {as_of, source, layers, z: {zip: [...]}}} from the coverage file."""
    path = cov_path or us_coverage.DATA_PATH
    with gzip.open(path, "rt", encoding="utf-8") as f:
        data = json.load(f)
    head = {"as_of": data.get("as_of"), "source": data.get("source"),
            "layers": data.get("layers") or list(us_coverage.LAYERS)}
    shards = {}
    for z, row in data.get("z", {}).items():
        shards.setdefault(z[:3], {**head, "z": {}})["z"][z] = row
    return shards


def stale_plans(payload, today=None, days=STALE_DAYS):
    today = today or date.today()
    out = []
    for p in payload["plans"]:
        v = p.get("verified_at")
        try:
            age = (today - datetime.strptime(v, "%Y-%m-%d").date()).days if v else None
        except ValueError:
            age = None
        if age is None or age > days:
            out.append((p["carrier"], p["plan_name"], v))
    return out


def export(out_dir, db_path=None, cov_path=None):
    payload = compare_payload(db_path)
    if not payload["plans"]:
        raise SystemExit("export_us_static: no US plans in the catalog - refusing to build an empty site")
    _write_json(os.path.join(out_dir, "data", "us-compare.json"), payload)
    shards = coverage_shards(cov_path)
    for prefix, shard in shards.items():
        _write_json(os.path.join(out_dir, "data", "cov", f"{prefix}.json"), shard)
    return payload, shards


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("out_dir", help="the built site folder, e.g. mass-market-app/dist-us")
    ap.add_argument("--db", help="read this SQLite database instead of data/us_plans.json")
    args = ap.parse_args(argv)
    payload, shards = export(args.out_dir, db_path=args.db)
    zips = sum(len(s["z"]) for s in shards.values())
    print(f"export_us_static: {len(payload['plans'])} plans, verified_at {payload['verified_at']}; "
          f"coverage {zips} ZIPs in {len(shards)} files -> {os.path.join(args.out_dir, 'data')}")
    stale = stale_plans(payload)
    if stale:
        print(f"export_us_static: WARNING {len(stale)} plan(s) not verified in {STALE_DAYS} days:")
        for c, p, v in stale:
            print(f"  {c} / {p} (verified {v or 'never'})")


if __name__ == "__main__":
    main()
