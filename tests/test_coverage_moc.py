"""Offline tests for the MoC / Ookla cellular-map import in coverage.py
(moc_download / moc_check). A fake ArcGIS server stands in for the six
FeatureServer layers and the web map; no network."""
import pytest

import coverage

LAT, LON = 32.0778, 34.7742          # Dizengoff, Tel Aviv
FAR_LAT = LAT + 0.009                # ~1 km north: outside a res-8 hexagon, inside res 7


def _speed(fid, op, tech, dl, lat=LAT, lon=LON, h3="h8a", n=50):
    return {"fid": fid, "h3_index": h3, "operator_name": op, "tech": tech,
            "download_mbps": dl, "upload_mbps": 10.0, "latency_ms": 20.0,
            "download_count": n, "aggregation_start": "2026-04-01",
            "aggregation_end": "2026-10-01", "_c": (lon, lat)}


def _signal(fid, grp, tech, rsrp, ss, lat=LAT, lon=LON, h3="h8a"):
    return {"fid": fid, "h3_index": h3, "group_name": grp, "tech": tech,
            "rsrp": rsrp, "rsrp_count": 100, "ss_rsrp": ss, "ss_rsrp_count": 200,
            "rssi": -60, "rssi_count": 50, "aggregation_start": "2026-04-01",
            "aggregation_end": "2026-10-01", "_c": (lon, lat)}


LAYERS = {
    ("speed", 8): [_speed(1, "Partner", "5G", 383.1), _speed(2, "Partner", "1G", 284.5),
                   _speed(3, "HOT Mobile", "4G", 71.0), _speed(4, "Cellcom", "4G", 42.2),
                   _speed(5, "Max", "5G", 452.5),          # best-of summary, dropped
                   _speed(6, "Partner", "3G", 5.0),        # unknown tech, dropped
                   _speed(7, "Partner", "4G", 9.0, lat=40.0, lon=10.0)],   # outside Israel
    # Pelephone only measured at res 7 here -> falls back to the larger hexagon
    ("speed", 7): [_speed(10, "Pelephone", "5G", 231.9, h3="h7a"),
                   _speed(11, "Cellcom", "4G", 1.0, h3="h7a")],
    ("speed", 6): [_speed(20, "Pelephone", "4G", 2.0, h3="h6a")],
    ("signal", 8): [_signal(1, "Group A", "4G", -97.0, -96.3), _signal(2, "Group A", "5G", -92.4, -97.0),
                    _signal(3, "Group B", "4G", -94.0, -97.0), _signal(4, "Max", "4G", -90, -90)],
    ("signal", 7): [_signal(10, "Group C", "5G", -96.0, -102.0, h3="h7a")],
    ("signal", 6): [],
}


def _url(kind, res):
    return f"https://fake/{kind}{res}/FeatureServer/0"


class FakeArcGIS:
    def __init__(self, layers=LAYERS, webmap=True, short=None):
        self.layers, self.webmap, self.short, self.calls = layers, webmap, short, 0

    def __call__(self, url, params):
        self.calls += 1
        if url == coverage.MOC_WEBMAP:
            if not self.webmap:
                raise RuntimeError("web map down")
            sub = [{"title": f"{'Download' if k == 'speed' else 'Signal_Strength'}_Res{r}",
                    "url": _url(k, r)} for (k, r) in self.layers]
            return {"operationalLayers": [{"title": "Network Performance", "layers": sub}]}
        key = next(k for k in self.layers if url == _url(*k) + "/query")
        feats = self.layers[key]
        if params.get("returnDistinctValues"):
            fields = params["outFields"].split(",")
            rows = sorted({tuple(f[x] for x in fields) for f in feats})
            return {"features": [{"attributes": dict(zip(fields, r))} for r in rows]}
        if params.get("returnCountOnly"):
            return {"count": len(feats) + (1 if key == self.short else 0)}
        off, n = params["resultOffset"], params["resultRecordCount"]
        page = feats[off:off + n]
        return {"features": [{"attributes": {k: v for k, v in f.items() if k != "_c"},
                              "centroid": {"x": f["_c"][0], "y": f["_c"][1]}} for f in page],
                "exceededTransferLimit": off + n < len(feats)}


@pytest.fixture
def moc_db(tmp_path):
    path = str(tmp_path / "coverage.db")
    coverage.moc_download(fetch=FakeArcGIS(), db_path=path)
    return path


def test_layers_follow_web_map_and_fall_back():
    assert coverage.moc_layers(FakeArcGIS())[("speed", 8)] == _url("speed", 8)
    assert coverage.moc_layers(FakeArcGIS(webmap=False)) == coverage.MOC_LAYERS


def test_fetch_layer_pages_and_refuses_partial():
    fake = FakeArcGIS()
    assert len(coverage.moc_fetch_layer(_url("speed", 8), fetch=fake, page=2)) == 7
    with pytest.raises(RuntimeError, match="got 7 of 8"):
        coverage.moc_fetch_layer(_url("speed", 8), fetch=FakeArcGIS(short=("speed", 8)))


def test_download_filters_and_records_period(moc_db):
    st = coverage.moc_status(moc_db)
    assert st["period"] == ["2026-04-01", "2026-10-01"]
    assert st["by_res"][8]["speed_rows"] == 4          # Max, 3G, outside-Israel dropped
    assert st["by_res"][8]["signal_rows"] == 3          # Max group dropped
    assert st["res8_hexes_by_network"]["partner"] == {"5G": 1, "all": 1}


def test_download_is_all_or_nothing(moc_db):
    with pytest.raises(RuntimeError):
        coverage.moc_download(fetch=FakeArcGIS(short=("signal", 7)), db_path=moc_db)
    assert coverage.moc_status(moc_db)["by_res"][8]["speed_rows"] == 4


def test_download_refuses_shrink(moc_db):
    tiny = {k: v[:1] for k, v in LAYERS.items()}
    with pytest.raises(ValueError, match="shrank"):
        coverage.moc_download(fetch=FakeArcGIS(layers=tiny), db_path=moc_db)


def test_check_point(moc_db):
    res = coverage.moc_check(LAT, LON, db_path=moc_db)
    p, c, pel = res["networks"]["partner"], res["networks"]["cellcom"], res["networks"]["pelephone"]
    assert res["has_data"] and res["source"] == "moc"
    assert p["status"] == "measured"
    assert p["speed"]["5G"] == {"download_mbps": 383.1, "upload_mbps": 10.0, "latency_ms": 20,
                                "samples": 50, "res": 8}
    # 5G signal is the NR measurement (SS-RSRP), 4G the LTE RSRP
    assert p["signal"]["5G"]["dbm"] == -97.0 and p["signal"]["4G"]["dbm"] == -97.0
    assert p["signal"]["4G"]["level"] == "fair"
    # the shared network: HOT gets Partner's signal, its own speed rows
    hot = res["networks"]["hotmobile"]
    assert hot["signal"] == p["signal"] and set(hot["speed"]) == {"4G"}
    # Cellcom has res-8 data, so its coarser res-7 row is not used
    assert c["speed"]["4G"]["download_mbps"] == 42.2 and c["speed"]["4G"]["res"] == 8
    # Pelephone falls back to res 7
    assert pel["speed"]["5G"]["res"] == 7 and pel["signal"]["5G"]["dbm"] == -102.0
    assert res["carriers"]["rami_levy"]["host_network"] == "pelephone"
    assert res["carriers"]["neptucom"]["host_network"] == "partner"     # faster of its 2 hosts


def test_check_outside_res8_hexagon_uses_coarser(moc_db):
    res = coverage.moc_check(FAR_LAT, LON, db_path=moc_db)
    p = res["networks"]["partner"]
    assert p["status"] == "no_measurements"        # partner only has res-8 rows
    assert res["networks"]["cellcom"]["speed"]["4G"]["res"] == 7


def test_check_far_away_has_nothing(moc_db):
    res = coverage.moc_check(30.30, 35.10, db_path=moc_db)
    assert all(n["status"] == "no_measurements" for n in res["networks"].values())


def test_signal_levels():
    assert [coverage._moc_signal_level(v) for v in (-80, -90, -100, -110, -120, None)] == \
        ["excellent", "good", "fair", "weak", "very_weak", None]


def test_api_measured_super_admin_only(moc_db, monkeypatch):
    import app as core
    monkeypatch.setattr(coverage, "DB_PATH", moc_db)
    c = core.app.test_client()
    url = f"/api/coverage/measured?lat={LAT}&lon={LON}"
    r = c.get(url, headers={"X-API-Key": core._get_api_key()})
    assert r.status_code == 200
    assert r.get_json()["networks"]["partner"]["speed"]["5G"]["download_mbps"] == 383.1
    # anonymous, and signed-in users below super_admin, are refused
    assert c.get(url).status_code == 401
    monkeypatch.setattr(core, "_verify_supabase_jwt", lambda t: {"email": "viewer@example.com"})
    for role in ("viewer", "admin"):
        monkeypatch.setattr(core, "_get_user_context", lambda e, role=role: {"role": role})
        assert c.get(url, headers={"Authorization": "Bearer x"}).status_code == 401
    monkeypatch.setattr(core, "_get_user_context", lambda e: {"role": "super_admin"})
    assert c.get(url, headers={"Authorization": "Bearer x"}).status_code == 200


def test_api_measured_by_address(moc_db, monkeypatch):
    """/agent-desk sends the customer's address: geocoded like /coverage/check,
    with the same errors."""
    import app as core
    monkeypatch.setattr(coverage, "DB_PATH", moc_db)
    monkeypatch.setattr(coverage, "geocode", lambda q: (LAT, LON, "Dizengoff 50, Tel Aviv") if "50" in q else None)
    c = core.app.test_client()
    h = {"X-API-Key": core._get_api_key()}
    r = c.get("/api/coverage/measured?address=Dizengoff 50", headers=h)
    assert r.status_code == 200
    body = r.get_json()
    assert body["address"] == "Dizengoff 50, Tel Aviv"
    assert body["networks"]["partner"]["speed"]["5G"]["download_mbps"] == 383.1
    assert body["carriers"]["mobile019"]["host_network"] == "partner"
    assert c.get("/api/coverage/measured?address=nowhere", headers=h).status_code == 404
    assert c.get("/api/coverage/measured?address=" + "x" * 201, headers=h).status_code == 400
    assert c.get("/api/coverage/measured?address=Dizengoff 50").status_code == 401

    def down(q):
        raise RuntimeError("nominatim 429")
    monkeypatch.setattr(coverage, "geocode", down)
    assert c.get("/api/coverage/measured?address=Dizengoff 50", headers=h).status_code == 503


def test_weighted_median():
    wm = coverage._weighted_median
    assert wm([(10, 1), (20, 1), (30, 1)]) == 20
    assert wm([(10, 1), (100, 5)]) == 100          # the busy hexagon wins
    assert wm([(10, 3), (100, 1)]) == 10
    assert wm([(None, 5), (40, 1)]) == 40
    assert wm([]) is None and wm([(5, 0)]) is None


def test_summary_national(moc_db):
    s = coverage.moc_summary(db_path=moc_db)
    assert s["has_data"] and s["period"] == ["2026-04-01", "2026-10-01"]
    p5 = s["networks"]["partner"]["5G"]
    assert p5["download_mbps"] == 383.1 and p5["samples"] == 50 and p5["hexes"] == 1
    assert s["networks"]["pelephone"] == {}         # res-7 only: not in the national figure
    assert s["carriers"]["mobile019"]["host_network"] == "partner"
    assert s["carriers"]["rami_levy"]["host_network"] == "pelephone"


def test_api_measured_summary_super_admin_only(moc_db, tmp_path, monkeypatch):
    """The launch simulator's national figures: same licence gate as /measured."""
    import app as core
    monkeypatch.setattr(coverage, "DB_PATH", moc_db)
    c = core.app.test_client()
    url = "/api/coverage/measured/summary"
    r = c.get(url, headers={"X-API-Key": core._get_api_key()})
    assert r.status_code == 200 and r.get_json()["networks"]["partner"]["5G"]["download_mbps"] == 383.1
    assert c.get(url).status_code == 401
    monkeypatch.setattr(core, "_verify_supabase_jwt", lambda t: {"email": "admin@example.com"})
    monkeypatch.setattr(core, "_get_user_context", lambda e: {"role": "admin"})
    assert c.get(url, headers={"Authorization": "Bearer x"}).status_code == 401
    monkeypatch.setattr(coverage, "DB_PATH", str(tmp_path / "empty.db"))
    assert c.get(url, headers={"X-API-Key": core._get_api_key()}).status_code == 503


def test_api_measured_validation(tmp_path, monkeypatch):
    import app as core
    monkeypatch.setattr(coverage, "DB_PATH", str(tmp_path / "empty.db"))
    c = core.app.test_client()
    h = {"X-API-Key": core._get_api_key()}
    assert c.get("/api/coverage/measured?lat=x&lon=1", headers=h).status_code == 400
    assert c.get("/api/coverage/measured?lat=48.8&lon=2.3", headers=h).status_code == 400
    r = c.get(f"/api/coverage/measured?lat={LAT}&lon={LON}", headers=h)
    assert r.status_code == 503 and r.get_json()["error"] == "no measured data imported yet"


def _requarter(layers, start="2026-07-01", end="2027-01-01", only=None):
    """The same layers republished for another period (only=a set of keys:
    just those layers - a republish caught half-way)."""
    return {k: [{**f, "aggregation_start": start, "aggregation_end": end}
                if only is None or k in only else f for f in feats]
            for k, feats in layers.items()}


def test_refresh_unchanged_costs_only_the_check(moc_db):
    fake = FakeArcGIS()
    r = coverage.moc_refresh(fetch=fake, db_path=moc_db)
    assert r == {"status": "unchanged", "period": ["2026-04-01", "2026-10-01"]}
    assert fake.calls == 7            # web map + one distinct query per layer


def test_refresh_downloads_a_new_quarter(moc_db):
    r = coverage.moc_refresh(fetch=FakeArcGIS(_requarter(LAYERS)), db_path=moc_db)
    assert r["status"] == "updated"
    assert r["previous"] == ["2026-04-01", "2026-10-01"]
    assert coverage.moc_status(moc_db)["period"] == ["2026-07-01", "2027-01-01"]


def test_refresh_refuses_a_half_republished_map(moc_db):
    half = _requarter(LAYERS, only={("speed", 8), ("signal", 8)})
    r = coverage.moc_refresh(fetch=FakeArcGIS(half), db_path=moc_db)
    assert r["status"] == "mixed"
    assert coverage.moc_status(moc_db)["period"] == ["2026-04-01", "2026-10-01"]
    # force does not override the mix either
    assert coverage.moc_refresh(fetch=FakeArcGIS(half), db_path=moc_db, force=True)["status"] == "mixed"


def test_refresh_fills_an_empty_store_and_force_redownloads(tmp_path, moc_db):
    empty = str(tmp_path / "empty.db")
    assert coverage.moc_refresh(fetch=FakeArcGIS(), db_path=empty)["status"] == "updated"
    assert coverage.moc_refresh(fetch=FakeArcGIS(), db_path=moc_db, force=True)["status"] == "updated"


def test_refresh_job_messages(monkeypatch):
    import app as core
    sent = []
    monkeypatch.setattr(core, "load_config", lambda: {"telegram_bot_token": "x"})
    import notifier
    monkeypatch.setattr(notifier, "send_notification", lambda m, c: sent.append(m) or True)

    monkeypatch.setattr(coverage, "moc_refresh", lambda force=False: {"status": "unchanged",
                                                                      "period": ["a", "b"]})
    r = core.run_moc_refresh_job()
    assert r["message"] is None and not r["sent"] and sent == []

    monkeypatch.setattr(coverage, "moc_refresh", lambda force=False: {
        "status": "updated", "previous": ["2026-04-01", "2026-10-01"],
        "period": ["2026-07-01", "2027-01-01"], "by_res": {8: {"speed_rows": 5, "signal_rows": 7}}})
    r = core.run_moc_refresh_job()
    assert r["sent"] and "2026-07-01 עד 2027-01-01" in sent[-1] and "רזולוציה 8" in sent[-1]

    def boom(force=False):
        raise RuntimeError("arcgis down")
    monkeypatch.setattr(coverage, "moc_refresh", boom)
    r = core.run_moc_refresh_job()
    assert r["status"] == "error" and "arcgis down" in sent[-1]

    monkeypatch.setattr(core, "load_config", lambda: {"moc_refresh_enabled": False})
    assert core.run_moc_refresh_job() == {"status": "disabled"}


def test_refresh_now_endpoint(monkeypatch):
    import app as core
    monkeypatch.setattr(coverage, "moc_refresh", lambda force=False: {
        "status": "unchanged", "period": ["2026-04-01", "2026-10-01"], "force": force})
    c = core.app.test_client()
    assert c.get("/api/coverage/moc-refresh/now").status_code == 401
    r = c.get("/api/coverage/moc-refresh/now?send=false&force=true",
              headers={"X-API-Key": core._get_api_key()})
    assert r.status_code == 200 and r.get_json()["force"] is True


def test_moc_stays_off_the_api(moc_db):
    # no licence yet: not selectable via /api/coverage/check, not in /api/coverage/status
    # (the only route is the super-admin /api/coverage/measured, tested above)
    assert "moc" not in coverage.SOURCES
    assert set(coverage.status(moc_db)) == {"gov", "opencellid"}
    with pytest.raises(ValueError):
        coverage.check(LAT, LON, db_path=moc_db, source="moc")
