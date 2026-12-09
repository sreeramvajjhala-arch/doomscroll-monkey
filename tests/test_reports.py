from datetime import date, datetime, timedelta

from doomscroll_dragon.core.models import ActivitySpan, Category, FocusSession, FocusStatus
from doomscroll_dragon.core.reports import ReportService
from doomscroll_dragon.core.storage import Storage


def test_empty_day_and_week_return_honest_zeros(tmp_path):
    store = Storage(tmp_path / "r.db")
    svc = ReportService(store)
    daily = svc.daily_report(date(2026, 12, 9))
    assert daily.total_active_seconds == 0
    assert daily.top_apps == []
    assert daily.focus.completed_count == 0
    weekly = svc.weekly_report(date(2026, 12, 9))
    assert len(weekly.daily_trend) == 7
    assert all(pt.total_active_seconds == 0 for pt in weekly.daily_trend)
    store.close()


def test_reports_exclude_idle_and_never_double_count_focus(tmp_path):
    store = Storage(tmp_path / "r.db")
    t0 = datetime(2026, 12, 9, 10, 0)
    store.upsert_activity_span(ActivitySpan(t0, t0 + timedelta(minutes=30), "Code.exe", Category.WORK))
    store.upsert_activity_span(
        ActivitySpan(t0 + timedelta(minutes=30), t0 + timedelta(minutes=45), "Idle", Category.IDLE)
    )
    store.record_focus_session(
        FocusSession(t0, t0 + timedelta(minutes=25), 1500, 1500, "focus", FocusStatus.COMPLETED)
    )
    store.record_focus_session(
        FocusSession(
            t0 + timedelta(hours=1),
            t0 + timedelta(hours=1, minutes=10),
            1500,
            600,
            "focus",
            FocusStatus.INTERRUPTED,
        )
    )

    daily = ReportService(store).daily_report(date(2026, 12, 9))
    assert daily.total_active_seconds == 1800
    assert daily.focus.completed_count == 1
    assert daily.focus.interrupted_count == 1
    assert daily.focus.longest_uninterrupted_seconds == 1500
    store.close()


def test_midnight_crossing_span_clipped_to_day_boundaries(tmp_path):
    store = Storage(tmp_path / "r.db")
    start = datetime(2026, 12, 8, 23, 50, 0)
    end = datetime(2026, 12, 9, 0, 15, 0)
    store.upsert_activity_span(ActivitySpan(start, end, "Code.exe", Category.WORK))

    svc = ReportService(store)
    day1 = svc.daily_report(date(2026, 12, 8))
    day2 = svc.daily_report(date(2026, 12, 9))
    assert day1.total_active_seconds == 600
    assert day2.total_active_seconds == 900
    store.close()
