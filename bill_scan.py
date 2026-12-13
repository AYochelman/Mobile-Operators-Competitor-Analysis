"""Reads an Israeli mobile bill and recommends where it can, and should, move.

Two halves:

* read_bill() - ONE Claude vision call over the uploaded bill (photos or a PDF).
  It returns plan facts only: the carrier, and per line the monthly plan charge,
  a recurring discount and when it ends, the data allowance and what was used,
  minutes, roaming / add-on / device charges. Privacy by construction: the
  schema has no field for a name, ID number, address, phone, account or card
  number, the prompt tells the model to leave them out, and scrub_text() strips
  any long digit run that still slips into a text field. The uploaded file is
  never written anywhere; it lives in the request's memory only.

* recommend() - PURE: a (user-confirmed) bill against the normalized
  /api/mobile/compare feed (api/mobile.py `_assemble_mobile_plans`). Per line it
  works out what the line needs (usage + headroom, else today's allowance) and
  picks: the cheapest plan that covers it, the cheapest on the SAME host
  network (same reception as today, coverage.CARRIER_HOST_NETWORK), the
  cheapest that keeps today's terms, and the cheapest at the current carrier
  (a plan change without moving). Multi-line prices ("25 ₪ a line for 3
  lines") are never offered to a single line; they only enter the household
  view - every line at one carrier - and only when enough lines take that same
  plan. When a line has no price, the household totals are withheld (partial)
  rather than summed over the priced lines. Costs are FIRST-YEAR, so a promo price counts only for its months
  (the same rule /agent-desk uses), and a discount on the bill that ends inside
  the year counts only until it ends.

"Possible" = every plan that covers the line for less. "Recommended" = the
same-network option when it is within RECOMMEND_SLACK of the cheapest (no
coverage risk), else the cheapest, else a plan change at the current carrier,
else "stay": the line is already priced well.

Calls the Messages API over plain HTTP like the project's other Claude call
sites (banner_vision.py, api/chat.py), so usage lands in `claude_api_usage`
through the caller-supplied `record` hook. Tests: tests/test_bill_scan.py.
"""
import json
import logging
import math
import re
from datetime import date

import requests

logger = logging.getLogger(__name__)

DEFAULT_MODEL = "claude-opus-5-5"
API_URL = "https://api.anthropic.com/v1/messages"
FALLBACK_MODELS = ("claude-opus-5-5", "claude-opus-5", "claude-sonnet-5-5", "claude-fable-5-2")
DEFAULT_VAT = 0.18                 # Israeli VAT since 2025-01-01 (config: vat_rate)

CARRIERS = ("partner", "pelephone", "hotmobile", "cellcom", "mobile019",
            "xphone", "wecom", "neptucom", "golan", "rami_levy")
LINE_TYPES = ("phone", "data_only", "kosher")
MAX_LINES = 8

# A line is worth moving only when the first-year saving clears both bars.
MIN_SAVING_YEAR = 60.0             # ₪5 a month
MIN_SAVING_SHARE = 0.08            # 8% of what the line costs today
RECOMMEND_SLACK = 60.0             # same-network pick may cost up to ₪60/yr more than the cheapest
UNLIMITED_GUESS_GB = 300           # an unlimited plan with no usage on the bill
DEFAULT_NEED_GB = 50               # neither allowance nor usage readable
INF = float("inf")

_NUM = {"anyOf": [{"type": "number"}, {"type": "null"}]}
_INT = {"anyOf": [{"type": "integer"}, {"type": "null"}]}

SCHEMA = {
    "type": "object",
    "properties": {
        "is_mobile_bill": {"type": "boolean"},
        "carrier": {"type": "string", "enum": list(CARRIERS) + ["other", "unknown"]},
        "billing_period": {"type": "string"},
        "total_amount": _NUM,
        "amounts_include_vat": {"type": "boolean"},
        "lines": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "plan_name": {"type": "string"},
                    "monthly_price": _NUM,
                    "list_price": _NUM,
                    "discount_end": {"type": "string"},
                    "data_allowance_gb": _NUM,
                    "data_unlimited": {"type": "boolean"},
                    "data_used_gb": _NUM,
                    "minutes_used": _NUM,
                    "line_type": {"type": "string", "enum": list(LINE_TYPES)},
                    "is_5g": {"type": "boolean"},
                    "roaming_charges": _NUM,
                    "addons": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {"name": {"type": "string"}, "monthly_price": _NUM},
                            "required": ["name", "monthly_price"],
                            "additionalProperties": False,
                        },
                    },
                    "device_installment": _NUM,
                    "device_installments_left": _INT,
                },
                "required": ["plan_name", "monthly_price", "list_price", "discount_end",
                             "data_allowance_gb", "data_unlimited", "data_used_gb", "minutes_used",
                             "line_type", "is_5g", "roaming_charges", "addons",
                             "device_installment", "device_installments_left"],
                "additionalProperties": False,
            },
        },
        "confidence": {"type": "string", "enum": ["high", "medium", "low"]},
        "notes": {"type": "string"},
    },
    "required": ["is_mobile_bill", "carrier", "billing_period", "total_amount",
                 "amounts_include_vat", "lines", "confidence", "notes"],
    "additionalProperties": False,
}

PROMPT = """These pages are an Israeli mobile phone bill (חשבונית / חשבון סלולר). Extract the facts
needed to compare the plan with other carriers' plans. Transcribe what is printed - do not guess,
complete or fill anything from general knowledge about a carrier's plans. Today is {today}.

PRIVACY: do not copy any personal detail - names, ID numbers (ת.ז.), addresses, phone numbers,
customer / account / invoice numbers, bank or card numbers. There is no field for them; never put
one into another field (plan_name, addons, notes).

- is_mobile_bill: false when this is not a mobile (cellular) bill - for example a home internet,
  TV or electricity bill, a receipt or an unrelated picture. A combined bill with a cellular part
  counts: extract the cellular part only.
- carrier: who issued the bill: partner (פרטנר), pelephone (פלאפון), hotmobile (הוט מובייל / HOT
  mobile), cellcom (סלקום), mobile019 (019 מובייל), xphone (XPhone), wecom (We-Com / וי-קום),
  neptucom (נפטוקום), golan (גולן טלקום), rami_levy (רמי לוי תקשורת); other = another company;
  unknown = not visible.
- billing_period: the month the bill is for, as YYYY-MM. Empty when not shown.
- total_amount: the total to pay for this bill, in shekels, as printed.
- amounts_include_vat: true when the line charges already include VAT (מע"מ); false when the bill
  lists charges before VAT (לפני מע"מ) and adds VAT at the end.
- lines: one entry per subscriber line (מנוי / קו) with a mobile plan, in the order printed. A line
  is identified on the bill by its phone number - do NOT copy the number. For each line:
  - plan_name: the plan / package name as written.
  - monthly_price: the recurring monthly charge for the plan itself, in shekels, AFTER recurring
    discounts - the amount that repeats every month for the plan. Leave out one-time charges,
    device installments, roaming, add-on services and usage beyond the package.
  - list_price: the plan price before a recurring discount (הנחה / זיכוי), when the bill shows one.
    null when there is no discount.
  - discount_end: when that discount ends, as YYYY-MM, when it is written ("הנחה עד 03/2027";
    "נותרו 5 חודשים" counted from the billing period). Empty otherwise.
  - data_allowance_gb: the monthly data allowance of the plan in GB (MB / 1024). null when not
    printed. data_unlimited: true when the plan is unlimited data (ללא הגבלה).
  - data_used_gb: data used in Israel in this period, in GB. null when not printed.
  - minutes_used: domestic call minutes used in this period. null when not printed.
  - line_type: data_only for a data SIM / tablet / modem (גלישה בלבד), kosher for a kosher line
    (כשר), otherwise phone.
  - is_5g: true when the plan name or the bill says 5G / דור 5.
  - roaming_charges: charges in this period for use abroad (חו"ל / נדידה), in shekels. null if none.
  - addons: recurring value-added services charged on this line (for example Norton, הגנת סייבר,
    שיר בהמתנה, תא קולי, eSIM לשעון, ביטוח מכשיר, תוכן), each with its monthly charge.
  - device_installment: the monthly installment for a device (תשלום עבור מכשיר), in shekels. null if none.
  - device_installments_left: how many device installments remain, when printed.
- confidence: high when the bill is clearly readable; medium when part of it is cut off or small;
  low when most of it cannot be read.
- notes: one short sentence about anything that limits the reading (a missing page, blur, a cut
  edge). Empty when nothing does. Never a personal detail.

A number that is not printed stays null."""


class BillScanError(Exception):
    """read_bill failure: `code` is one of failed | declined | unreadable."""

    def __init__(self, code, detail=""):
        super().__init__(detail or code)
        self.code = code


# ── text / number hygiene ────────────────────────────────────────────────

_DIGIT_RUN = re.compile(r"(?:\+?\d[\s\-./]?){7,}\d")
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")


def scrub_text(value, limit=80):
    """A text field from the model or the browser, with anything that could be a
    phone / ID / account number (7+ digits in a row, separators allowed) or an
    e-mail removed. Plan names never carry such runs ("5G 1000GB" has 4)."""
    if not isinstance(value, str):
        return ""
    s = _EMAIL.sub("", _DIGIT_RUN.sub("", value))
    s = re.sub(r"\s{2,}", " ", s).strip(" -·|,")
    return s[:limit]


def _num(value, lo=0.0, hi=None):
    """float from a number or a printed amount ('₪49.90', '1,000'); None when it
    is missing, unparseable or outside [lo, hi]."""
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, str):
        m = re.search(r"-?\d[\d,]*(?:\.\d+)?", value.replace("₪", ""))
        if not m:
            return None
        value = m.group(0).replace(",", "")
    try:
        f = float(value)
    except (TypeError, ValueError):
        return None
    if math.isnan(f) or f < lo or (hi is not None and f > hi):
        return None
    return round(f, 2)


def _month(value):
    """'YYYY-MM' from YYYY-MM, YYYY-MM-DD, MM/YYYY or MM/YY; None otherwise."""
    if not isinstance(value, str):
        return None
    s = value.strip()
    m = re.fullmatch(r"(20\d\d)-(\d{1,2})(?:-\d{1,2})?", s)
    if m:
        y, mo = int(m.group(1)), int(m.group(2))
    else:
        m = re.fullmatch(r"(\d{1,2})[/.](\d{2}|\d{4})", s)
        if not m:
            return None
        mo, y = int(m.group(1)), int(m.group(2))
        if y < 100:
            y += 2000
    if not 1 <= mo <= 12 or not 2020 <= y <= 2040:
        return None
    return f"{y:04d}-{mo:02d}"


# ── normalization (model output and browser edits go through the same path) ─

def normalize_bill(raw, vat_rate=None):
    """A clean bill dict from the model's reading or from the browser's edited
    copy. `vat_rate` is applied only to a raw model reading whose
    `amounts_include_vat` is false; a browser copy is already in final shekels.
    Unknown values become None, never a guess."""
    raw = raw if isinstance(raw, dict) else {}
    vat = 1.0
    if vat_rate is not None and raw.get("amounts_include_vat") is False:
        vat = 1.0 + float(vat_rate)

    def money(v, hi):
        n = _num(v, 0, hi)
        return None if n is None else round(n * vat, 2)

    carrier = raw.get("carrier") if raw.get("carrier") in CARRIERS else None
    lines = []
    for ln in (raw.get("lines") or [])[:MAX_LINES]:
        if not isinstance(ln, dict):
            continue
        price = money(ln.get("monthly_price"), 1000)
        list_price = money(ln.get("list_price"), 1000)
        if list_price is not None and (price is None or list_price <= price):
            list_price = None
        unlimited = bool(ln.get("data_unlimited"))
        allowance = _num(ln.get("data_allowance_gb"), 0, 100000)
        if allowance is not None and allowance >= 9999:
            unlimited, allowance = True, None
        if unlimited:
            allowance = None
        left = _num(ln.get("device_installments_left"), 0, 72)
        addons = []
        for a in (ln.get("addons") or [])[:10]:
            if isinstance(a, dict) and scrub_text(a.get("name"), 60):
                addons.append({"name": scrub_text(a.get("name"), 60),
                               "monthly_price": money(a.get("monthly_price"), 500)})
        lines.append({
            "plan_name": scrub_text(ln.get("plan_name"), 80),
            "monthly_price": price,
            "list_price": list_price,
            "discount_end": _month(ln.get("discount_end")) if list_price is not None else None,
            "data_allowance_gb": allowance,
            "data_unlimited": unlimited,
            "data_used_gb": _num(ln.get("data_used_gb"), 0, 100000),
            "minutes_used": _num(ln.get("minutes_used"), 0, 100000),
            "line_type": ln.get("line_type") if ln.get("line_type") in LINE_TYPES else "phone",
            "is_5g": bool(ln.get("is_5g")),
            "roaming_charges": money(ln.get("roaming_charges"), 20000),
            "addons": addons,
            "device_installment": money(ln.get("device_installment"), 3000),
            "device_installments_left": int(left) if left is not None else None,
        })
    return {
        "carrier": carrier,
        "carrier_other": raw.get("carrier") == "other",
        "billing_period": _month(raw.get("billing_period") or "") or None,
        "total_amount": _num(raw.get("total_amount"), 0, 20000),
        "lines": lines,
        "confidence": raw.get("confidence") if raw.get("confidence") in ("high", "medium", "low") else None,
        "notes": scrub_text(raw.get("notes"), 200),
    }


# ── the API call ─────────────────────────────────────────────────────────

def read_bill(files, api_key, model=DEFAULT_MODEL, effort="medium", record=None,
              timeout=150, today=None):
    """One vision call over `files` = [{'type': mime, 'data': base64}] (images
    and/or one PDF). Returns the model's raw reading (a dict matching SCHEMA);
    raises BillScanError. `record(model, response_json)` logs usage."""
    content = []
    for f in files:
        if f["type"] == "application/pdf":
            content.append({"type": "document",
                            "source": {"type": "base64", "media_type": "application/pdf", "data": f["data"]}})
        else:
            content.append({"type": "image",
                            "source": {"type": "base64", "media_type": f["type"], "data": f["data"]}})
    content.append({"type": "text", "text": PROMPT.format(today=(today or date.today()).isoformat())})
    body = {
        "model": model,
        "max_tokens": 12000,
        "output_config": {"effort": effort, "format": {"type": "json_schema", "schema": SCHEMA}},
        "messages": [{"role": "user", "content": content}],
    }
    headers = {"x-api-key": api_key, "anthropic-version": "2023-06-01", "content-type": "application/json"}
    if model in FALLBACK_MODELS:
        # A declined page is re-run on the API's default fallback inside the same call.
        body["fallbacks"] = "default"
        headers["anthropic-beta"] = "server-side-fallback-2026-07-01"
    try:
        resp = requests.post(API_URL, timeout=timeout, json=body, headers=headers)
    except requests.RequestException as exc:
        logger.warning("bill scan: request failed: %s", exc)
        raise BillScanError("failed", str(exc))
    if resp.status_code != 200:
        # resp.text never echoes the uploaded file back, only the API's error object.
        logger.warning("bill scan: HTTP %s: %s", resp.status_code, resp.text[:300])
        raise BillScanError("failed", f"HTTP {resp.status_code}")
    data = resp.json()
    if record:
        try:
            record(model, data)
        except Exception as exc:  # usage logging must never fail a scan
            logger.warning("bill scan: usage log failed: %s", exc)
    stop = data.get("stop_reason")
    if stop == "refusal":
        raise BillScanError("declined", "refusal")
    if stop != "end_turn":
        logger.warning("bill scan: stopped with %s", stop)
        raise BillScanError("failed", f"stop_reason {stop}")
    text = next((b.get("text") for b in data.get("content", []) if b.get("type") == "text"), None)
    try:
        out = json.loads(text)
    except (TypeError, ValueError):
        raise BillScanError("failed", "unparseable answer")
    if not isinstance(out, dict):
        raise BillScanError("failed", "not an object")
    return out


# ── recommendation ───────────────────────────────────────────────────────

_RE_LINES_N = re.compile(r"(\d+)\s*(?:קווים|מנויים)")
_RE_LINES_PAIR = re.compile(r"זוג\s*קווים|שני\s*קווים")


def required_lines(plan):
    """How many lines a conditional (multi-line) price needs, or None when the
    feed's text does not say."""
    hay = " ".join([plan.get("plan_name") or "", " ".join(plan.get("extras") or []), plan.get("info") or ""])
    m = _RE_LINES_N.search(hay)
    if m and 2 <= int(m.group(1)) <= 10:
        return int(m.group(1))
    if _RE_LINES_PAIR.search(hay):
        return 2
    return None


def first_year_cost(plan):
    """12 months of a plan with its promo months at the promo price."""
    price = plan.get("price")
    if price is None:
        return None
    pp, pm = plan.get("promo_price"), plan.get("promo_months")
    if pp is not None and pm:
        pm = min(int(pm), 12)
        return round(pp * pm + price * (12 - pm), 2)
    return round(price * 12, 2)


def months_left(end_month, today):
    """Discounted months still ahead, counting this month and the end month."""
    if not end_month:
        return None
    y, m = (int(x) for x in end_month.split("-"))
    return max(0, min(12, (y * 12 + m) - (today.year * 12 + today.month) + 1))


def line_year_cost(ln, today):
    """What the line costs over the next 12 months on its current plan."""
    price = ln.get("monthly_price")
    if price is None:
        return None
    lp, dm = ln.get("list_price"), months_left(ln.get("discount_end"), today)
    if lp is not None and dm is not None:
        return round(price * dm + lp * (12 - dm), 2)
    return round(price * 12, 2)


def line_need(ln):
    """(GB the line needs, basis). Usage gets headroom - one bill is one month -
    but never more than the allowance the line already has."""
    if ln.get("line_type") == "kosher":
        return 0.0, "kosher"
    used, allow = ln.get("data_used_gb"), ln.get("data_allowance_gb")
    if used is not None:
        need = max(used * 1.5, used + 3.0, 1.0)
        if allow is not None:
            need = min(need, max(allow, used))
        return float(math.ceil(need)), "usage"
    if allow is not None:
        return float(allow), "allowance"
    if ln.get("data_unlimited"):
        return float(UNLIMITED_GUESS_GB), "unlimited_guess"
    return float(DEFAULT_NEED_GB), "default"


def _data(p):
    if p.get("voice_only"):
        return 0.0
    if p.get("unlimited") or p.get("data_gb") is None:
        return INF
    return float(p.get("data_gb") or 0)


def _minutes(p):
    try:
        return int(str(p.get("minutes")).replace(",", "").strip())
    except (TypeError, ValueError):
        return None


def _hosts(carrier, host_map):
    h = host_map.get(carrier) if carrier else None
    if not h:
        return frozenset()
    return frozenset((h,) if isinstance(h, str) else h)


def _eligible(p, ln, household_lines):
    """Can plan `p` serve line `ln`? A multi-line (conditional) price needs
    `household_lines` lines moving onto it together, so a one-line verdict
    passes household_lines=1 and never sees it; only the all-at-one-carrier
    view (_carrier_total) checks how many lines really take it."""
    if p.get("price") is None:
        return False
    f = p.get("facets") or {}
    if ln["line_type"] == "kosher":
        return bool(f.get("kosher"))
    if p.get("voice_only") or f.get("kosher"):
        return False
    if ln["line_type"] != "data_only" and f.get("data_only"):
        return False
    if p.get("price_conditional"):
        n = required_lines(p)
        if not n or household_lines < n:
            return False
    used_min = ln.get("minutes_used")
    if used_min and ln["line_type"] != "data_only":
        cap = _minutes(p)
        if cap is not None and cap < used_min * 1.2:
            return False
    return True


def _option(p, year_now, cur_hosts, host_map):
    annual = first_year_cost(p)
    hosts = _hosts(p["carrier"], host_map)
    return {
        "id": p.get("id") or f"{p['carrier']}|{p['plan_name']}",
        "carrier": p["carrier"],
        "plan_name": p["plan_name"],
        "price": p["price"],
        "promo_price": p.get("promo_price"),
        "promo_months": p.get("promo_months"),
        "annual": annual,
        "monthly_avg": round(annual / 12, 2),
        "saving_annual": round(year_now - annual, 2) if year_now is not None else None,
        "data_gb": None if p.get("unlimited") else p.get("data_gb"),
        "unlimited": bool(p.get("unlimited")),
        "minutes": p.get("minutes"),
        "five_g": bool((p.get("facets") or {}).get("five_g")),
        "roaming": bool((p.get("facets") or {}).get("roaming")),
        "conditional_lines": required_lines(p) if p.get("price_conditional") else None,
        "networks": sorted(hosts),
        "same_network": bool(cur_hosts and hosts and (cur_hosts & hosts)),
        "terms_url": p.get("terms_url"),
    }


def _sort_key(p):
    d = _data(p)
    return (first_year_cost(p), -(d if d != INF else 1e9))


def _worth(saving, year_now):
    return saving is not None and saving >= max(MIN_SAVING_YEAR, MIN_SAVING_SHARE * (year_now or 0))


def recommend_line(ln, idx, carrier, plans, host_map, today):
    """One line on its own. Multi-line prices are left out on purpose: moving
    just this line cannot meet "N lines" (the 50/10/10 bill was told to move
    the 50 ₪ line to a 25 ₪-a-line-for-3 price and save 300 ₪, while moving all
    three would have cost 60 ₪ more). Those prices live in the household view."""
    year_now = line_year_cost(ln, today)
    need, basis = line_need(ln)
    cur_hosts = _hosts(carrier, host_map)
    out = {"index": idx, "plan_name": ln.get("plan_name") or "", "current_monthly": ln.get("monthly_price"),
           "current_annual": year_now, "need_gb": need, "need_basis": basis,
           "options": {}, "alternatives": [], "recommended": None, "reason": None, "verdict": "unknown"}
    if year_now is None:
        out["verdict"] = "missing_price"
        return out

    eligible = sorted((p for p in plans if _eligible(p, ln, 1)), key=_sort_key)
    covering = [p for p in eligible if _data(p) >= need]
    floor = INF if ln.get("data_unlimited") else (ln.get("data_allowance_gb") or need)
    if ln["line_type"] == "kosher":
        floor = 0.0
    same_terms = [p for p in eligible if _data(p) >= floor and (not ln.get("is_5g")
                  or (p.get("facets") or {}).get("five_g"))]

    def opt(p):
        return _option(p, year_now, cur_hosts, host_map) if p else None

    others = [p for p in covering if p["carrier"] != carrier]
    cheapest = opt(others[0] if others else None)
    same_net = opt(next((p for p in others if cur_hosts and (_hosts(p["carrier"], host_map) & cur_hosts)), None))
    terms = opt(next((p for p in same_terms if p["carrier"] != carrier), None))
    own = opt(next((p for p in covering if p["carrier"] == carrier), None)) if carrier else None
    out["options"] = {"cheapest": cheapest, "same_network": same_net, "same_terms": terms, "same_carrier": own}

    # "Possible": the cheapest covering plan of each other carrier that beats today.
    seen = set()
    for p in others:
        if p["carrier"] in seen:
            continue
        o = opt(p)
        if o["saving_annual"] is not None and o["saving_annual"] > 0:
            seen.add(p["carrier"])
            out["alternatives"].append(o)
        if len(out["alternatives"]) >= 6:
            break

    rec, reason = None, None
    if same_net and _worth(same_net["saving_annual"], year_now) and (
            not cheapest or same_net["annual"] <= cheapest["annual"] + RECOMMEND_SLACK):
        rec, reason = same_net, "same_network"
    elif cheapest and _worth(cheapest["saving_annual"], year_now):
        rec, reason = cheapest, ("same_network" if cheapest["same_network"] else "cheapest")
    elif own and _worth(own["saving_annual"], year_now) and own["plan_name"] != ln.get("plan_name"):
        rec, reason = own, "same_carrier"
    out["recommended"], out["reason"] = rec, reason
    if rec is None:
        out["verdict"] = "stay" if covering else "no_match"
    else:
        out["verdict"] = "change_plan" if rec["carrier"] == carrier else "switch"
    return out


def _carrier_total(c, lines, plans, today, cur_hosts, host_map):
    """Cheapest way to put EVERY line at carrier `c`: (annual total, picks), or
    None when some line has no plan there. A multi-line price counts only when
    at least its required number of lines take that same plan; the other lines
    keep their own cheapest single-line plan."""
    needs = [line_need(ln)[0] for ln in lines]
    base = []
    for ln, need in zip(lines, needs):
        cand = sorted((p for p in plans if p["carrier"] == c and not p.get("price_conditional")
                       and _eligible(p, ln, 1) and _data(p) >= need), key=_sort_key)
        base.append(cand[0] if cand else None)
    best = None
    if all(base):
        best = (sum(first_year_cost(p) for p in base), list(base))
    for p in plans:
        if p["carrier"] != c or not p.get("price_conditional"):
            continue
        req = required_lines(p)
        if not req or req > len(lines):
            continue
        cost = first_year_cost(p)
        fits = [i for i, (ln, need) in enumerate(zip(lines, needs))
                if _eligible(p, ln, len(lines)) and _data(p) >= need]
        if len(fits) < req or any(base[i] is None for i in range(len(lines)) if i not in fits):
            continue
        # Lines with no single-line plan must take it; then the ones it saves most.
        gain = sorted(fits, key=lambda i: -(INF if base[i] is None else first_year_cost(base[i]) - cost))
        chosen = set(gain[:req]) | {i for i in gain[req:]
                                    if base[i] is None or first_year_cost(base[i]) > cost}
        assign = [p if i in chosen else base[i] for i in range(len(lines))]
        total = sum(first_year_cost(x) for x in assign)
        if best is None or total < best[0]:
            best = (total, assign)
    if best is None:
        return None
    picks = [_option(p, line_year_cost(ln, today), cur_hosts, host_map) for ln, p in zip(lines, best[1])]
    return round(best[0], 2), picks


def _household(bill, plans, host_map, lines_out, today):
    priced = [(ln, lo) for ln, lo in zip(bill["lines"], lines_out) if lo["current_annual"] is not None]
    n = len(bill["lines"])
    if not priced:
        return None
    verdicts = {lo["verdict"] for _, lo in priced}
    verdict = ("switch" if "switch" in verdicts else "change_plan" if "change_plan" in verdicts
               else "stay")
    missing = n - len(priced)
    if missing:
        # A whole-bill total or saving with a line left out would be wrong (and
        # a multi-line price cannot be weighed without every line's price): the
        # per-line answers stand, the household numbers are withheld.
        return {"lines": n, "missing_price_lines": missing, "partial": True,
                "current_annual": None, "current_monthly": None, "best_annual": None,
                "saving_annual": None, "best_single": None, "verdict": verdict}
    cur_total = round(sum(lo["current_annual"] for _, lo in priced), 2)
    mixed = 0.0
    for _, lo in priced:
        mixed += lo["recommended"]["annual"] if lo["recommended"] else lo["current_annual"]
    mixed = round(mixed, 2)
    best_single = None
    cur_hosts = _hosts(bill.get("carrier"), host_map)
    if n >= 2:
        lines = [ln for ln, _ in priced]
        for c in CARRIERS:
            if c == bill.get("carrier"):
                continue
            got = _carrier_total(c, lines, plans, today, cur_hosts, host_map)
            if got and (best_single is None or got[0] < best_single["annual"]):
                best_single = {"carrier": c, "annual": got[0],
                               "saving_annual": round(cur_total - got[0], 2), "picks": got[1],
                               "same_network": bool(cur_hosts & _hosts(c, host_map))}
        if best_single and not _worth(best_single["saving_annual"], cur_total):
            best_single = None
    return {"lines": n, "missing_price_lines": 0, "partial": False,
            "current_annual": cur_total, "current_monthly": round(cur_total / 12, 2),
            "best_annual": mixed, "saving_annual": round(cur_total - mixed, 2),
            "best_single": best_single, "verdict": verdict}


def _insights(bill, lines_out, today):
    out = []
    for ln, lo in zip(bill["lines"], lines_out):
        i = lo["index"]
        dm = months_left(ln.get("discount_end"), today)
        if ln.get("list_price") is not None and dm is not None and dm < 12:
            out.append({"kind": "discount_ends", "line": i, "end": ln["discount_end"],
                        "price": ln["monthly_price"], "list_price": ln["list_price"]})
        elif ln.get("list_price") is not None and dm is None:
            out.append({"kind": "discount_unknown_end", "line": i,
                        "price": ln["monthly_price"], "list_price": ln["list_price"]})
        if ln.get("device_installment"):
            out.append({"kind": "device", "line": i, "monthly": ln["device_installment"],
                        "left": ln.get("device_installments_left")})
        used, allow = ln.get("data_used_gb"), ln.get("data_allowance_gb")
        if used is not None and allow and allow >= 100 and used < 0.1 * allow:
            out.append({"kind": "oversized", "line": i, "used": used, "allowance": allow})
        if lo["need_basis"] in ("default", "unlimited_guess"):
            out.append({"kind": "usage_unknown", "line": i})
    roaming = round(sum(ln.get("roaming_charges") or 0 for ln in bill["lines"]), 2)
    if roaming > 0:
        out.append({"kind": "roaming", "amount": roaming})
    addons = [a for ln in bill["lines"] for a in ln.get("addons") or []]
    if addons:
        out.append({"kind": "addons", "monthly": round(sum(a.get("monthly_price") or 0 for a in addons), 2),
                    "names": [a["name"] for a in addons][:6]})
    return out


def recommend(bill, plans, host_map, today=None, updated_at=None):
    """The whole answer for a normalized bill. `plans` = the /api/mobile/compare
    feed's plans; `host_map` = carrier -> host network(s)."""
    today = today or date.today()
    lines_out = [recommend_line(ln, i, bill.get("carrier"), plans, host_map, today)
                 for i, ln in enumerate(bill.get("lines") or [])]
    return {
        "household": _household(bill, plans, host_map, lines_out, today),
        "lines": lines_out,
        "insights": _insights(bill, lines_out, today),
        "current_networks": sorted(_hosts(bill.get("carrier"), host_map)),
        "thresholds": {"min_saving_year": MIN_SAVING_YEAR, "min_saving_share": MIN_SAVING_SHARE},
        "prices_updated_at": updated_at,
    }
