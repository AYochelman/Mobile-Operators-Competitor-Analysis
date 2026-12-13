"""export_us_static: compare payload from the catalog + coverage shards."""
import gzip
import json
import os
import sys
from datetime import date

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))
import export_us_static as ex  # noqa: E402


def test_export_writes_compare_and_shards(tmp_path):
    cov = tmp_path / "cov.json.gz"
    with gzip.open(cov, "wt", encoding="utf-8") as f:
        json.dump({"as_of": "2026-06-30", "source": "FCC", "layers": ["verizon_4g"],
                   "z": {"10001": [99], "10002": [97], "99501": [80]}}, f)
    out = tmp_path / "site"
    payload, shards = ex.export(str(out), cov_path=str(cov))
    assert payload["plans"] and all(p["last_change"] is None for p in payload["plans"])
    assert json.loads((out / "data" / "us-compare.json").read_text("utf-8"))["plans"]
    s100 = json.loads((out / "data" / "cov" / "100.json").read_text("utf-8"))
    assert s100["z"] == {"10001": [99], "10002": [97]} and s100["layers"] == ["verizon_4g"]
    assert sorted(shards) == ["100", "995"]


def test_stale_plans():
    pl = {"plans": [{"carrier": "a", "plan_name": "x", "verified_at": "2026-12-01"},
                    {"carrier": "b", "plan_name": "y", "verified_at": "2026-09-01"},
                    {"carrier": "c", "plan_name": "z", "verified_at": None}]}
    assert [s[0] for s in ex.stale_plans(pl, today=date(2026, 12, 5))] == ["b", "c"]
