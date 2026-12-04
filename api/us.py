"""Public US plan-comparison API (/us-plans page): catalog feed + anonymous beacon.

Data lives in us_plans.py (SQLite tables us_plans / us_plan_changes / us_events,
seeded from data/us_plans.json by seed_us_plans.py). Same late-binding scheme as
the other blueprints: app.py names are reached as `core.<name>`.
"""
import app as core  # noqa: E402  (the monolith; imported at its bottom)
from flask import Blueprint, jsonify, request

import us_coverage
import us_plans

bp = Blueprint("us", __name__)


@bp.route("/api/us/compare")
@core.limiter.limit("60 per minute")
def api_us_compare():
    """Public feed: every US carrier plan in the catalog + per-carrier summary."""
    payload = core._cached_plans('us_compare', lambda: us_plans.assemble(core._db_path()))
    return core._public_cache(jsonify(payload), 600)


@bp.route("/api/us/event", methods=["POST"])
@core.limiter.limit("240 per minute")
def api_us_event():
    """Anonymous traffic beacon (no PII: ip hashed, sid = random session token)."""
    body = request.get_json(silent=True) or {}
    ok = us_plans.log_event(
        (body.get("type") or "").strip(),
        sid=body.get("sid"),
        carrier=body.get("carrier") or None,
        plan_name=body.get("plan") or None,
        lines=body.get("lines"),
        src=body.get("src") or None,
        campaign=body.get("campaign") or None,
        referrer=body.get("referrer") or None,
        ip_hash=core._guest_ip_hash(),
        db_path=core._db_path(),
    )
    return (jsonify({"ok": True}), 200) if ok else (jsonify({"ok": False}), 400)


@bp.route("/api/us/coverage", methods=["POST"])
@core.limiter.limit("60 per minute")
def api_us_coverage():
    """% of a ZIP area with 4G / 5G coverage per network (FCC National Broadband
    Map, built offline by scripts/build_us_coverage.py). POST so the ZIP never
    lands in an access-log URL; it is not stored. 404 = no ZIP area, or no data
    built yet (the page then falls back to the official map links)."""
    body = request.get_json(silent=True) or {}
    try:
        row = us_coverage.lookup(body.get("zip"))
    except ValueError:
        return jsonify({"error": "zip must be 5 digits"}), 400
    if row is None:
        reason = "no_zip_area" if us_coverage.available() else "no_data"
        return jsonify({"error": "not_found", "reason": reason}), 404
    return jsonify(row)
