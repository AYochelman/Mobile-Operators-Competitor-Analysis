"""Show what Tuki's catalog API sends - READ-ONLY, writes nothing to the DB.

Written 2026-12-20 when Tuki started selling unlimited ("ללא הגבלה") packages
that never reached global_plans. The cloud session could not read the API
(Incapsula), so run this on the box, where the scraper itself works:

    python scripts/tuki_dump.py                    # summary + unlimited candidates
    python scripts/tuki_dump.py --country "united states" --out tuki_dump.txt
    python scripts/tuki_dump.py --save tuki_api.json   # whole response, for a fixture / review

--country matches any text field of the country record (Hebrew or English name),
case-insensitive, so it works from a Windows console that mangles Hebrew input.
--out writes the report as UTF-8 (PowerShell 5.1's `>` redirection writes
UTF-16 and Python may fail to print Hebrew into it).

It prints the package fields, every package the scraper would skip (no data
figure and not recognised as unlimited) and every package it now reads as
unlimited, then the plans each scraper function would emit.
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import scraper  # noqa: E402
from scrapers import tuki  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--country", help="text to look for in the country's name fields (Hebrew or English)")
    ap.add_argument("--save", help="write the raw API JSON to this file")
    ap.add_argument("--out", help="write this report to a UTF-8 file instead of the console")
    args = ap.parse_args()
    if args.out:
        sys.stdout = open(args.out, "w", encoding="utf-8")

    data = tuki._tuki_fetch_data()
    if args.save:
        with open(args.save, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
        print(f"saved -> {args.save}")

    packages = data.get("packages", [])
    keys = sorted({k for p in packages for k in p})
    print(f"top-level keys: {sorted(data)}")
    print(f"{len(data.get('countries', []))} countries, {len(data.get('zones', []))} zones, {len(packages)} packages")
    print(f"package fields: {keys}\n")

    # The summary goes first, so a screenshot of the top of the report shows it.
    rate = 3.7
    local = tuki.scrape_tuki_local(None, rate)
    regions = tuki.scrape_tuki_regions(None, rate)
    glob = tuki.scrape_tuki_global(None, rate)
    print(f"scraper output at USD={rate}: local {len(local)} "
          f"({sum(p['data_gb'] is None for p in local)} unlimited), regions {len(regions)} "
          f"({sum(p['data_gb'] is None for p in regions)} unlimited), global {len(glob)}")
    for p in [p for p in local + regions + glob if p["data_gb"] is None][:20]:
        print(f"   {p['plan_name']}  ${p['original_price']}  {p['extras'][1:]}")
    print()
    for key in sorted(data):
        val = data[key]
        if isinstance(val, list) and key not in ("countries", "zones", "packages"):
            print(f"== {key}: {len(val)} items; first: {json.dumps(val[0], ensure_ascii=False)[:400] if val else '-'}")
    print()

    unlimited, skipped = [], []
    for p in packages:
        gb, ok = tuki._tuki_package_gb(p)
        if not ok:
            skipped.append(p)
        elif gb is None:
            unlimited.append(p)
    print(f"== read as UNLIMITED: {len(unlimited)}")
    for p in unlimited[:15]:
        print("  ", json.dumps(p, ensure_ascii=False))
    print(f"\n== SKIPPED (no data figure, not recognised as unlimited): {len(skipped)}")
    for p in skipped[:15]:
        print("  ", json.dumps(p, ensure_ascii=False))

    if args.country:
        by_id = {p["id"]: p for p in packages}
        needle = args.country.strip().lower()
        matches = [c for c in data.get("countries", [])
                   if any(isinstance(v, str) and needle in v.lower() for v in c.values())]
        if not matches:
            print(f"\n== no country matches {args.country!r}")
        for c in matches:
            print(f"\n== {c.get('nameHeb')}: country record")
            print("  ", json.dumps({k: v for k, v in c.items() if k != "countryPackagesIds"}, ensure_ascii=False))
            for pid in c.get("countryPackagesIds", []):
                print("  ", json.dumps(by_id.get(pid), ensure_ascii=False))

    if args.out:
        sys.stdout.close()
        sys.stdout = sys.__stdout__
        print(f"report written to {args.out}")


if __name__ == "__main__":
    scraper  # imported for its side effect: scrapers/* do `import scraper as core`
    main()
