"""Offline tests for the coverage-by-address prototype (coverage.py + api/coverage.py).
No network: synthetic gov-registry records, a synthetic OpenCelliD file and an
injected geocoder."""
import gzip

import pytest

import coverage

# ── shared helpers ───────────────────────────────────────────────────────

# Dizengoff Center, Tel Aviv (OpenCelliD tests)
LAT, LON = 32.0753, 34.7748

# Gov tests work in ITM metres: northing offsets are ground metres (k0 ~ 1).
X0, Y0 = 180000.0, 664000.0
GLAT, GLON = coverage.itm_to_wgs84(X0, Y0)

PHI = "PHI (משרת את הוט ופרטנר)"
PELEPHONE = coverage.GOV_COMPANY_NETWORKS[1][0]
CELLCOM = coverage.GOV_COMPANY_NETWORKS[2][0]
GROUND, ROOF = "תורן קרקעי", "תורן על הגג"
INDOOR = coverage.GOV_INDOOR_TYPE
GEN = "דור"                      # "generation"
INACTIVE = "לא פעיל"


def _rec(company, dy, site_type, tech, dx=0.0, site="1"):
    return {coverage.F_COMPANY: company, coverage.F_SITE: site, coverage.F_CITY: "x",
            coverage.F_ADDRESS: "y", "X_ITM": X0 + dx, "Y_ITM": Y0 + dy,
            coverage.F_TYPE: site_type, coverage.F_PERMIT: "01/01/2026", coverage.F_TECH: tech}


@pytest.fixture
def gov_db(tmp_path):
    recs = [
        _rec(PHI, 1500, GROUND, f"{GEN} 4 5"),           # 4G reach 4000 (strong), 5G reach 2000 (ok)
        _rec(PELEPHONE, 2500, ROOF, f"{GEN}  4"),        # 4G reach 2000: fringe (<= 3000)
        _rec(CELLCOM, 30, INDOOR, f"{GEN} 3 4"),         # indoor small cell: never "coverage"
        _rec(CELLCOM, 40000, GROUND, f"{GEN} 4"),        # outside the search box
        _rec("unknown co", 0, GROUND, f"{GEN} 4"),       # unknown operator: dropped
        _rec(PHI, 0, GROUND, INACTIVE),                  # no generation: dropped
        {coverage.F_COMPANY: PHI, "X_ITM": None, "Y_ITM": None, coverage.F_TECH: f"{GEN} 4"},
    ]
    path = str(tmp_path / "coverage.db")
    coverage.gov_ingest(recs, db_path=path)
    return path


# ── ITM conversion ───────────────────────────────────────────────────────

def test_itm_to_wgs84_matches_a_known_point():
    # Western Wall plaza: ITM (222286, 631556) ~ 31.7767 N, 35.2345 E
    lat, lon = coverage.itm_to_wgs84(222286, 631556)
    assert lat == pytest.approx(31.7767, abs=0.0005)
    assert lon == pytest.approx(35.2345, abs=0.0005)


def test_tech_and_company_parsing():
    assert coverage._gov_techs(f"{GEN} 2 3 4 5") == ["5G", "4G", "3G", "2G"]
    assert coverage._gov_techs(f"{GEN}  4") == ["4G"]
    assert coverage._gov_techs(INACTIVE) == []
    assert coverage._gov_networks(PHI) == ["partner", "hotmobile"]
    assert coverage._gov_networks(PELEPHONE) == ["pelephone"]
    assert coverage._gov_networks("other") == []


# ── gov source ───────────────────────────────────────────────────────────

def test_gov_ingest_counts(gov_db):
    st = coverage.status(gov_db)["gov"]
    assert st["rows"] == "4"
    assert st["by_network"]["partner"] == {"sites": 1, "5G": 1, "4G": 1}
    assert st["by_network"]["hotmobile"] == {"sites": 1, "5G": 1, "4G": 1}
    assert st["by_network"]["cellcom"]["sites"] == 2


def test_gov_ingest_refuses_a_shrunken_registry(gov_db):
    with pytest.raises(ValueError):
        coverage.gov_ingest([_rec(PHI, 0, GROUND, f"{GEN} 4")], db_path=gov_db)
    with pytest.raises(ValueError):
        coverage.gov_ingest([], db_path=gov_db)
    assert coverage.status(gov_db)["gov"]["rows"] == "4"


def test_gov_fetch_pages_until_total():
    calls = []

    def fake(params):
        calls.append(params["offset"])
        recs = [{"n": i} for i in range(params["offset"], min(params["offset"] + params["limit"], 5))]
        return {"records": recs, "total": 5}

    assert len(coverage.gov_fetch(fetch=fake, page=2)) == 5
    assert calls == [0, 2, 4]


def test_gov_check_statuses(gov_db):
    res = coverage.check(GLAT, GLON, db_path=gov_db)
    nets = res["networks"]
    assert res["source"] == "gov"
    assert nets["partner"]["status"] == "covered"
    assert nets["partner"]["best"] == {"tech": "5G", "level": "ok"}
    assert nets["partner"]["by_tech"]["4G"]["level"] == "strong"
    assert nets["partner"]["by_tech"]["4G"]["nearest_m"] == pytest.approx(1500, abs=15)
    assert nets["hotmobile"]["best"] == nets["partner"]["best"]          # shared PHI network
    assert nets["pelephone"]["status"] == "fringe"
    assert nets["pelephone"]["best"] == {"tech": "4G", "level": "fringe"}
    # the indoor cell 30 m away does not make the street "covered"
    assert nets["cellcom"]["status"] == "likely_none"
    assert nets["cellcom"]["indoor_sites_nearby"] == 1
    assert nets["cellcom"]["by_tech"]["4G"]["nearest_m"] is None
    c = res["carriers"]
    assert c["rami_levy"]["status"] == "fringe"
    assert c["golan"]["status"] == "likely_none"
    assert c["mobile019"]["host_network"] == "partner"
    assert c["mobile019"]["status"] == "covered"
    assert c["wecom"]["host_network"] == "cellcom"
    assert c["xphone"]["host_network"] == "hotmobile"
    # neptucom: the customer picks partner or pelephone -> best of the two, both listed
    n = c["neptucom"]
    assert n["host_choice"] is True and n["host_networks"] == ["partner", "pelephone"]
    assert n["status"] == "covered" and n["host_network"] == "partner"
    assert n["per_host"]["pelephone"]["status"] == "fringe"
    assert "host_choice" not in c["golan"]
    assert "reach_is_modelled" in res["notes"]
    assert res["attribution"].startswith("Ministry of Environmental Protection")


def test_host_overrides_from_config(gov_db):
    res = coverage.check(GLAT, GLON, db_path=gov_db,
                         host_overrides={"mobile019": "pelephone", "wecom": "not-a-network",
                                         "xphone": None, "neptucom": ["cellcom"]})
    c = res["carriers"]
    assert c["mobile019"]["status"] == "fringe"                  # override applied
    assert c["wecom"]["host_network"] == "cellcom"               # invalid override ignored
    assert c["xphone"]["status"] == "host_unknown"               # None = unknown
    assert c["neptucom"]["host_networks"] == ["cellcom"] and "host_choice" not in c["neptucom"]


# ── OpenCelliD source ────────────────────────────────────────────────────

def _row(radio, mnc, lat, lon, rng=1000, samples=5, mcc=425, updated=1764000000):
    return f"{radio},{mcc},{mnc},100,{abs(hash((radio, mnc, lat, lon))) % 10**6},0,{lon},{lat},{rng},{samples},1,1700000000,{updated},0"


def _offset(meters_north):
    return LAT + meters_north / 111320.0


def _build(tmp_path, rows, name="coverage.db"):
    src = tmp_path / (name + ".csv.gz")
    with gzip.open(src, "wt", encoding="utf-8") as f:
        f.write("\n".join(rows) + "\n")
    path = str(tmp_path / name)
    coverage.ingest(str(src), db_path=path)
    return path


@pytest.fixture
def db(tmp_path):
    rows = [
        "radio,mcc,net,area,cell,unit,lon,lat,range,samples,changeable,created,updated,averageSignal",
        _row("LTE", 1, _offset(200), LON),             # partner 4G strong
        _row("NR", 1, _offset(2500), LON, rng=1000),   # partner 5G: reach 1200, 1.5x = 1800 -> not seen
        _row("NR", 3, _offset(400), LON, rng=1000),    # pelephone 5G strong (reach 1200, half 600)
        _row("LTE", 2, _offset(1800), LON, rng=2000),  # cellcom 4G ok (reach 2500, half 1250)
        _row("GSM", 7, _offset(50000), LON),           # hotmobile: far outside the search box
        _row("LTE", 1, 40.0, 40.0),                    # outside Israel: dropped
        _row("LTE", 1, LAT, LON, mcc=416),             # another MCC: dropped
        "garbage,line",
    ]
    return _build(tmp_path, rows)


def test_ocid_ingest_filters_and_counts(db):
    st = coverage.status(db)["opencellid"]
    assert st["by_network"] == {"partner": {"4G": 1, "5G": 1}, "pelephone": {"5G": 1},
                                "cellcom": {"4G": 1}, "hotmobile": {"2G": 1}}
    assert st["data_updated"]


def test_ocid_ingest_rejects_empty_file_and_keeps_old_data(db, tmp_path):
    bad = tmp_path / "bad.csv"
    bad.write_text("radio,mcc\n", encoding="utf-8")
    with pytest.raises(ValueError):
        coverage.ingest(str(bad), db_path=db)
    assert coverage.status(db)["opencellid"]["by_network"]["partner"]["4G"] == 1


def test_ocid_check_levels_per_network(db):
    res = coverage.check(LAT, LON, db_path=db, source="opencellid")
    nets = res["networks"]
    assert nets["partner"]["status"] == "covered"
    assert nets["partner"]["best"] == {"tech": "4G", "level": "strong"}
    assert nets["partner"]["by_tech"]["5G"]["level"] == "not_seen"
    assert nets["partner"]["by_tech"]["5G"]["nearest_m"] == pytest.approx(2500, abs=5)
    assert nets["pelephone"]["best"] == {"tech": "5G", "level": "strong"}
    assert nets["cellcom"]["best"] == {"tech": "4G", "level": "ok"}
    assert nets["hotmobile"]["best"] == {"tech": "4G", "level": "strong"}   # shared RAN
    assert res["notes"] == ["5g_data_sparse"]
    assert res["carriers"]["rami_levy"]["best"] == {"tech": "5G", "level": "strong"}


def test_ocid_min_samples_gives_no_data(db):
    res = coverage.check(LAT, LON, db_path=db, source="opencellid", min_samples=10)
    assert all(n["status"] == "no_data" for n in res["networks"].values())


def test_ocid_no_cell_in_reach_is_no_data_unless_dense(tmp_path):
    """LTE cells 4.5 km away: beyond reach (2.5 km) and fringe (3.75 km), inside
    the 5 km density radius. 6 Cellcom cells -> its users clearly pass here, so
    "likely_none"; 2 Partner cells -> "no_data"; Pelephone none -> "no_data"."""
    rows = [_row("LTE", 2, _offset(4500 + i), LON) for i in range(6)]
    rows += [_row("LTE", 1, _offset(4600 + i), LON) for i in range(2)]
    res = coverage.check(LAT, LON, db_path=_build(tmp_path, rows), source="opencellid")
    nets = res["networks"]
    assert nets["cellcom"]["status"] == "likely_none"
    assert nets["cellcom"]["sites_nearby"] == 6
    assert nets["partner"]["status"] == "no_data"
    assert nets["pelephone"]["status"] == "no_data"
    assert res["area_sites_nearby"] == 8


def test_ocid_fringe_beats_no_data(tmp_path):
    rows = [_row("GSM", 2, _offset(4900), LON, rng=800)]     # reach 4000, fringe 6000
    res = coverage.check(LAT, LON, db_path=_build(tmp_path, rows), source="opencellid")
    assert res["networks"]["cellcom"]["status"] == "fringe"


def test_check_rejects_unknown_source(db):
    with pytest.raises(ValueError):
        coverage.check(LAT, LON, db_path=db, source="nope")


# ── geocoding + API ──────────────────────────────────────────────────────

def test_geocode_caches_and_rejects_points_outside_israel(db):
    calls = []

    def fake(params):
        calls.append(params["q"])
        if "nowhere" in params["q"]:
            return [{"lat": "48.85", "lon": "2.35", "display_name": "Paris"}]
        return [{"lat": str(LAT), "lon": str(LON), "display_name": "Dizengoff, Tel Aviv"}]

    hit = coverage.geocode("  Dizengoff   50 ", db_path=db, fetch=fake)
    assert hit == (LAT, LON, "Dizengoff, Tel Aviv")
    assert coverage.geocode("Dizengoff 50", db_path=db, fetch=fake) == hit   # cached, normalized
    assert coverage.geocode("nowhere", db_path=db, fetch=fake) is None
    assert coverage.geocode("nowhere", db_path=db, fetch=fake) is None       # miss cached too
    assert calls == ["Dizengoff 50", "nowhere"]
    assert coverage.geocode("   ", db_path=db, fetch=fake) is None


def test_geocode_cache_expires(db):
    """Typed addresses are not kept past GEOCODE_CACHE_DAYS: an old row is not
    served, and a live lookup purges every expired row."""
    import sqlite3
    calls = []

    def fake(params):
        calls.append(params["q"])
        return [{"lat": str(LAT), "lon": str(LON), "display_name": "Tel Aviv"}]

    conn = sqlite3.connect(db)
    with conn:
        conn.execute("INSERT INTO geocode_cache VALUES (?,?,?,?,?)", ("old street", LAT, LON, "x", "2020-01-01T00:00:00+00:00"))
        conn.execute("INSERT INTO geocode_cache VALUES (?,?,?,?,?)", ("other old", LAT, LON, "y", "2020-01-01T00:00:00+00:00"))
    conn.close()
    assert coverage.geocode("old street", db_path=db, fetch=fake)[2] == "Tel Aviv"
    assert calls == ["old street"]
    conn = sqlite3.connect(db)
    left = [r[0] for r in conn.execute("SELECT query FROM geocode_cache")]
    conn.close()
    assert left == ["old street"]


def test_api_check(gov_db, monkeypatch):
    import app as core
    monkeypatch.setattr(coverage, "DB_PATH", gov_db)
    c = core.app.test_client()
    h = {"X-API-Key": core._get_api_key()}
    r = c.get(f"/api/coverage/check?lat={GLAT}&lon={GLON}", headers=h)
    assert r.status_code == 200
    assert r.get_json()["networks"]["partner"]["status"] == "covered"
    # the gov-only db has no OpenCelliD rows -> 503 for that source
    assert c.get(f"/api/coverage/check?lat={GLAT}&lon={GLON}&source=opencellid", headers=h).status_code == 503
    assert c.get(f"/api/coverage/check?lat={GLAT}&lon={GLON}&source=x", headers=h).status_code == 400
    assert c.get("/api/coverage/check?lat=48.8&lon=2.3", headers=h).status_code == 400
    assert c.get("/api/coverage/check", headers=h).status_code == 400
    assert c.get(f"/api/coverage/check?lat={GLAT}&lon={GLON}").status_code == 401


def test_api_mobile_coverage_public(gov_db, monkeypatch):
    """The /mobile-deals twin needs no auth, answers from the gov registry only
    and ignores a source parameter."""
    import app as core
    monkeypatch.setattr(coverage, "DB_PATH", gov_db)
    c = core.app.test_client()
    r = c.get(f"/api/mobile/coverage?lat={GLAT}&lon={GLON}&source=opencellid")
    assert r.status_code == 200
    body = r.get_json()
    assert body["source"] == "gov"
    assert body["networks"]["partner"]["status"] == "covered"
    assert c.get("/api/mobile/coverage?lat=48.8&lon=2.3").status_code == 400
    assert c.get("/api/mobile/coverage").status_code == 400
    assert c.get("/api/mobile/coverage?address=" + "x" * 201).status_code == 400


def test_purge_geocode_cache(db):
    import sqlite3
    coverage.geocode("fresh", db_path=db, fetch=lambda p: [{"lat": str(LAT), "lon": str(LON), "display_name": "x"}])
    conn = sqlite3.connect(db)
    with conn:
        conn.execute("INSERT INTO geocode_cache VALUES (?,?,?,?,?)", ("stale", LAT, LON, "y", "2020-01-01T00:00:00+00:00"))
    conn.close()
    assert coverage.purge_geocode_cache(db_path=db, dry_run=True) == 1
    assert coverage.purge_geocode_cache(db_path=db) == 1
    assert coverage.purge_geocode_cache(db_path=db) == 0
