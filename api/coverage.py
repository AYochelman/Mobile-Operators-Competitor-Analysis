"""Coverage check by address.

The logic and the tower store live in coverage.py (own SQLite file,
data/coverage.db). Same late-binding scheme as the other blueprints.

Two routes share one handler:
  /api/coverage/check   dashboard, signed-in users, both sources
  /api/mobile/coverage  public /mobile-deals page, no auth, gov registry only,
                        tighter rate limit. Nothing about the visitor is
                        stored; the typed address only lands in the anonymous
                        geocode cache (coverage.geocode_cache).
  /api/coverage/measured  super-admin only: the MoC / Ookla measured map
                        (coverage.moc_check) - no licence to show it to anyone
                        else yet. /measured/summary = the national figures
                        (coverage.moc_summary), same restriction.
"""
import app as core  # noqa: E402  (the monolith; imported at its bottom)
from flask import Blueprint, jsonify, request

import coverage

logger = core.logger
bp = Blueprint("coverage", __name__)


def _point():
    """?address= or ?lat&lon -> ((lat, lon, address_or_None), None) or
    (None, error response). Shared by every route that answers for a point."""
    address = (request.args.get("address") or "").strip()
    if address:
        if len(address) > 200:
            return None, (jsonify({"error": "address too long"}), 400)
        try:
            hit = coverage.geocode(address)
        except Exception as e:  # geocoder down / rate limited
            logger.warning("coverage geocode failed: %s", e)
            return None, (jsonify({"error": "geocoder unavailable"}), 503)
        if not hit:
            return None, (jsonify({"error": "address not found in Israel"}), 404)
        return hit, None
    try:
        lat, lon = float(request.args["lat"]), float(request.args["lon"])
    except (KeyError, ValueError):
        return None, (jsonify({"error": "address or lat+lon required"}), 400)
    b = coverage.IL_BBOX
    if not (b[0] <= lat <= b[1] and b[2] <= lon <= b[3]):
        return None, (jsonify({"error": "point outside Israel"}), 400)
    return (lat, lon, None), None


def _check(source):
    """Shared body: ?address= or ?lat&lon -> coverage.check() JSON response."""
    point, err = _point()
    if err:
        return err
    lat, lon, where = point
    overrides = (core.load_config() or {}).get("coverage_host_networks")
    res = coverage.check(lat, lon, source=source, host_overrides=overrides)
    res["address"] = where
    if not res["has_data"]:
        return jsonify({**res, "error": "no tower data ingested yet"}), 503
    return jsonify(res)


@bp.route("/api/coverage/check", methods=["GET"])
@core.require_auth
@core.limiter.limit("20 per minute")
def api_coverage_check():
    """?address=<free text, Israel>  or  ?lat=..&lon=..   [&source=gov|opencellid]
    -> per network / per carrier estimate from tower proximity (see coverage.py)."""
    source = request.args.get("source") or "gov"
    if source not in coverage.SOURCES:
        return jsonify({"error": f"source must be one of {list(coverage.SOURCES)}"}), 400
    return _check(source)


@bp.route("/api/mobile/coverage", methods=["GET"])
@core.limiter.limit("10 per minute")
def api_mobile_coverage():
    """Public twin for the /mobile-deals coverage tab. Government registry only
    (the OpenCelliD file is CC-BY-SA crowd data and stays dashboard-only)."""
    return _check("gov")


@bp.route("/api/coverage/measured", methods=["GET"])
@core.require_api_key_or_super_admin
@core.limiter.limit("30 per minute")
def api_coverage_measured():
    """?lat=..&lon=..  or  ?address=<free text, Israel>  -> measured speed /
    signal at the point from the Ministry of Communications' cellular map
    (coverage.moc_check). SUPER-ADMIN ONLY: the data is (c) Ookla with no open
    licence, so it is an internal view for the MOCA operator and never reaches
    a workspace user or the public page. /coverage sends the point its own
    check already geocoded; /agent-desk sends the customer's address."""
    point, err = _point()
    if err:
        return err
    lat, lon, where = point
    overrides = (core.load_config() or {}).get("coverage_host_networks")
    res = coverage.moc_check(lat, lon, host_overrides=overrides)
    res["address"] = where
    if not res["has_data"]:
        return jsonify({**res, "error": "no measured data imported yet"}), 503
    return jsonify(res)


@bp.route("/api/coverage/measured/summary", methods=["GET"])
@core.require_api_key_or_super_admin
@core.limiter.limit("30 per minute")
def api_coverage_measured_summary():
    """National measured speed per network and the carrier -> network map
    (coverage.moc_summary), for the launch simulator. SUPER-ADMIN ONLY, same
    licence reason as /api/coverage/measured."""
    overrides = (core.load_config() or {}).get("coverage_host_networks")
    res = coverage.moc_summary(host_overrides=overrides)
    if not res["has_data"]:
        return jsonify({**res, "error": "no measured data imported yet"}), 503
    return jsonify(res)


@bp.route("/api/coverage/status", methods=["GET"])
@core.require_auth
def api_coverage_status():
    """How fresh the tower data is, and rows per network / technology."""
    return jsonify(coverage.status())
