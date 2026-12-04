"""Coverage check by address - PROTOTYPE. Signed-in users only for now.

The logic and the tower store live in coverage.py (own SQLite file,
data/coverage.db). Same late-binding scheme as the other blueprints.
"""
import app as core  # noqa: E402  (the monolith; imported at its bottom)
from flask import Blueprint, jsonify, request

import coverage

logger = core.logger
bp = Blueprint("coverage", __name__)


@bp.route("/api/coverage/check", methods=["GET"])
@core.require_auth
@core.limiter.limit("20 per minute")
def api_coverage_check():
    """?address=<free text, Israel>  or  ?lat=..&lon=..   [&source=gov|opencellid]
    -> per network / per carrier estimate from tower proximity (see coverage.py)."""
    address = (request.args.get("address") or "").strip()
    source = request.args.get("source") or "gov"
    if source not in coverage.SOURCES:
        return jsonify({"error": f"source must be one of {list(coverage.SOURCES)}"}), 400
    where = None
    if address:
        if len(address) > 200:
            return jsonify({"error": "address too long"}), 400
        try:
            hit = coverage.geocode(address)
        except Exception as e:  # geocoder down / rate limited
            logger.warning("coverage geocode failed: %s", e)
            return jsonify({"error": "geocoder unavailable"}), 503
        if not hit:
            return jsonify({"error": "address not found in Israel"}), 404
        lat, lon, where = hit
    else:
        try:
            lat, lon = float(request.args["lat"]), float(request.args["lon"])
        except (KeyError, ValueError):
            return jsonify({"error": "address or lat+lon required"}), 400
        b = coverage.IL_BBOX
        if not (b[0] <= lat <= b[1] and b[2] <= lon <= b[3]):
            return jsonify({"error": "point outside Israel"}), 400
    overrides = (core.load_config() or {}).get("coverage_host_networks")
    res = coverage.check(lat, lon, source=source, host_overrides=overrides)
    res["address"] = where
    if not res["has_data"]:
        return jsonify({**res, "error": "no tower data ingested yet"}), 503
    return jsonify(res)


@bp.route("/api/coverage/status", methods=["GET"])
@core.require_auth
def api_coverage_status():
    """How fresh the tower data is, and rows per network / technology."""
    return jsonify(coverage.status())
