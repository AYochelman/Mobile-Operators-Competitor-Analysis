"""Mobile coverage by US ZIP code, from the FCC National Broadband Map.

Source: the FCC Broadband Data Collection (BDC) mobile coverage files, which
publish each carrier's MODELLED outdoor coverage as H3 resolution-9 hexagons
(about 0.1 km2 each), per state and technology (4G LTE = 400, 5G-NR = 500).
scripts/build_us_coverage.py downloads them (FCC account + API token in
config.json: fcc_bdc_username / fcc_bdc_token) and rolls them up to ZIP
areas (Census ZCTA 2020 shapes):

    pct = covered res-9 hexagons / all res-9 hexagons of the ZIP area

The rollup counts at resolution 8 (7 children per cell): a ZCTA is the set of
res-8 cells whose centre lies inside it; a ZCTA too small to hold a cell centre
(dense downtown ZIPs) is sampled by the cell holding its Census interior point
plus the ring around it. Output: data/us_coverage.json.gz

    {"as_of": "2025-12-31", "built_at": ..., "source": ..., "layers": ["verizon_4g", ...],
     "z": {"10001": [99, 97, 100, 88, 100, 99], ...}}   # percent per layer, same order

The server only reads that file (lookup()); nothing here touches the FCC at
request time. Build-only dependencies (h3, pyshp) are imported inside the
build helpers, so the server never needs them.
"""
import gzip
import json
import os
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(HERE, "data", "us_coverage.json.gz")

NETWORKS = ("verizon", "att", "tmobile")
TECHS = ("4g", "5g")
LAYERS = tuple(f"{n}_{t}" for n in NETWORKS for t in TECHS)
TECH_CODE = {"4g": 400, "5g": 500}

# H3 index layout: resolution in bits 52-55, then 15 three-bit digits, digit i
# at bits 45-3i .. 47-3i. Unused digits below the cell's resolution are 7.
_RES_SHIFT = 52
_RES_MASK = 0xF << _RES_SHIFT


def h3_parent_array(cells, parent_res):
    """Vectorised H3 cell_to_parent for a numpy uint64 array (all cells finer
    than parent_res). Same result as h3.cell_to_parent, without a Python loop
    over tens of millions of hexagons."""
    import numpy as np
    cells = np.asarray(cells, dtype=np.uint64)
    unused = 0
    for i in range(parent_res + 1, 16):
        unused |= 7 << (45 - 3 * i)
    keep = ~np.uint64(_RES_MASK | unused) & np.uint64(0xFFFFFFFFFFFFFFFF)
    return (cells & keep) | np.uint64(parent_res << _RES_SHIFT) | np.uint64(unused)


def accumulate(pair_cells, pair_zcta, n_zcta, covered_parents, covered_counts):
    """Sum covered child counts into ZCTAs.

    pair_cells / pair_zcta: the (res-8 cell, zcta index) membership pairs,
    sorted by cell (a fallback cell can belong to two ZCTAs).
    covered_parents: unique sorted res-8 cells with coverage; covered_counts:
    how many of their 7 res-9 children are covered (capped at 7).
    Returns an int array of covered children per ZCTA."""
    import numpy as np
    acc = np.zeros(n_zcta, dtype=np.int64)
    if len(covered_parents) == 0 or len(pair_cells) == 0:
        return acc
    idx = np.searchsorted(covered_parents, pair_cells)
    idx_c = np.minimum(idx, len(covered_parents) - 1)
    hit = covered_parents[idx_c] == pair_cells
    np.add.at(acc, pair_zcta[hit], np.minimum(covered_counts[idx_c[hit]], 7))
    return acc


def merge_counts(parts):
    """Merge per-file (unique res-8 parents, child counts) into one sorted
    array pair; a res-8 cell split across two state files has its counts
    added and capped at its 7 children."""
    import numpy as np
    parts = [p for p in parts if len(p[0])]
    if not parts:
        return np.zeros(0, dtype=np.uint64), np.zeros(0, dtype=np.int64)
    cells = np.concatenate([p[0] for p in parts])
    counts = np.concatenate([p[1] for p in parts]).astype(np.int64)
    u, inv = np.unique(cells, return_inverse=True)
    tot = np.zeros(len(u), dtype=np.int64)
    np.add.at(tot, inv, counts)
    return u, np.minimum(tot, 7)


def file_counts(res9_cells):
    """One coverage file's hexagons -> (unique res-8 parents, covered children).
    Duplicate rows (the same hexagon listed per environment or speed tier)
    count once."""
    import numpy as np
    cells = np.unique(np.asarray(res9_cells, dtype=np.uint64))
    if not len(cells):
        return np.zeros(0, dtype=np.uint64), np.zeros(0, dtype=np.int64)
    parents = h3_parent_array(cells, 8)
    return np.unique(parents, return_counts=True)


def pct_table(zctas, denominators, covered_by_layer):
    """{zcta: [pct per layer in LAYERS order]} with whole percents; ZCTAs with
    no cells at all are left out."""
    out = {}
    for i, z in enumerate(zctas):
        den = denominators[i]
        if den <= 0:
            continue
        out[z] = [int(round(100 * covered_by_layer[layer][i] / den)) for layer in LAYERS]
    return out


# ── runtime lookup (server) ───────────────────────────────────────────────
_cache = {"mtime": None, "data": None}
_lock = threading.Lock()


def _load(path=None):
    path = path or DATA_PATH
    try:
        mtime = os.path.getmtime(path)
    except OSError:
        return None
    with _lock:
        if _cache["mtime"] != mtime or _cache["data"] is None:
            with gzip.open(path, "rt", encoding="utf-8") as f:
                _cache["data"] = json.load(f)
            _cache["mtime"] = mtime
        return _cache["data"]


def available(path=None):
    return _load(path) is not None


def lookup(zip_code, path=None):
    """Coverage for one 5-digit ZIP, or None when the ZIP has no ZIP area
    (PO-box-only and many business ZIPs have no Census ZCTA) or no data file
    has been built yet. Raises ValueError for a malformed ZIP."""
    z = str(zip_code or "").strip()
    if len(z) != 5 or not z.isdigit():
        raise ValueError("ZIP must be 5 digits")
    data = _load(path)
    if data is None:
        return None
    row = data.get("z", {}).get(z)
    if row is None:
        return None
    layers = data.get("layers") or list(LAYERS)
    vals = dict(zip(layers, row))
    return {
        "zip": z,
        "as_of": data.get("as_of"),
        "source": data.get("source"),
        "networks": {n: {t: vals.get(f"{n}_{t}") for t in TECHS} for n in NETWORKS},
    }
