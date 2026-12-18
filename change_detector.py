import re
from difflib import SequenceMatcher


def _coerce(v):
    """Normalize a field value to a canonical numeric type.
    Handles str/int/float mismatches that arise from SQLite TEXT vs INTEGER storage.
    '7000' and 7000 and 7000.0 all become int 7000.
    Returns None unchanged; non-numeric strings returned as-is.
    """
    if v is None:
        return None
    try:
        f = float(v)
        return int(f) if f == int(f) else f
    except (ValueError, TypeError):
        return v


def _group_key(plan):
    """Group key for the per-group removal guard. Uses extras[0] when present
    (country / region for global+abroad plans), otherwise None.
    """
    extras = plan.get("extras") or []
    return extras[0] if extras else None


def detect_changes(old_plans, new_plans, per_group_extras=False, classify=None):
    """
    Compare two lists of plan dicts.
    Returns list of change dicts:
      {carrier, plan_name, change_type, old_val, new_val}
    change_type: 'price_change' | 'new_plan' | 'removed_plan' | 'extras_change'

    When per_group_extras=True, the removed-plan guard is tightened to the
    (carrier, extras[0]) tuple so partial scrapes of per-country / per-region
    providers (e.g. Saily's 199 country pages) don't produce false removals
    when only a few country pages fail to load.
    """
    old_map = {(p["carrier"], p["plan_name"]): p for p in old_plans}
    new_map = {(p["carrier"], p["plan_name"]): p for p in new_plans}
    changes = []

    DETAIL_FIELDS = {
        "days":    "ימים",
        "data_gb": "גלישה",
        "minutes": "דקות",
        "sms":     "SMS",
        # Domestic intro offers ("39 ₪ for 3 months, then 49"). Only plans that
        # carry the keys are compared, so abroad / global rows are unaffected.
        "promo_price":  "מחיר מבצע",
        "promo_months": "חודשי מבצע",
    }

    for key, new_plan in new_map.items():
        if key not in old_map:
            changes.append({
                "carrier": key[0], "plan_name": key[1],
                "change_type": "new_plan",
                "old_val": None, "new_val": new_plan.get("price")
            })
        else:
            old_plan = old_map[key]
            # For global plans priced in foreign currency (USD/EUR),
            # compare original_price — not the ILS-converted price —
            # so exchange-rate fluctuations don't trigger false alerts.
            currency = old_plan.get("currency") or new_plan.get("currency")
            if currency and currency != "ILS":
                old_price_cmp = old_plan.get("original_price")
                new_price_cmp = new_plan.get("original_price")
            else:
                old_price_cmp = old_plan.get("price")
                new_price_cmp = new_plan.get("price")

            if old_price_cmp != new_price_cmp:
                changes.append({
                    "carrier": key[0], "plan_name": key[1],
                    "change_type": "price_change",
                    "old_val": old_plan.get("price"),
                    "new_val": new_plan.get("price")
                })
            old_extras = sorted(old_plan.get("extras") or [])
            new_extras = sorted(new_plan.get("extras") or [])
            if old_extras != new_extras:
                changes.append({
                    "carrier": key[0], "plan_name": key[1],
                    "change_type": "extras_change",
                    "old_val": old_extras, "new_val": new_extras
                })
            # Detect changes in detail fields (days, data_gb, minutes, sms)
            # Use _coerce() to avoid false positives from str/int type mismatches
            # (e.g. DB stores '7000' as TEXT but scraper returns int 7000)
            changed = []
            for field, label in DETAIL_FIELDS.items():
                old_v = old_plan.get(field)
                new_v = new_plan.get(field)
                if (old_v is not None or new_v is not None) and _coerce(old_v) != _coerce(new_v):
                    changed.append((label, old_v, new_v))
            if changed:
                old_desc = ", ".join(f"{lb}: {o}" for lb, o, _ in changed)
                new_desc = ", ".join(f"{lb}: {n}" for lb, _, n in changed)
                changes.append({
                    "carrier": key[0], "plan_name": key[1],
                    "change_type": "details_change",
                    "old_val": old_desc, "new_val": new_desc
                })

    # carriers that returned ≥1 plan in the new scrape
    carriers_with_new_data = {p["carrier"] for p in new_plans}
    groups_with_new_data = (
        {(p["carrier"], _group_key(p)) for p in new_plans}
        if per_group_extras else None
    )

    for key in old_map:
        if key not in new_map:
            # Guard: if scraper returned 0 plans for this carrier, skip removal.
            # This prevents false "removed" badges when Incapsula / bot-detection
            # blocks the scraper and it returns an empty list.
            if key[0] not in carriers_with_new_data:
                continue
            # Per-group guard for per-country / per-region scrapers: skip
            # removals whose group (extras[0]) didn't appear in the new scrape
            # at all, so a single failed country page doesn't claim the
            # country's plans were removed.
            if groups_with_new_data is not None:
                old_group = _group_key(old_map[key])
                if (key[0], old_group) not in groups_with_new_data:
                    continue
            changes.append({
                "carrier": key[0], "plan_name": key[1],
                "change_type": "removed_plan",
                "old_val": old_map[key].get("price"), "new_val": None
            })

    if classify is None:
        classify = not per_group_extras
    if classify:
        changes = classify_changes(changes, old_plans, new_plans)
    return changes


# ── Rename / promo classification ───────────────────────────────────────────
#
# detect_changes keys a plan on its exact (carrier, plan_name). A carrier that
# renames a plan ("wecomBasic" -> "חבילה בסיסית"), fixes a typo ("קוים" ->
# "קווים") or carries the price in the name ("זוג קוים ב 50 ₪" -> "... ב 40 ₪")
# therefore shows up as a launch plus a removal, and a real price cut is never
# logged as one. classify_changes pairs such launches and removals of the same
# carrier in the same run and rewrites them:
#   same price      -> one details_change (the name), note "שינוי שם"
#   different price -> one price_change under the new name, note with the old name
# A launch that stays unpaired but sits next to a live plan with the same
# allowance gets a note naming that plan ("באותו נפח כמו ...") - typically a promotion
# offered alongside the regular price.
#
# Pairing needs the same allowance (data, minutes, days) - a pair is never made
# on the name alone - plus either a similar name, or the same price when that
# allowance+price combination is unique on both sides of the carrier's run.

_PRICE_IN_NAME = re.compile(r'(?:ב\s*-?\s*)?\d+(?:[.,]\d+)?\s*(?:₪|ש"ח|ש״ח|שח)')
_NAME_STOP = {"חבילת", "חבילה", "מסלול", "new", "plus"}
RENAME_MIN_SIM = 0.6


def _norm_name(name):
    s = (name or "").lower()
    s = _PRICE_IN_NAME.sub(" ", s)
    s = s.replace("״", '"').replace("׳", "'").replace("קווים", "קוים")
    s = re.sub(r"\b20\d\d\b", " ", s)
    s = re.sub(r"[^\w\"']+", " ", s)
    return " ".join(s.split())


def name_similarity(a, b):
    """0..1 similarity of two plan names, ignoring prices, years, punctuation and
    generic words ("חבילת", "מסלול", "NEW"). Containment counts: "5G Max VIP All"
    vs "חבילת 5G MAX" share every token of the shorter name."""
    na, nb = _norm_name(a), _norm_name(b)
    if not na or not nb:
        return 0.0
    if na == nb:
        return 1.0
    ratio = SequenceMatcher(None, na, nb).ratio()
    ta = {t for t in na.split() if t not in _NAME_STOP}
    tb = {t for t in nb.split() if t not in _NAME_STOP}
    contain = 0.0
    if len(ta) >= 2 and len(tb) >= 2:
        contain = len(ta & tb) / min(len(ta), len(tb))
    return max(ratio, contain)


def _specs(plan):
    return tuple(_coerce(plan.get(f)) for f in ("data_gb", "minutes", "days"))


def _has_specs(spec):
    return spec[0] is not None or spec[1] is not None


def _price_of(plan):
    return _coerce(plan.get("price"))


def _fmt_price(v):
    v = _coerce(v)
    return "" if v is None else f"{v} ₪"


def classify_changes(changes, old_plans, new_plans):
    """Rewrite launch+removal pairs that are really renames / price changes, and
    annotate launches that sit next to a live plan with the same allowance.
    Pure: returns a new list, never touches the DB."""
    old_map = {(p["carrier"], p["plan_name"]): p for p in old_plans}
    new_map = {(p["carrier"], p["plan_name"]): p for p in new_plans}
    launches = [c for c in changes if c.get("change_type") == "new_plan"
                and (c["carrier"], c["plan_name"]) in new_map]
    removals = [c for c in changes if c.get("change_type") == "removed_plan"
                and (c["carrier"], c["plan_name"]) in old_map]
    if not launches:
        return changes

    def _count(items, plan_map, carrier, spec, price):
        return sum(1 for c in items if c["carrier"] == carrier
                   and _specs(plan_map[(c["carrier"], c["plan_name"])]) == spec
                   and _price_of(plan_map[(c["carrier"], c["plan_name"])]) == price)

    candidates = []
    for n in launches:
        np_ = new_map[(n["carrier"], n["plan_name"])]
        nspec = _specs(np_)
        if not _has_specs(nspec):
            continue
        for r in removals:
            if r["carrier"] != n["carrier"]:
                continue
            op = old_map[(r["carrier"], r["plan_name"])]
            if _specs(op) != nspec:
                continue
            same_price = _price_of(op) == _price_of(np_)
            sim = name_similarity(op["plan_name"], np_["plan_name"])
            unique = same_price and \
                _count(launches, new_map, n["carrier"], nspec, _price_of(np_)) == 1 and \
                _count(removals, old_map, r["carrier"], nspec, _price_of(op)) == 1
            if sim >= RENAME_MIN_SIM or unique:
                candidates.append((sim, same_price, id(n), id(r), n, r))

    candidates.sort(key=lambda t: (t[0], t[1]), reverse=True)
    used, pairs = set(), []
    for sim, same_price, nid, rid, n, r in candidates:
        if nid in used or rid in used:
            continue
        used.update((nid, rid))
        pairs.append((n, r, same_price, sim >= RENAME_MIN_SIM))

    out = [c for c in changes if id(c) not in used]
    for n, r, same_price, similar in pairs:
        op = old_map[(r["carrier"], r["plan_name"])]
        np_ = new_map[(n["carrier"], n["plan_name"])]
        if same_price:
            out.append({
                "carrier": n["carrier"], "plan_name": n["plan_name"],
                "change_type": "details_change",
                "old_val": f"שם: {op['plan_name']}", "new_val": f"שם: {np_['plan_name']}",
                # A dissimilar name paired only by a unique price+allowance is
                # worded as a replacement, not asserted to be the same product.
                "note": (f"שינוי שם (היה: {op['plan_name']})" if similar else
                         f"מחליף את {op['plan_name']} באותו מחיר ונפח"),
                "renamed_from": op["plan_name"],
            })
        else:
            out.append({
                "carrier": n["carrier"], "plan_name": n["plan_name"],
                "change_type": "price_change",
                "old_val": op.get("price"), "new_val": np_.get("price"),
                "note": f"שינוי מחיר עם שינוי שם (היה: {op['plan_name']})",
                "renamed_from": op["plan_name"],
            })

    # Unpaired launches next to a live, pre-existing plan with the same allowance.
    for c in out:
        if c.get("change_type") != "new_plan" or c.get("note"):
            continue
        np_ = new_map.get((c["carrier"], c["plan_name"]))
        if not np_ or not _has_specs(_specs(np_)):
            continue
        bases = [p for p in new_plans
                 if p["carrier"] == c["carrier"] and p["plan_name"] != c["plan_name"]
                 and (p["carrier"], p["plan_name"]) in old_map
                 and _specs(p) == _specs(np_) and _price_of(p) is not None
                 and _price_of(p) != _price_of(np_)]
        if not bases:
            continue
        base = max(bases, key=lambda p: (name_similarity(p["plan_name"], np_["plan_name"]),
                                         -abs((_price_of(p) or 0) - (_price_of(np_) or 0))))
        c["note"] = (f"באותו נפח כמו {base['plan_name']} "
                     f"({_fmt_price(base.get('price'))}), שנשאר באוויר")
        c["alongside"] = base["plan_name"]
    return out


def detect_content_changes(old_plans, new_plans):
    """
    Compare content service plans.
    Returns list of change dicts:
      {service, carrier, change_type, old_val, new_val}
    change_type: 'price_change' | 'trial_change' | 'new_service'
    """
    old_map = {(p["service"], p["carrier"]): p for p in old_plans}
    changes = []
    bad = ("לא נמצא", "שגיאה", "לא זמין")

    for plan in new_plans:
        key     = (plan["service"], plan["carrier"])
        price   = plan.get("price")
        trial   = plan.get("free_trial")
        old     = old_map.get(key)

        if not old:
            if price and price not in bad:
                changes.append({"service": plan["service"], "carrier": plan["carrier"],
                                 "change_type": "new_service", "old_val": None, "new_val": price})
            continue

        old_price = old.get("price")
        old_trial = old.get("free_trial")

        if old_price and old_price != price and price not in bad:
            changes.append({"service": plan["service"], "carrier": plan["carrier"],
                             "change_type": "price_change",
                             "old_val": old_price, "new_val": price})

        if old_trial and trial and old_trial != trial:
            changes.append({"service": plan["service"], "carrier": plan["carrier"],
                             "change_type": "trial_change",
                             "old_val": old_trial, "new_val": trial})

    return changes
