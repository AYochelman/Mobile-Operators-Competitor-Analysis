"""US coverage by ZIP (us_coverage.py + POST /api/us/coverage): rollup maths,
lookup and the endpoint. Synthetic hexagons; no FCC or Census download."""
import gzip
import json

import numpy as np
import pytest

import us_coverage as uc
from app import app as flask_app

h3i = pytest.importorskip("h3.api.basic_int")


def _children(lat, lng, n):
    """A res-8 cell and its first n res-9 children."""
    p = h3i.latlng_to_cell(lat, lng, 8)
    return p, sorted(h3i.cell_to_children(p, 9))[:n]


def test_parent_matches_h3():
    p, kids = _children(40.75, -73.99, 7)
    assert set(uc.h3_parent_array(np.array(kids, dtype=np.uint64), 8).tolist()) == {p}


def test_file_counts_dedupes_rows():
    p, kids = _children(40.75, -73.99, 3)
    parents, counts = uc.file_counts(kids + kids)   # same hexagon listed twice (env / speed tier)
    assert parents.tolist() == [p] and counts.tolist() == [3]


def test_merge_caps_at_seven():
    p, kids = _children(40.75, -73.99, 5)
    a = uc.file_counts(kids)
    u, k = uc.merge_counts([a, a])                  # same cell from two state files
    assert u.tolist() == [p] and k.tolist() == [7]


def test_accumulate_and_pct():
    pa, ka = _children(40.75, -73.99, 7)            # fully covered cell
    pb, kb = _children(34.05, -118.24, 2)           # 2 of 7 covered
    pc_ = h3i.latlng_to_cell(41.88, -87.63, 8)      # not covered
    cells = np.array(sorted([pa, pb, pc_]), dtype=np.uint64)
    owner = {pa: 0, pb: 1, pc_: 1}                  # zcta 0 = [pa], zcta 1 = [pb, pc]
    zidx = np.array([owner[int(c)] for c in cells], dtype=np.int32)
    u, k = uc.merge_counts([uc.file_counts(ka + kb)])
    acc = uc.accumulate(cells, zidx, 2, u, k)
    assert acc.tolist() == [7, 2]
    den = np.bincount(zidx, minlength=2) * 7
    covered = {layer: acc for layer in uc.LAYERS}
    t = uc.pct_table(["10001", "90012"], den, covered)
    assert t["10001"][0] == 100 and t["90012"][0] == 14


def _write(tmp_path, rows):
    p = tmp_path / "cov.json.gz"
    with gzip.open(p, "wt", encoding="utf-8") as f:
        json.dump({"as_of": "2025-12-31", "source": "FCC", "layers": list(uc.LAYERS), "z": rows}, f)
    return str(p)


def test_lookup(tmp_path):
    path = _write(tmp_path, {"10001": [99, 97, 100, 88, 100, 99]})
    r = uc.lookup("10001", path)
    assert r["as_of"] == "2025-12-31"
    assert r["networks"]["verizon"] == {"4g": 99, "5g": 97}
    assert r["networks"]["tmobile"]["5g"] == 99
    assert uc.lookup("99999", path) is None
    with pytest.raises(ValueError):
        uc.lookup("1234", path)


def test_endpoint(tmp_path, monkeypatch):
    flask_app.config["TESTING"] = True
    c = flask_app.test_client()
    monkeypatch.setattr(uc, "DATA_PATH", str(tmp_path / "missing.json.gz"))
    r = c.post("/api/us/coverage", json={"zip": "10001"})
    assert r.status_code == 404 and r.get_json()["reason"] == "no_data"
    monkeypatch.setattr(uc, "DATA_PATH", _write(tmp_path, {"10001": [99, 97, 100, 88, 100, 99]}))
    assert c.post("/api/us/coverage", json={"zip": "10001"}).get_json()["networks"]["att"]["4g"] == 100
    r = c.post("/api/us/coverage", json={"zip": "00000"})
    assert r.status_code == 404 and r.get_json()["reason"] == "no_zip_area"
    assert c.post("/api/us/coverage", json={"zip": "1e3"}).status_code == 400
