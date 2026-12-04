"""Cellular coverage check by address - PROTOTYPE (2026-12).

Answers "which Israeli networks reach this address, and with what technology"
from transmitter SITES, not measured signal. Two sources, one answer format:

  gov (default) - the Ministry of Environmental Protection's registry of ACTIVE
      cellular sites ("antennaactive" on data.gov.il, updated continuously,
      8,560 sites on 2026-12-03). Built from the radiation permits the operators
      must file, so it does not depend on who installed a measuring app. Per
      site: operator (Cellcom / Pelephone / PHI = the Partner + HOT shared
      network), ITM coordinates, site type (ground mast ... indoor small cell)
      and the generations it transmits (2G-5G). No coverage radius is
      published; the reach per site type is OUR model (GOV_SITE_REACH).
      Permit-exempt installations are not in it.
  opencellid - the crowdsourced OpenCelliD file (CC-BY-SA 4.0, attribution
      required). Thin outside the centre and almost no 5G (9 cells), which is
      why it is no longer the default. Kept for comparison.

Either way the answer is an estimate ("a site of this network is within
reach"), never a promise of reception: buildings, terrain, indoor loss and
load are not modelled.

Storage is its OWN SQLite file (data/coverage.db, gitignored).

    python coverage.py gov-download             # fetch + ingest the gov registry (no key)
    python coverage.py download                 # OpenCelliD, needs "opencellid_token"
    python coverage.py ingest <425.csv[.gz]>    # OpenCelliD file from disk
    python coverage.py status
    python coverage.py check "Dizengoff 50 Tel Aviv" [--source opencellid]
    python coverage.py check 32.0853,34.7818

API: GET /api/coverage/check?address=... | ?lat=..&lon=..  [&source=opencellid]
"""
import csv
import gzip
import io
import json
import math
import os
import re
import sqlite3
import sys
import threading
import time
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(HERE, "data", "coverage.db")
CACHE_DIR = os.path.join(HERE, "data", "coverage_cache")
MCC_ISRAEL = 425
SOURCES = ("gov", "opencellid")

ATTRIBUTION = {
    "gov": "Ministry of Environmental Protection, active cellular sites (data.gov.il)",
    "opencellid": "Cell tower data (c) OpenCelliD contributors, CC-BY-SA 4.0",
}
DOWNLOAD_URL = "https://opencellid.org/ocid/downloads?token={token}&type=mcc&file={mcc}.csv.gz"
GOV_API = "https://data.gov.il/api/3/action/datastore_search"
GOV_RESOURCE_ID = "8935c8e5-ec77-421f-af86-d970583195f8"   # dataset "antennaactive"

TECHS = ["5G", "4G", "3G", "2G"]                  # best first
NETWORK_IDS = ["partner", "cellcom", "pelephone", "hotmobile"]

# Retail carrier -> network whose sites serve it. None = not confirmed, the
# carrier is answered as "unknown" rather than guessed. A tuple = the customer
# picks the network at sign-up: each host is answered, and the carrier's status
# is the best of them. Override from config.json "coverage_host_networks":
# {"mobile019": "pelephone", "neptucom": ["partner", "pelephone"], ...}.
# MVNO hosts, researched 2026-12-04 (public sources, re-check if one changes):
#   wecom     -> Cellcom: network deal to 2032 (Calcalist; Pelephone is buying it,
#                pending approval - re-check after the deal closes)
#   xphone    -> HOT Mobile / the Partner-HOT shared network (he.wikipedia "אקספון")
#   mobile019 -> Partner: most sources (TheMarker Supermarker, Loro); one says
#                Pelephone, so this is the majority reading, not a confirmed fact
#   neptucom  -> Partner OR Pelephone, chosen by the customer (TheMarker, Kamaze)
CARRIER_HOST_NETWORK = {
    "partner": "partner",
    "cellcom": "cellcom",
    "pelephone": "pelephone",
    "hotmobile": "hotmobile",
    "golan": "cellcom",
    "rami_levy": "pelephone",
    "mobile019": "partner",
    "xphone": "hotmobile",
    "wecom": "cellcom",
    "neptucom": ("partner", "pelephone"),
}

# Bounding box of Israel (incl. Eilat and the Golan), rejects geocoder misses.
IL_BBOX = (29.40, 33.40, 34.20, 35.95)    # lat_min, lat_max, lon_min, lon_max
SEARCH_M = 15000                          # widest reach any model uses

# ── gov registry model ───────────────────────────────────────────────────
# Registry operator -> networks. PHI is the Partner + HOT Mobile shared network.
GOV_COMPANY_NETWORKS = [
    ("PHI", ["partner", "hotmobile"]),
    ("\u05e4\u05dc\u05d0\u05e4\u05d5\u05df", ["pelephone"]),
    ("\u05e1\u05dc\u05e7\u05d5\u05dd", ["cellcom"]),
]
# Assumed reach of a 4G cell per site type, metres. A MODEL, not published data:
# macro masts reach kilometres, street-level access points a few hundred metres.
GOV_SITE_REACH = {
    "\u05ea\u05d5\u05e8\u05df \u05e7\u05e8\u05e7\u05e2\u05d9": 4000,           # ground mast (macro)
    "\u05ea\u05d5\u05e8\u05df \u05e2\u05dc \u05d4\u05d2\u05d2": 2000,          # rooftop mast (macro, urban)
    "\u05d0\u05e0\u05d8\u05e0\u05ea \u05e2\u05d5\u05e7\u05e5": 600,            # rooftop "sting" antenna (micro)
    "\u05d0\u05e0\u05d8\u05e0\u05d4 \u05de\u05e9\u05ea\u05e4\u05dc\u05ea": 600,
    "\u05de\u05ea\u05e7\u05df \u05d2\u05d9\u05e9\u05d4 \u05d0\u05dc\u05d7\u05d5\u05d8\u05d9": 300,      # wireless access facility (street level)
    "\u05d0\u05ea\u05e8 \u05d6\u05e2\u05d9\u05e8 \u05d7\u05d9\u05e6\u05d5\u05e0\u05d9": 300,       # outdoor small cell
    "\u05d0\u05ea\u05e8 \u05d6\u05e2\u05d9\u05e8 \u05e4\u05e0\u05d9\u05de\u05d9": 80,         # INDOOR small cell: serves its own building
}
GOV_DEFAULT_REACH = 1500
GOV_INDOOR_TYPE = "\u05d0\u05ea\u05e8 \u05d6\u05e2\u05d9\u05e8 \u05e4\u05e0\u05d9\u05de\u05d9"
# Reach multiplier per generation (5G here is mostly 3.5 GHz: shorter).
GOV_TECH_FACTOR = {"2G": 1.5, "3G": 1.0, "4G": 1.0, "5G": 0.5}
FRINGE_FACTOR = 1.5    # within 1.5x the reach: "fringe" (maybe weak / indoor-poor)
F_COMPANY, F_SITE, F_CITY, F_ADDRESS = "\u05d7\u05d1\u05e8\u05d4", "\u05de\u05e1' \u05d0\u05ea\u05e8", "\u05e2\u05d9\u05e8", "\u05db\u05ea\u05d5\u05d1\u05ea \u05d4\u05d0\u05ea\u05e8"
F_TYPE, F_PERMIT, F_TECH = "\u05e1\u05d5\u05d2 \u05d0\u05ea\u05e8", "\u05ea\u05d0\u05e8\u05d9\u05da \u05d4\u05d9\u05ea\u05e8 \u05d4\u05e4\u05e2\u05dc\u05d4", "\u05d8\u05db\u05e0\u05d5\u05dc\u05d5\u05d2\u05d9\u05d9\u05ea \u05e9\u05d9\u05d3\u05d5\u05e8"

# ── OpenCelliD model ─────────────────────────────────────────────────────
# MNC -> network. Verified on the first ingest (2026-12-04, 29,035 rows):
# 01 / 02 carry GSM + LTE, 03 has NO GSM (Pelephone never ran GSM), 07 is
# LTE + UMTS. 05 / 06 = Palestinian operators, 28 / 29 / 42 = unidentified.
OCID_NETWORKS = {1: "partner", 2: "cellcom", 3: "pelephone", 7: "hotmobile"}
# Shared RAN (PHI): a phone on a shared cell reports the PLMN it registered on,
# so each of Partner / HOT also counts the other's cells.
OCID_SHARED_RAN = {"partner": [7], "hotmobile": [1]}
OCID_RADIO_TECH = {"NR": "5G", "LTE": "4G", "UMTS": "3G", "GSM": "2G"}
# Reach per radio: the cell's own `range`, never below `default` (thinly
# sampled cells get a tiny range), clamped to [lo, hi].
OCID_REACH = {
    "NR":   {"default": 1200, "lo": 300, "hi": 3000},
    "LTE":  {"default": 2500, "lo": 500, "hi": 8000},
    "UMTS": {"default": 2500, "lo": 500, "hi": 8000},
    "GSM":  {"default": 4000, "lo": 800, "hi": 15000},
}
# Crowdsourced gaps: "no cell in reach" is "likely_none" only when the file
# holds >= DENSE_MIN of the network's own cells within DENSITY_RADIUS_M.
DENSITY_RADIUS_M = 5000
DENSE_MIN = 5
NR_MIN_ROWS = 100      # fewer NR rows in the whole file -> 5G answers meaningless

NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
GEOCODER_UA = "coverage-check-prototype/0.1"   # generic on purpose: no personal details
_geocode_lock = threading.Lock()
_last_geocode = [0.0]


# ── storage ──────────────────────────────────────────────────────────────

def _conn(db_path=None):
    path = db_path or DB_PATH
    os.makedirs(os.path.dirname(path), exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("""CREATE TABLE IF NOT EXISTS cell_towers (
        radio TEXT, mcc INTEGER, mnc INTEGER, area INTEGER, cell INTEGER,
        lon REAL, lat REAL, range_m INTEGER, samples INTEGER, updated INTEGER)""")
    conn.execute("CREATE INDEX IF NOT EXISTS ix_towers_latlon ON cell_towers(lat, lon)")
    conn.execute("""CREATE TABLE IF NOT EXISTS gov_sites (
        company TEXT, networks TEXT, site_no TEXT, city TEXT, address TEXT,
        x_itm REAL, y_itm REAL, lat REAL, lon REAL, site_type TEXT,
        techs TEXT, permit_date TEXT)""")
    conn.execute("CREATE INDEX IF NOT EXISTS ix_gov_latlon ON gov_sites(lat, lon)")
    conn.execute("CREATE TABLE IF NOT EXISTS coverage_meta (key TEXT PRIMARY KEY, value TEXT)")
    conn.execute("""CREATE TABLE IF NOT EXISTS geocode_cache (
        query TEXT PRIMARY KEY, lat REAL, lon REAL, display TEXT, fetched_at TEXT)""")
    return conn


def _meta(conn, key, default=None):
    row = conn.execute("SELECT value FROM coverage_meta WHERE key=?", (key,)).fetchone()
    return row["value"] if row else default


def _set_meta(conn, **kv):
    for k, v in kv.items():
        conn.execute("INSERT OR REPLACE INTO coverage_meta VALUES (?,?)", (k, str(v)))


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _in_israel(lat, lon):
    return IL_BBOX[0] <= lat <= IL_BBOX[1] and IL_BBOX[2] <= lon <= IL_BBOX[3]


# ── ITM (Israeli Transverse Mercator, EPSG:2039) -> WGS84 ────────────────

_ITM = {"a": 6378137.0, "f": 1 / 298.257222101,                 # GRS80
        "lat0": math.radians(31 + 44 / 60 + 3.817 / 3600),
        "lon0": math.radians(35 + 12 / 60 + 16.261 / 3600),
        "k0": 1.0000067, "fe": 219529.584, "fn": 626907.390,
        "towgs84": (-48.0, 55.0, 52.0)}


def _meridian_arc(phi, a, e2):
    e4, e6 = e2 * e2, e2 ** 3
    return a * ((1 - e2 / 4 - 3 * e4 / 64 - 5 * e6 / 256) * phi
                - (3 * e2 / 8 + 3 * e4 / 32 + 45 * e6 / 1024) * math.sin(2 * phi)
                + (15 * e4 / 256 + 45 * e6 / 1024) * math.sin(4 * phi)
                - (35 * e6 / 3072) * math.sin(6 * phi))


def itm_to_wgs84(x, y):
    """ITM easting/northing (m) -> (lat, lon) in WGS84 degrees: inverse
    transverse Mercator on GRS80 (Snyder), then the EPSG:2039 3-parameter shift.
    Accurate to a few metres - far below the reach model's resolution."""
    p = _ITM
    a, f = p["a"], p["f"]
    e2 = f * (2 - f)
    ep2 = e2 / (1 - e2)
    m = _meridian_arc(p["lat0"], a, e2) + (y - p["fn"]) / p["k0"]
    mu = m / (a * (1 - e2 / 4 - 3 * e2 ** 2 / 64 - 5 * e2 ** 3 / 256))
    e1 = (1 - math.sqrt(1 - e2)) / (1 + math.sqrt(1 - e2))
    phi1 = (mu + (3 * e1 / 2 - 27 * e1 ** 3 / 32) * math.sin(2 * mu)
            + (21 * e1 ** 2 / 16 - 55 * e1 ** 4 / 32) * math.sin(4 * mu)
            + (151 * e1 ** 3 / 96) * math.sin(6 * mu)
            + (1097 * e1 ** 4 / 512) * math.sin(8 * mu))
    s, c, t = math.sin(phi1), math.cos(phi1), math.tan(phi1)
    c1, t1 = ep2 * c * c, t * t
    n1 = a / math.sqrt(1 - e2 * s * s)
    r1 = a * (1 - e2) / (1 - e2 * s * s) ** 1.5
    d = (x - p["fe"]) / (n1 * p["k0"])
    lat = phi1 - (n1 * t / r1) * (
        d ** 2 / 2 - (5 + 3 * t1 + 10 * c1 - 4 * c1 ** 2 - 9 * ep2) * d ** 4 / 24
        + (61 + 90 * t1 + 298 * c1 + 45 * t1 ** 2 - 252 * ep2 - 3 * c1 ** 2) * d ** 6 / 720)
    lon = p["lon0"] + (d - (1 + 2 * t1 + c1) * d ** 3 / 6
                       + (5 - 2 * c1 + 28 * t1 - 3 * c1 ** 2 + 8 * ep2 + 24 * t1 ** 2) * d ** 5 / 120) / c
    # datum shift: geodetic (GRS80, h=0) -> ECEF -> + towgs84 -> geodetic (WGS84)
    n = a / math.sqrt(1 - e2 * math.sin(lat) ** 2)
    X = n * math.cos(lat) * math.cos(lon) + p["towgs84"][0]
    Y = n * math.cos(lat) * math.sin(lon) + p["towgs84"][1]
    Z = n * (1 - e2) * math.sin(lat) + p["towgs84"][2]
    fw = 1 / 298.257223563
    e2w = fw * (2 - fw)
    lon_w = math.atan2(Y, X)
    pr = math.hypot(X, Y)
    lat_w = math.atan2(Z, pr * (1 - e2w))
    for _ in range(5):
        nw = a / math.sqrt(1 - e2w * math.sin(lat_w) ** 2)
        h = pr / math.cos(lat_w) - nw
        lat_w = math.atan2(Z, pr * (1 - e2w * nw / (nw + h)))
    return math.degrees(lat_w), math.degrees(lon_w)


# ── gov registry ingest ──────────────────────────────────────────────────

def _gov_networks(company):
    for key, nets in GOV_COMPANY_NETWORKS:
        if key in (company or ""):
            return nets
    return []


def _gov_techs(text):
    """'\u05d3\u05d5\u05e8 2 3 4 5' -> ['5G','4G','3G','2G']; '\u05dc\u05d0 \u05e4\u05e2\u05d9\u05dc' / microwave / repeater -> []."""
    gens = {int(g) for g in re.findall(r"\d", text or "") if g in "2345"}
    return [f"{g}G" for g in sorted(gens, reverse=True)]


def gov_rows(records):
    """data.gov.il records -> gov_sites tuples. Sites of an unknown operator, with
    no generation, or outside Israel are dropped."""
    for r in records:
        nets, techs = _gov_networks(r.get(F_COMPANY)), _gov_techs(r.get(F_TECH))
        try:
            x, y = float(r.get("X_ITM")), float(r.get("Y_ITM"))
        except (TypeError, ValueError):
            continue
        if not nets or not techs:
            continue
        lat, lon = itm_to_wgs84(x, y)
        if not _in_israel(lat, lon):
            continue
        yield (r.get(F_COMPANY), ",".join(nets), str(r.get(F_SITE) or ""), r.get(F_CITY),
               r.get(F_ADDRESS), x, y, lat, lon, " ".join((r.get(F_TYPE) or "").split()),
               ",".join(techs), r.get(F_PERMIT))


def gov_fetch(fetch=None, page=10000):
    """All records of the active-sites resource (paged datastore_search)."""
    if fetch is None:
        import requests

        def fetch(params):
            r = requests.get(GOV_API, params=params, timeout=60)
            r.raise_for_status()
            body = r.json()
            if not body.get("success"):
                raise RuntimeError(f"data.gov.il error: {str(body)[:200]}")
            return body["result"]
    out, offset = [], 0
    while True:
        res = fetch({"resource_id": GOV_RESOURCE_ID, "limit": page, "offset": offset})
        recs = res.get("records") or []
        out.extend(recs)
        offset += len(recs)
        if not recs or offset >= (res.get("total") or 0):
            return out


def gov_ingest(records, db_path=None):
    """Replace gov_sites in one transaction. Refuses a result that shrank below
    half of what is stored (a partial download must not wipe good data)."""
    rows = list(gov_rows(records))
    conn = _conn(db_path)
    try:
        old = conn.execute("SELECT COUNT(*) FROM gov_sites").fetchone()[0]
        if not rows:
            raise ValueError("no usable sites in the gov registry response")
        if old and len(rows) < old * 0.5:
            raise ValueError(f"gov registry shrank {old} -> {len(rows)} rows; refusing to replace")
        with conn:
            conn.execute("DELETE FROM gov_sites")
            conn.executemany("INSERT INTO gov_sites VALUES (?,?,?,?,?,?,?,?,?,?,?,?)", rows)
            _set_meta(conn, gov_ingested_at=_now(), gov_rows=len(rows), gov_raw=len(records))
    finally:
        conn.close()
    return status(db_path)["gov"]


# ── OpenCelliD ingest ────────────────────────────────────────────────────

def _open_text(path):
    if path.endswith(".gz"):
        return io.TextIOWrapper(gzip.open(path, "rb"), encoding="utf-8", newline="")
    return open(path, encoding="utf-8", newline="")


def _parse_rows(lines, mcc=MCC_ISRAEL):
    """OpenCelliD CSV: radio,mcc,net,area,cell,unit,lon,lat,range,samples,
    changeable,created,updated,averageSignal (header row optional)."""
    for row in csv.reader(lines):
        if len(row) < 13 or row[0].strip().lower() == "radio":
            continue
        try:
            radio = row[0].strip().upper()
            if radio not in OCID_REACH or int(row[1]) != mcc:
                continue
            lon, lat = float(row[6]), float(row[7])
            if not _in_israel(lat, lon):
                continue
            yield (radio, mcc, int(row[2]), int(row[3]), int(row[4]), lon, lat,
                   int(float(row[8] or 0)), int(float(row[9] or 0)), int(float(row[12] or 0)))
        except (ValueError, IndexError):
            continue


def ingest(path, db_path=None, source=None):
    """Replace the OpenCelliD table with the file's rows, in one transaction."""
    with _open_text(path) as fh:
        rows = list(_parse_rows(fh))
    if not rows:
        raise ValueError(f"no Israeli tower rows in {path} - wrong file or MCC?")
    conn = _conn(db_path)
    try:
        with conn:
            conn.execute("DELETE FROM cell_towers")
            conn.executemany("INSERT INTO cell_towers VALUES (?,?,?,?,?,?,?,?,?,?)", rows)
            newest = max(r[9] for r in rows)
            _set_meta(conn, ingested_at=_now(), source=source or os.path.basename(path),
                      rows=len(rows),
                      data_updated=(datetime.fromtimestamp(newest, timezone.utc).date().isoformat()
                                    if newest else ""))
    finally:
        conn.close()
    return {"rows": len(rows), **status(db_path)["opencellid"]}


def download(token, mcc=MCC_ISRAEL, dest_dir=CACHE_DIR):
    """Fetch OpenCelliD's per-country file (small daily quota: keep the file)."""
    import requests
    os.makedirs(dest_dir, exist_ok=True)
    dest = os.path.join(dest_dir, f"{mcc}.csv.gz")
    r = requests.get(DOWNLOAD_URL.format(token=token, mcc=mcc), timeout=120)
    r.raise_for_status()
    if r.content[:2] != b"\x1f\x8b":       # quota / bad token answers with text, not gzip
        raise RuntimeError(f"OpenCelliD did not return a gzip file: {r.text[:200]!r}")
    with open(dest, "wb") as f:
        f.write(r.content)
    return dest


def status(db_path=None):
    conn = _conn(db_path)
    try:
        ocid = {}
        for r in conn.execute("""SELECT mnc, radio, COUNT(*) n FROM cell_towers
                                 GROUP BY mnc, radio ORDER BY mnc, radio"""):
            net = OCID_NETWORKS.get(r["mnc"], f"mnc_{r['mnc']}")
            ocid.setdefault(net, {})[OCID_RADIO_TECH[r["radio"]]] = r["n"]
        gov = {}
        for r in conn.execute("SELECT networks, techs FROM gov_sites"):
            for net in r["networks"].split(","):
                g = gov.setdefault(net, {"sites": 0})
                g["sites"] += 1
                for t in r["techs"].split(","):
                    g[t] = g.get(t, 0) + 1
        return {
            "gov": {"by_network": gov, "rows": _meta(conn, "gov_rows"),
                    "ingested_at": _meta(conn, "gov_ingested_at")},
            "opencellid": {"by_network": ocid, "ingested_at": _meta(conn, "ingested_at"),
                           "data_updated": _meta(conn, "data_updated"),
                           "source": _meta(conn, "source")},
        }
    finally:
        conn.close()


# ── geocoding ────────────────────────────────────────────────────────────

GEOCODE_CACHE_DAYS = 90   # typed addresses are kept no longer (privacy policy)


def _geocode_cutoff():
    return (datetime.now(timezone.utc) - timedelta(days=GEOCODE_CACHE_DAYS)).isoformat(timespec="seconds")


def purge_geocode_cache(db_path=None, dry_run=False):
    """Delete cached addresses older than GEOCODE_CACHE_DAYS (the weekly
    personal-data job calls this, so the limit holds even with no lookups).
    Returns the number of rows deleted (or that would be)."""
    if db_path is None and not os.path.exists(DB_PATH):
        return 0
    conn = _conn(db_path)
    try:
        cutoff = _geocode_cutoff()
        n = conn.execute("SELECT COUNT(*) FROM geocode_cache WHERE fetched_at < ?", (cutoff,)).fetchone()[0]
        if n and not dry_run:
            with conn:
                conn.execute("DELETE FROM geocode_cache WHERE fetched_at < ?", (cutoff,))
        return int(n)
    finally:
        conn.close()


def geocode(address, db_path=None, fetch=None):
    """Address -> (lat, lon, display) via OSM Nominatim, restricted to Israel.
    Cached per normalized query for GEOCODE_CACHE_DAYS (older rows are purged on
    the next live lookup, and never served), and at most one live request a second
    (Nominatim's usage policy). Returns None when nothing inside Israel matches.
    `fetch(params) -> list` is injectable for tests."""
    q = " ".join((address or "").split())
    if not q:
        return None
    conn = _conn(db_path)
    try:
        row = conn.execute("SELECT lat, lon, display FROM geocode_cache WHERE query=? AND fetched_at >= ?",
                           (q, _geocode_cutoff())).fetchone()
        if row:
            return (row["lat"], row["lon"], row["display"]) if row["lat"] is not None else None
        params = {"q": q, "format": "jsonv2", "limit": 1, "countrycodes": "il",
                  "accept-language": "he"}
        if fetch is None:
            import requests

            def fetch(p):
                r = requests.get(NOMINATIM_URL, params=p, timeout=15,
                                 headers={"User-Agent": GEOCODER_UA})
                r.raise_for_status()
                return r.json()
        with _geocode_lock:
            wait = 1.0 - (time.monotonic() - _last_geocode[0])
            if wait > 0:
                time.sleep(wait)
            try:
                hits = fetch(params) or []
            finally:
                _last_geocode[0] = time.monotonic()
        hit = None
        if hits:
            lat, lon = float(hits[0]["lat"]), float(hits[0]["lon"])
            if _in_israel(lat, lon):
                hit = (lat, lon, hits[0].get("display_name") or q)
        with conn:
            conn.execute("DELETE FROM geocode_cache WHERE fetched_at < ?", (_geocode_cutoff(),))
            conn.execute("INSERT OR REPLACE INTO geocode_cache VALUES (?,?,?,?,?)",
                         (q, hit[0] if hit else None, hit[1] if hit else None,
                          hit[2] if hit else None, _now()))
        return hit
    finally:
        conn.close()


# ── coverage query ───────────────────────────────────────────────────────

def _haversine_m(lat1, lon1, lat2, lon2):
    r = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def _host_map(overrides=None):
    """carrier -> tuple of host networks (empty = unknown)."""
    def norm(v):
        if v is None:
            return ()
        if isinstance(v, str):
            return (v,) if v in NETWORK_IDS else None
        hosts = tuple(h for h in v if h in NETWORK_IDS)
        return hosts if hosts and len(hosts) == len(tuple(v)) else None
    m = {k: norm(v) for k, v in CARRIER_HOST_NETWORK.items()}
    for k, v in (overrides or {}).items():
        hosts = norm(v)
        if hosts is not None:        # an invalid override is ignored
            m[k] = hosts
    return m


def _box(conn, table, lat, lon, extra="", args=()):
    dlat = SEARCH_M / 111320.0
    dlon = SEARCH_M / (111320.0 * max(0.2, math.cos(math.radians(lat))))
    return conn.execute(
        f"SELECT * FROM {table} WHERE lat BETWEEN ? AND ? AND lon BETWEEN ? AND ? {extra}",
        (lat - dlat, lat + dlat, lon - dlon, lon + dlon, *args)).fetchall()


def _gov_candidates(rows):
    """-> (networks, tech, lat, lon, reach_m, indoor) per site x generation."""
    for r in rows:
        indoor = r["site_type"] == GOV_INDOOR_TYPE
        base = GOV_SITE_REACH.get(r["site_type"], GOV_DEFAULT_REACH)
        nets = r["networks"].split(",")
        for tech in r["techs"].split(","):
            yield nets, tech, r["lat"], r["lon"], base * GOV_TECH_FACTOR[tech], indoor


def _ocid_candidates(rows):
    for t in rows:
        nets = [n for n, extra in OCID_SHARED_RAN.items() if t["mnc"] in extra]
        if t["mnc"] in OCID_NETWORKS:
            nets.append(OCID_NETWORKS[t["mnc"]])
        if not nets:
            continue
        spec = OCID_REACH[t["radio"]]
        reach = max(spec["lo"], min(spec["hi"], max(t["range_m"] or 0, spec["default"])))
        yield nets, OCID_RADIO_TECH[t["radio"]], t["lat"], t["lon"], reach, False


def check(lat, lon, db_path=None, source="gov", min_samples=1, host_overrides=None):
    """Per network: status, the best generation in reach, and per generation the
    nearest site, sites in reach and a level strong / ok / fringe / not_seen
    (strong = inside half the modelled reach, fringe = up to 1.5x it).

    Network status:
      covered      a site of it reaches the point (strong / ok)
      fringe       only at the edge of a site's reach - maybe weak
      likely_none  gov: no site in the registry reaches the point;
                   opencellid: none, although >= DENSE_MIN of its cells are nearby
      no_data      opencellid only: too few of its cells around to say anything
    Indoor small cells never count as coverage of the point (they serve their
    own building); they are reported as `indoor_sites_nearby`.
    Per carrier: its host network's answer."""
    if source not in SOURCES:
        raise ValueError(f"unknown source {source!r}")
    conn = _conn(db_path)
    try:
        if source == "gov":
            rows = _box(conn, "gov_sites", lat, lon)
            cands = list(_gov_candidates(rows))
            has_data = conn.execute("SELECT 1 FROM gov_sites LIMIT 1").fetchone() is not None
            data_updated = _meta(conn, "gov_ingested_at")
            notes = ["permit_exempt_sites_not_listed", "reach_is_modelled"]
        else:
            rows = _box(conn, "cell_towers", lat, lon, "AND samples >= ?", (min_samples,))
            cands = list(_ocid_candidates(rows))
            has_data = conn.execute("SELECT 1 FROM cell_towers LIMIT 1").fetchone() is not None
            data_updated = _meta(conn, "data_updated")
            nr = conn.execute("SELECT COUNT(*) FROM cell_towers WHERE radio='NR'").fetchone()[0]
            notes = ["5g_data_sparse"] if nr < NR_MIN_ROWS else []
    finally:
        conn.close()

    acc = {n: {t: {"nearest_m": None, "in_reach": 0, "strong": 0, "fringe": 0} for t in TECHS}
           for n in NETWORK_IDS}
    nearby = {n: set() for n in NETWORK_IDS}
    indoor_near = {n: set() for n in NETWORK_IDS}
    area = set()
    for nets, tech, tlat, tlon, reach, indoor in cands:
        d = _haversine_m(lat, lon, tlat, tlon)
        key = (round(tlat, 6), round(tlon, 6))
        if d <= DENSITY_RADIUS_M:
            area.add(key)
        for net in nets:
            if d <= DENSITY_RADIUS_M:
                nearby[net].add(key)
            if indoor:
                if d <= reach:
                    indoor_near[net].add(key)
                continue
            a = acc[net][tech]
            if a["nearest_m"] is None or d < a["nearest_m"]:
                a["nearest_m"] = d
            if d <= reach:
                a["in_reach"] += 1
                if d <= reach / 2:
                    a["strong"] += 1
            elif d <= reach * FRINGE_FACTOR:
                a["fringe"] += 1

    networks = {}
    for net in NETWORK_IDS:
        by_tech, best, edge = {}, None, None
        for tech in TECHS:
            a = acc[net][tech]
            level = ("strong" if a["strong"] else "ok" if a["in_reach"] else
                     "fringe" if a["fringe"] else "not_seen")
            by_tech[tech] = {"level": level, "sites_in_reach": a["in_reach"],
                             "nearest_m": round(a["nearest_m"]) if a["nearest_m"] is not None else None}
            if best is None and level in ("strong", "ok"):
                best = {"tech": tech, "level": level}
            if edge is None and level == "fringe":
                edge = {"tech": tech, "level": level}
        if best:
            status = "covered"
        elif edge:
            status, best = "fringe", edge
        elif source == "opencellid" and len(nearby[net]) < DENSE_MIN:
            status = "no_data"
        else:
            status = "likely_none"
        networks[net] = {"status": status, "best": best, "sites_nearby": len(nearby[net]),
                         "indoor_sites_nearby": len(indoor_near[net]), "by_tech": by_tech}

    rank = {"covered": 0, "fringe": 1, "likely_none": 2, "no_data": 3}
    carriers = {}
    for carrier, hosts in _host_map(host_overrides).items():
        if not hosts:
            carriers[carrier] = {"host_network": None, "host_networks": [], "best": None,
                                 "status": "host_unknown"}
            continue
        # several hosts = the customer chooses: answer with the best one, list all
        top = min(hosts, key=lambda h: rank[networks[h]["status"]])
        entry = {"host_network": top, "host_networks": list(hosts),
                 "best": networks[top]["best"], "status": networks[top]["status"]}
        if len(hosts) > 1:
            entry["host_choice"] = True
            entry["per_host"] = {h: {"status": networks[h]["status"], "best": networks[h]["best"]}
                                 for h in hosts}
        carriers[carrier] = entry
    return {
        "lat": round(lat, 6), "lon": round(lon, 6), "source": source,
        "networks": networks, "carriers": carriers,
        "area_sites_nearby": len(area),
        "has_data": has_data, "data_updated": data_updated,
        "method": "site_proximity_estimate", "notes": notes,
        "attribution": ATTRIBUTION[source],
    }


# ── CLI ──────────────────────────────────────────────────────────────────

def _load_config():
    try:
        with open(os.path.join(HERE, "config.json"), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def _main(argv):
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    source = "gov"
    if "--source" in argv:
        i = argv.index("--source")
        source = argv[i + 1]
        argv = argv[:i] + argv[i + 2:]
    cmd, rest = argv[0], argv[1:]
    if cmd == "gov-download":
        print(json.dumps(gov_ingest(gov_fetch()), ensure_ascii=False, indent=1))
    elif cmd == "download":
        token = _load_config().get("opencellid_token")
        if not token or token == "PASTE_TOKEN_HERE":
            print('config.json has no "opencellid_token" - sign up at opencellid.org first')
            return 1
        path = download(token)
        print(json.dumps(ingest(path, source="opencellid:425.csv.gz"), ensure_ascii=False, indent=1))
    elif cmd == "ingest" and rest:
        print(json.dumps(ingest(rest[0]), ensure_ascii=False, indent=1))
    elif cmd == "status":
        print(json.dumps(status(), ensure_ascii=False, indent=1))
    elif cmd == "check" and rest:
        arg = " ".join(rest)
        try:
            lat, lon = (float(x) for x in arg.split(","))
            where = None
        except ValueError:
            hit = geocode(arg)
            if not hit:
                print("address not found in Israel")
                return 1
            lat, lon, where = hit
        res = check(lat, lon, source=source,
                    host_overrides=_load_config().get("coverage_host_networks"))
        res["address"] = where
        print(json.dumps(res, ensure_ascii=False, indent=1))
    else:
        print(__doc__)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(_main(sys.argv[1:]))
