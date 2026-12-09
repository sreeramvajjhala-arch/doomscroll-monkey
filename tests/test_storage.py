from datetime import datetime, timedelta

from doomscroll_monkey.core.models import (
    ActivitySpan,
    AppSettings,
    Category,
    FocusSession,
    FocusStatus,
)
from doomscroll_monkey.core.storage import Storage


def test_storage_persists_spans_and_retroactively_reclassifies(tmp_path):
    store = Storage(tmp_path / "test.db")
    t0 = datetime(2026, 12, 9, 10, 0)
    span_id = store.upsert_activity_span(
        ActivitySpan(t0, t0 + timedelta(minutes=15), "YouTube", Category.UNKNOWN)
    )
    assert span_id > 0

    updated = store.reclassify_app_label("YouTube", Category.LEARNING)
    assert updated == 1
    spans = store.get_activity_spans(t0 - timedelta(hours=1), t0 + timedelta(hours=1))
    assert spans[0].category == Category.LEARNING
    store.close()


def test_exclude_app_going_forward_vs_optional_delete(tmp_path):
    store = Storage(tmp_path / "test.db")
    t0 = datetime(2026, 12, 9, 10, 0)
    store.upsert_activity_span(ActivitySpan(t0, t0 + timedelta(minutes=10), "keepass.exe", Category.UNKNOWN))
    store.upsert_activity_span(ActivitySpan(t0, t0 + timedelta(minutes=5), "secret.exe", Category.UNKNOWN))

    deleted_none = store.exclude_app("keepass.exe", delete_history=False)
    assert deleted_none == 0
    assert "keepass.exe" in store.list_excluded_apps()
    assert len(store.get_activity_spans(t0 - timedelta(hours=1), t0 + timedelta(hours=1))) == 2

    deleted_one = store.exclude_app("secret.exe", delete_history=True)
    assert deleted_one == 1
    labels = [s.app_label for s in store.get_activity_spans(t0 - timedelta(hours=1), t0 + timedelta(hours=1))]
    assert "secret.exe" not in labels
    assert "keepass.exe" in labels
    store.close()


def test_focus_sessions_and_settings_roundtrip(tmp_path):
    store = Storage(tmp_path / "test.db")
    t0 = datetime(2026, 12, 9, 11, 0)
    store.record_focus_session(
        FocusSession(t0, t0 + timedelta(minutes=25), 1500, 1500, "focus", FocusStatus.COMPLETED)
    )
    sessions = store.get_focus_sessions(t0 - timedelta(hours=1), t0 + timedelta(hours=1))
    assert len(sessions) == 1
    assert sessions[0].status == FocusStatus.COMPLETED

    s = AppSettings(scale=4, palette="ember", allow_wandering=False)
    store.save_settings(s)
    loaded = store.load_settings()
    assert (loaded.scale, loaded.palette, loaded.allow_wandering) == (4, "ember", False)
    store.close()
