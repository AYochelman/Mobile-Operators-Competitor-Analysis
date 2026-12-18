"""Rename / promo classification in change_detector and the price-revert note
in db (cases taken from the real change log, 2026-07..12)."""
from datetime import datetime, timedelta

import pytest

from change_detector import detect_changes, name_similarity
from db import init_db, save_changes, get_changes, get_recent_changes_summary


def P(name, price, gb, minutes=None, carrier="wecom", **kw):
    return {"carrier": carrier, "plan_name": name, "price": price,
            "data_gb": gb, "minutes": minutes, "extras": [], **kw}


KEEP = P("anchor", 99, 7, 7)   # keeps the carrier present so removals fire


def types(changes):
    return sorted(c["change_type"] for c in changes)


def test_rename_same_price_becomes_one_details_change():
    old = [KEEP, P("wecomBasic", 32.9, 300, 3000)]
    new = [KEEP, P("חבילה בסיסית", 32.9, 300, 3000)]
    ch = detect_changes(old, new)
    assert types(ch) == ["details_change"]
    c = ch[0]
    assert c["plan_name"] == "חבילה בסיסית"
    assert c["renamed_from"] == "wecomBasic"
    assert "wecomBasic" in c["old_val"] and "wecomBasic" in c["note"]


def test_price_in_name_change_becomes_price_change():
    old = [KEEP, P("חו״ל כלול 5G", 59.9, 10000, 5000)]
    new = [KEEP, P('חו"ל כלול', 49.9, 10000, 5000)]
    ch = detect_changes(old, new)
    assert types(ch) == ["price_change"]
    assert (ch[0]["old_val"], ch[0]["new_val"]) == (59.9, 49.9)
    assert ch[0]["plan_name"] == 'חו"ל כלול'
    assert "חו״ל כלול 5G" in ch[0]["note"]


def test_typo_fix_is_a_rename():
    old = [KEEP, P("זוג קוים ב 40 ₪", 25.9, 200, 4000, carrier="rami_levy")]
    new = [KEEP, P("זוג קווים ב 40 ₪", 25.9, 200, 4000, carrier="rami_levy")]
    old[0] = dict(KEEP, carrier="rami_levy")
    new[0] = dict(KEEP, carrier="rami_levy")
    assert types(detect_changes(old, new)) == ["details_change"]


def test_dissimilar_names_pair_only_when_price_and_allowance_are_unique():
    old = [KEEP, P("מדברים כדורגל", 249, 20, None, days=30)]
    new = [KEEP, P("Summer Fly - 20GB", 249, 20, None, days=30)]
    ch = detect_changes(old, new)
    assert types(ch) == ["details_change"]
    assert ch[0]["note"].startswith("מחליף את")


def test_ambiguous_same_price_is_left_as_launch_and_removal():
    old = [KEEP, P("Alpha", 39.9, 100, 1000), P("Beta", 39.9, 100, 1000)]
    new = [KEEP, P("Gamma", 39.9, 100, 1000)]
    assert types(detect_changes(old, new)) == ["new_plan", "removed_plan", "removed_plan"]


def test_different_allowance_is_never_paired():
    old = [KEEP, P("זוג קוים ב 50 ₪", 30, 250, 2500)]
    new = [KEEP, P("זוג קוים ב 40 ₪", 25.9, 200, 4000)]
    assert types(detect_changes(old, new)) == ["new_plan", "removed_plan"]


def test_dissimilar_name_with_new_price_is_not_paired():
    old = [KEEP, P("Old Thing", 30, 250, 2500)]
    new = [KEEP, P("Totally Different", 25, 250, 2500)]
    assert types(detect_changes(old, new)) == ["new_plan", "removed_plan"]


def test_launch_next_to_live_plan_gets_alongside_note():
    old = [KEEP, P("גולן 550GB – חו\"ל כלול", 129, 550, 5000, carrier="golan")]
    new = [KEEP, P("גולן 550GB – חו\"ל כלול", 129, 550, 5000, carrier="golan"),
           P("גולן 550GB", 45, 550, 5000, carrier="golan")]
    ch = detect_changes(old, new)
    assert types(ch) == ["new_plan"]
    assert ch[0]["alongside"] == "גולן 550GB – חו\"ל כלול"
    assert "129" in ch[0]["note"]


def test_classify_false_keeps_raw_pairs():
    old = [KEEP, P("wecomBasic", 32.9, 300, 3000)]
    new = [KEEP, P("חבילה בסיסית", 32.9, 300, 3000)]
    assert types(detect_changes(old, new, classify=False)) == ["new_plan", "removed_plan"]


def test_global_per_group_mode_is_not_classified():
    old = [KEEP, P("wecomBasic", 32.9, 300, 3000)]
    new = [KEEP, P("חבילה בסיסית", 32.9, 300, 3000)]
    assert types(detect_changes(old, new, per_group_extras=True)) == ["new_plan", "removed_plan"]


def test_plans_without_allowance_are_not_paired():
    old = [KEEP, P("MAX Kosher", 16.9, None, None)]
    new = [KEEP, P("Kosher MAX", 16.9, None, None)]
    assert types(detect_changes(old, new)) == ["new_plan", "removed_plan"]


def test_promo_fields_change_is_a_details_change():
    old = [P("גולן 750GB", 49, 750, 5000, carrier="golan", promo_price=39, promo_months=3)]
    new = [P("גולן 750GB", 49, 750, 5000, carrier="golan", promo_price=39, promo_months=2)]
    ch = detect_changes(old, new)
    assert types(ch) == ["details_change"]
    assert "חודשי מבצע" in ch[0]["new_val"]


def test_name_similarity_ignores_price_years_and_generic_words():
    assert name_similarity("זוג קוים ב 50 ₪", "זוג קווים ב 40 ₪") == 1.0
    assert name_similarity("5G Max VIP All NEW", "חבילת 5G MAX") >= 0.6
    assert name_similarity("Old Thing", "Totally Different") < 0.6


# ── DB: note column + price revert ──────────────────────────────────────────

@pytest.fixture
def tmp_db(tmp_path):
    path = str(tmp_path / "t.db")
    init_db(db_path=path)
    return path


def test_note_is_persisted_and_read_back(tmp_db):
    save_changes([{"carrier": "wecom", "plan_name": "x", "change_type": "details_change",
                   "old_val": "שם: a", "new_val": "שם: x", "note": "שינוי שם (היה: a)"}],
                 db_path=tmp_db)
    assert get_changes(db_path=tmp_db)[0]["note"] == "שינוי שם (היה: a)"
    assert get_recent_changes_summary(db_path=tmp_db)["domestic"][0]["note"] == "שינוי שם (היה: a)"


def test_price_that_returns_is_annotated(tmp_db):
    two_weeks = (datetime.now() - timedelta(days=14)).isoformat()
    save_changes([{"carrier": "hotmobile", "plan_name": "ULTRA", "change_type": "price_change",
                   "old_val": 69.9, "new_val": 79.9, "changed_at": two_weeks}], db_path=tmp_db)
    back = {"carrier": "hotmobile", "plan_name": "ULTRA", "change_type": "price_change",
            "old_val": 79.9, "new_val": 69.9}
    save_changes([back], db_path=tmp_db)
    assert "14" in back["note"] and "79.9" in back["note"]
    assert get_changes(db_path=tmp_db)[0]["note"] == back["note"]


def test_price_that_moves_on_is_not_annotated(tmp_db):
    save_changes([{"carrier": "hotmobile", "plan_name": "ULTRA", "change_type": "price_change",
                   "old_val": 69.9, "new_val": 79.9,
                   "changed_at": (datetime.now() - timedelta(days=3)).isoformat()}], db_path=tmp_db)
    nxt = {"carrier": "hotmobile", "plan_name": "ULTRA", "change_type": "price_change",
           "old_val": 79.9, "new_val": 74.9}
    save_changes([nxt], db_path=tmp_db)
    assert "note" not in nxt


# ── notifier ────────────────────────────────────────────────────────────────

def test_telegram_message_shows_note():
    from notifier import format_message
    msg = format_message([{"carrier": "wecom", "plan_name": "חבילה בסיסית",
                           "change_type": "details_change", "old_val": "שם: wecomBasic",
                           "new_val": "שם: חבילה בסיסית", "note": "שינוי שם (היה: wecomBasic)"}])
    assert "↳ שינוי שם (היה: wecomBasic)" in msg


def test_renamed_plan_gets_terms_check(monkeypatch):
    import notifier
    sent = []
    monkeypatch.setattr(notifier, "send_notification", lambda msg, cfg: sent.append(msg) or True)
    n = notifier.alert_missing_terms(
        [{"carrier": "partner", "plan_name": "New Name", "change_type": "price_change",
          "old_val": 64.9, "new_val": 69.9, "renamed_from": "Old Name"}],
        [{"carrier": "partner", "plan_name": "New Name", "price": 69.9, "extras": []}],
        "plans", {})
    assert n == 1


def test_history_changes_return_the_note(tmp_db):
    from db import get_history_changes
    save_changes([{"carrier": "wecom", "plan_name": "x", "change_type": "details_change",
                   "old_val": "שם: a", "new_val": "שם: x", "note": "שינוי שם (היה: a)"}],
                 db_path=tmp_db)
    rows = get_history_changes("wecom", "domestic", db_path=tmp_db)
    assert rows[0]["note"] == "שינוי שם (היה: a)"
    assert get_history_changes("wecom", "content", db_path=tmp_db) == []
