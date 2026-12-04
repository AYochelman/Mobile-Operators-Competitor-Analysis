"""Build data/us_coverage.json.gz: % of each US ZIP area with 4G / 5G coverage
per network (Verizon, AT&T, T-Mobile), from the FCC National Broadband Map.
See us_coverage.py for the method and the output format.

    python scripts/build_us_coverage.py zcta       # Census ZIP areas -> res-8 cells (no FCC key needed)
    python scripts/build_us_coverage.py list       # FCC: latest filing + the mobile hexagon files
    python scripts/build_us_coverage.py download   # FCC: fetch them (10 calls/min, resumable)
    python scripts/build_us_coverage.py build      # roll up to ZIPs, write data/us_coverage.json.gz
    python scripts/build_us_coverage.py all

Needs config.json fcc_bdc_username (the FCC account e-mail) + fcc_bdc_token
(Manage API Access -> Generate on broadbandmap.fcc.gov). Build-only packages:
h3, pyshp. Downloads are cached in data/us_coverage_cache/ (gitignored; env US_COVERAGE_CACHE
moves it).
--config <path> reads another config.json (e.g. when run from a worktree).
"""
import argparse
import datetime as dt
import gzip
import io
import json
import os
import sqlite3
import sys
import tempfile
import time
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import us_coverage as uc  # noqa: E402

CACHE = os.environ.get("US_COVERAGE_CACHE") or os.path.join(ROOT, "data", "us_coverage_cache")
CENSUS = os.path.join(CACHE, "census")
FCC_DIR = os.path.join(CACHE, "fcc")
ZCTA_NPZ = os.path.join(CACHE, "zcta_cells_r8.npz")
LISTING = os.path.join(FCC_DIR, "listing.json")
API = "https://broadbandmap.fcc.gov/api/public/map"
ZCTA_SHP_URL = "https://www2.census.gov/geo/tiger/GENZ2020/shp/cb_2020_us_zcta520_500k.zip"
GAZ_URL = "https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2026_Gazetteer/2026_Gaz_zcta_national.zip"

# How each network's filer appears in the FCC provider list (lower-case
# substrings of provider_name). Checked against the listing by `list`.
PROVIDER_MATCH = {
    "verizon": ("verizon", "cellco"),
    "att": ("at&t", "at & t", "att mobility"),
    "tmobile": ("t-mobile", "t mobile", "tmobile"),
}
MIN_INTERVAL = 6.5  # seconds between FCC API calls (spec: 10 per minute per endpoint)


# ── Census ZIP areas ──────────────────────────────────────────────────────
def _download(url, dest):
    import requests
    if os.path.exists(dest):
        return dest
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    with requests.get(url, stream=True, timeout=120, headers={"User-Agent": "us-coverage-build/1.0"}) as r:
        r.raise_for_status()
        tmp = dest + ".part"
        with open(tmp, "wb") as f:
            for chunk in r.iter_content(1 << 20):
                f.write(chunk)
    os.replace(tmp, dest)
    return dest


def _rings_to_polys(shape):
    """pyshp polygon -> list of (outer, holes) in (lat, lng). Shapefile outer
    rings run clockwise, holes counter-clockwise."""
    pts, parts = shape.points, list(shape.parts) + [len(shape.points)]
    polys = []
    for a, b in zip(parts[:-1], parts[1:]):
        ring = pts[a:b]
        if len(ring) < 4:
            continue
        area = sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(ring, ring[1:]))
        latlng = [(y, x) for x, y in ring]
        if area < 0 or not polys:      # clockwise = outer
            polys.append((latlng, []))
        else:
            polys[-1][1].append(latlng)
    return polys


def build_zcta():
    import numpy as np
    import shapefile
    import h3.api.basic_int as h3i
    shp_zip = _download(ZCTA_SHP_URL, os.path.join(CENSUS, "zcta_500k.zip"))
    gaz_zip = _download(GAZ_URL, os.path.join(CENSUS, "gaz_zcta.zip"))
    shp_dir = os.path.join(CENSUS, "zcta")
    if not os.path.exists(os.path.join(shp_dir, "cb_2020_us_zcta520_500k.shp")):
        zipfile.ZipFile(shp_zip).extractall(shp_dir)
    interior = {}
    with zipfile.ZipFile(gaz_zip) as zf:
        with zf.open(zf.namelist()[0]) as f:
            for i, line in enumerate(io.TextIOWrapper(f, encoding="utf-8")):
                c = [x.strip() for x in line.split("|")]
                if i == 0:
                    head = {k: j for j, k in enumerate(c)}
                    continue
                interior[c[head["GEOID"]]] = (float(c[head["INTPTLAT"]]), float(c[head["INTPTLONG"]]))
    r = shapefile.Reader(os.path.join(shp_dir, "cb_2020_us_zcta520_500k"))
    zf_idx = [f[0] for f in r.fields[1:]].index("ZCTA5CE20")
    zctas, pc, pz = [], [], []
    filled = fallback = 0
    for i, sr in enumerate(r.iterShapeRecords()):
        z = sr.record[zf_idx]
        zctas.append(z)
        cells = set()
        for outer, holes in _rings_to_polys(sr.shape):
            lngs = [p[1] for p in outer]
            if max(lngs) - min(lngs) > 180:   # crosses the antimeridian (Aleutians): use the point
                continue
            try:
                cells.update(h3i.polygon_to_cells(h3i.LatLngPoly(outer, *holes), 8))
            except Exception:  # noqa: BLE001 - a malformed ring falls back to the point
                pass
        if cells:
            filled += 1
        elif z in interior:
            c0 = h3i.latlng_to_cell(*interior[z], 8)
            cells = set(h3i.grid_disk(c0, 1))
            fallback += 1
        idx = len(zctas) - 1
        pc.extend(cells)
        pz.extend([idx] * len(cells))
        if (i + 1) % 5000 == 0:
            print(f"  {i + 1} ZIP areas, {len(pc):,} cells")
    pc = np.array(pc, dtype=np.uint64)
    pz = np.array(pz, dtype=np.int32)
    order = np.argsort(pc, kind="stable")
    np.savez_compressed(ZCTA_NPZ, cells=pc[order], zcta=pz[order], zctas=np.array(zctas))
    print(f"zcta: {len(zctas)} ZIP areas ({filled} filled, {fallback} by interior point), {len(pc):,} res-8 cells -> {ZCTA_NPZ}")


# ── FCC ───────────────────────────────────────────────────────────────────
class Fcc:
    def __init__(self, cfg):
        import requests
        self.s = requests.Session()
        self.s.headers.update({"username": cfg["fcc_bdc_username"], "hash_value": cfg["fcc_bdc_token"],
                               "User-Agent": "us-coverage-build/1.0"})
        self.last = 0.0

    def get(self, path, **kw):
        wait = MIN_INTERVAL - (time.time() - self.last)
        if wait > 0:
            time.sleep(wait)
        for attempt in range(5):
            self.last = time.time()
            r = self.s.get(f"{API}{path}", timeout=300, **kw)
            if r.status_code == 429:
                time.sleep(60 * (attempt + 1))
                continue
            if r.status_code in (401, 403):
                raise SystemExit(f"FCC refused the request ({r.status_code}): check fcc_bdc_username / fcc_bdc_token in config.json")
            r.raise_for_status()
            return r
        raise SystemExit("FCC kept answering 429 (rate limit); try again later")


def _cfg(path):
    with open(path, encoding="utf-8") as f:
        cfg = json.load(f)
    if not cfg.get("fcc_bdc_username") or not cfg.get("fcc_bdc_token"):
        raise SystemExit("config.json needs fcc_bdc_username and fcc_bdc_token (see the docstring)")
    return cfg


def _network_of(name):
    n = (name or "").lower()
    for net, keys in PROVIDER_MATCH.items():
        if any(k in n for k in keys):
            return net
    return None


def _tech_of(row):
    for k in ("technology_code", "technology", "tech_code"):
        v = str(row.get(k) or "")
        if v.startswith("4") or "lte" in v.lower():
            return "4g"
        if v.startswith("5") or "5g" in v.lower():
            return "5g"
    name = (row.get("file_name") or "").lower()
    if "_4g" in name or "_400_" in name or "lte" in name:
        return "4g"
    if "_5g" in name or "_500_" in name:
        return "5g"
    return None


def list_files(cfg):
    fcc = Fcc(cfg)
    dates = fcc.get("/listAsOfDates").json().get("data", [])
    avail = sorted({d["as_of_date"][:10] for d in dates if d.get("data_type") == "availability"})
    if not avail:
        raise SystemExit(f"no availability filings in listAsOfDates: {dates[:3]}")
    as_of = avail[-1]
    rows = fcc.get(f"/downloads/listAvailabilityData/{as_of}").json().get("data", [])
    os.makedirs(FCC_DIR, exist_ok=True)
    mobile = [r for r in rows if "mobile" in json.dumps(r).lower()]
    with open(LISTING, "w", encoding="utf-8") as f:
        json.dump({"as_of": as_of, "all_dates": avail, "fields": sorted(rows[0].keys()) if rows else [],
                   "mobile": mobile}, f, indent=1)
    wanted = select_files(mobile)
    print(f"as of {as_of}: {len(rows)} files, {len(mobile)} mobile; fields: {sorted(rows[0].keys()) if rows else []}")
    names = sorted({(r.get('provider_name'), r.get('provider_id')) for r in mobile if r.get('provider_name')})
    print("mobile providers matched:", sorted({(n, i, _network_of(n)) for n, i in names if _network_of(n)}))
    print(f"selected {len(wanted)} files: " + ", ".join(f"{k}={sum(1 for w in wanted if w['_layer'] == k)}" for k in uc.LAYERS))
    return as_of, wanted


def select_files(mobile):
    """Per-provider hexagon coverage files for the 3 networks and 2 techs."""
    out = []
    for r in mobile:
        net = _network_of(r.get("provider_name"))
        tech = _tech_of(r)
        text = json.dumps(r).lower()
        if not net or not tech or "hex" not in text and "h3" not in text:
            continue
        # 5G comes in two speed tiers per state: 7/1 Mbps (any 5G) and 35/3
        # (a subset). Keep 7/1 so the figure means "5G available here".
        if tech == "5g" and (r.get("speed_tier") or "7/1") != "7/1":
            continue
        out.append({**r, "_layer": f"{net}_{tech}"})
    return out


def download(cfg):
    with open(LISTING, encoding="utf-8") as f:
        listing = json.load(f)
    wanted = select_files(listing["mobile"])
    fcc = Fcc(cfg)
    got = 0
    for i, r in enumerate(wanted):
        dest = os.path.join(FCC_DIR, listing["as_of"], f"{r['file_id']}.zip")
        if os.path.exists(dest):
            continue
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        # The listing says file_type "gis", but the URL takes a number:
        # none or /1 = shapefile zip, /2 = GeoPackage zip ("/gis" is a 422).
        resp = fcc.get(f"/downloads/downloadFile/availability/{r['file_id']}/2", stream=True)
        tmp = dest + ".part"
        with open(tmp, "wb") as f:
            for chunk in resp.iter_content(1 << 20):
                f.write(chunk)
        os.replace(tmp, dest)
        got += 1
        print(f"  [{i + 1}/{len(wanted)}] {r['_layer']} {r.get('state_name') or r.get('state_fips')} ({os.path.getsize(dest) >> 20} MB)")
    print(f"download: {got} new, {len(wanted)} total")


def read_hexes(path):
    """All h3_res9_id values in one downloaded file (zip of CSV, GeoPackage or shapefile)."""
    import numpy as np
    out = []
    with zipfile.ZipFile(path) as zf:
        names = zf.namelist()
        csvs = [n for n in names if n.lower().endswith(".csv")]
        gpkgs = [n for n in names if n.lower().endswith(".gpkg")]
        dbfs = [n for n in names if n.lower().endswith(".dbf")]
        if csvs:
            import csv
            with zf.open(csvs[0]) as f:
                rd = csv.DictReader(io.TextIOWrapper(f, encoding="utf-8"))
                col = next(c for c in rd.fieldnames if "h3" in c.lower())
                out = [int(row[col], 16) for row in rd if row[col]]
        elif gpkgs:
            with tempfile.TemporaryDirectory() as td:
                p = zf.extract(gpkgs[0], td)
                con = sqlite3.connect(p)
                tables = [t for (t,) in con.execute("SELECT table_name FROM gpkg_contents")]
                cols = [c[1] for c in con.execute(f'PRAGMA table_info("{tables[0]}")')]
                col = next(c for c in cols if "h3" in c.lower())
                out = [int(v, 16) for (v,) in con.execute(f'SELECT "{col}" FROM "{tables[0]}"') if v]
                con.close()
        elif dbfs:
            import shapefile
            with tempfile.TemporaryDirectory() as td:
                zf.extractall(td)
                base = os.path.join(td, dbfs[0][:-4])
                r = shapefile.Reader(dbf=open(base + ".dbf", "rb"))
                fields = [f[0] for f in r.fields[1:]]
                j = next(k for k, c in enumerate(fields) if "h3" in c.lower())
                out = [int(rec[j], 16) for rec in r.iterRecords() if rec[j]]
        else:
            raise ValueError(f"{path}: no CSV / GeoPackage / shapefile inside ({names[:5]})")
    return np.array(out, dtype=np.uint64)


def build():
    import numpy as np
    with open(LISTING, encoding="utf-8") as f:
        listing = json.load(f)
    wanted = select_files(listing["mobile"])
    z = np.load(ZCTA_NPZ)
    pair_cells, pair_zcta, zctas = z["cells"], z["zcta"], [str(x) for x in z["zctas"]]
    den = np.bincount(pair_zcta, minlength=len(zctas)) * 7
    covered = {}
    for layer in uc.LAYERS:
        parts = []
        for r in (w for w in wanted if w["_layer"] == layer):
            p = os.path.join(FCC_DIR, listing["as_of"], f"{r['file_id']}.zip")
            if not os.path.exists(p):
                raise SystemExit(f"missing download {p}: run `download` first")
            parts.append(uc.file_counts(read_hexes(p)))
        u, k = uc.merge_counts(parts)
        covered[layer] = uc.accumulate(pair_cells, pair_zcta, len(zctas), u, k)
        print(f"  {layer}: {len(parts)} files, {len(u):,} res-8 cells with coverage")
    table = uc.pct_table(zctas, den, covered)
    out = {"as_of": listing["as_of"], "built_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
           "source": "FCC National Broadband Map (Broadband Data Collection), carriers' modelled outdoor coverage",
           "layers": list(uc.LAYERS), "z": table}
    tmp = uc.DATA_PATH + ".part"
    with gzip.open(tmp, "wt", encoding="utf-8") as f:
        json.dump(out, f, separators=(",", ":"))
    os.replace(tmp, uc.DATA_PATH)
    print(f"build: {len(table)} ZIPs -> {uc.DATA_PATH} ({os.path.getsize(uc.DATA_PATH) >> 10} KB)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=["zcta", "list", "download", "build", "all"])
    ap.add_argument("--config", default=os.path.join(ROOT, "config.json"))
    a = ap.parse_args()
    if a.step in ("zcta", "all") and (a.step == "zcta" or not os.path.exists(ZCTA_NPZ)):
        build_zcta()
    if a.step in ("list", "all"):
        list_files(_cfg(a.config))
    if a.step in ("download", "all"):
        download(_cfg(a.config))
    if a.step in ("build", "all"):
        build()


if __name__ == "__main__":
    main()
