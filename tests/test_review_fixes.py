import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from datetime import date, datetime, timedelta

from PySide6.QtCore import QDate, QEvent, QPointF, Qt
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import QApplication

from doomscroll_monkey.app import DoomscrollMonkeyApp
from doomscroll_monkey.core.classifier import ActivityClassifier
from doomscroll_monkey.core.focus import FocusController
from doomscroll_monkey.core.models import (
    ActivitySpan,
    AppSettings,
    Category,
    FocusPhase,
    FocusStatus,
    Mood,
)
from doomscroll_monkey.core.mood import MoodEngine
from doomscroll_monkey.core.storage import Storage
from doomscroll_monkey.core.tracker import ActivityTracker, ForegroundSnapshot
from doomscroll_monkey.ui.monkey_widget import MonkeyWidget
from doomscroll_monkey.ui.main_window import MainWindow
from doomscroll_monkey.ui.sprite_renderer import SpriteRenderer


class _StubProbe:
    def __init__(self, snap: ForegroundSnapshot) -> None:
        self.snap = snap

    def sample(self, include_window_title: bool, idle_threshold_seconds: int | None = None) -> ForegroundSnapshot:
        return self.snap


def _app():
    return QApplication.instance() or QApplication([])


def test_exclude_friendly_labeled_app_deletes_history_and_stops_tracking(tmp_path):
    store = Storage(tmp_path / "ex.db")
    t0 = datetime(2026, 12, 9, 10, 0)
    # Default rule maps code.exe -> "VS Code"
    store.upsert_activity_span(ActivitySpan(t0, t0 + timedelta(minutes=20), "VS Code", Category.WORK))

    deleted = store.exclude_app("code.exe", delete_history=True)
    assert deleted == 1
    assert store.get_activity_spans(t0 - timedelta(hours=1), t0 + timedelta(hours=1)) == []

    # Also excluding by UI label ("Discord") must block discord.exe in classifier
    store.exclude_app("Discord", delete_history=False)
    clf = ActivityClassifier()
    res = clf.classify("discord.exe", None, store.list_rules(), store.list_excluded_apps(), True)
    assert res.excluded is True
    store.close()


def test_refresh_reports_tab_preserves_weekly_mode_and_selected_date(tmp_path):
    _app()
    app = DoomscrollMonkeyApp(
        db_path=tmp_path / "wk.db",
        probe=_StubProbe(ForegroundSnapshot("Code.exe", None, 1.0)),
        start_timers=False,
    )
    app.main_window._switch_report_mode("weekly")
    app.main_window.date_edit.setDate(QDate(2026, 12, 5))
    app._refresh_reports_tab()
    assert app.main_window.weekly_chart.isHidden() is False
    app.shutdown()


def test_monkey_widget_double_click_cancels_single_click_popover():
    _app()
    widget = MonkeyWidget(SpriteRenderer())
    clicked_count = 0
    dbl_count = 0

    def on_click():
        nonlocal clicked_count
        clicked_count += 1

    def on_dbl():
        nonlocal dbl_count
        dbl_count += 1

    widget.clicked.connect(on_click)
    widget.double_clicked.connect(on_dbl)

    pos = QPointF(10, 10)
    press = QMouseEvent(
        QEvent.Type.MouseButtonPress, pos, pos, Qt.MouseButton.LeftButton, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier
    )
    release = QMouseEvent(
        QEvent.Type.MouseButtonRelease, pos, pos, Qt.MouseButton.LeftButton, Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier
    )
    dbl = QMouseEvent(
        QEvent.Type.MouseButtonDblClick, pos, pos, Qt.MouseButton.LeftButton, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier
    )
    widget.mousePressEvent(press)
    widget.mouseReleaseEvent(release)
    # Single click must not have fired synchronously before doubleClickInterval
    assert clicked_count == 0
    widget.mouseDoubleClickEvent(dbl)
    assert dbl_count == 1
    assert clicked_count == 0


def test_starting_focus_mid_session_records_previous_as_interrupted(tmp_path):
    store = Storage(tmp_path / "f2.db")
    ctrl = FocusController(store)
    t0 = datetime(2026, 12, 9, 14, 0, 0)
    ctrl.start(25, 5, now=t0)
    ctrl.tick(300, now=t0 + timedelta(seconds=300))
    ctrl.start(50, 10, now=t0 + timedelta(seconds=305))

    sessions = store.get_focus_sessions(t0 - timedelta(minutes=1), t0 + timedelta(hours=1))
    assert len(sessions) == 1
    assert sessions[0].status == FocusStatus.INTERRUPTED
    assert sessions[0].actual_seconds == 300
    assert ctrl.snapshot().planned_seconds == 3000
    store.close()


def test_settings_preserves_default_focus_and_break_minutes():
    _app()
    win = MainWindow()
    saved = AppSettings(default_focus_minutes=50, default_break_minutes=10)
    win.set_settings(saved)
    assert win.focus_mins_spin.value() == 50
    assert win.break_mins_spin.value() == 10


def test_mood_engine_clips_old_multi_hour_spans_to_rolling_window():
    engine = MoodEngine(min_dwell_seconds=0)
    now = datetime(2026, 12, 9, 15, 0)
    # 3h entertainment ended 70m ago (only 5m inside 75m window), followed by 65m of work
    spans = [
        ActivitySpan(now - timedelta(minutes=250), now - timedelta(minutes=70), "YouTube", Category.ENTERTAINMENT),
        ActivitySpan(now - timedelta(minutes=65), now, "VS Code", Category.WORK),
    ]
    snap = engine.evaluate(now, spans, False, False, False, False)
    assert snap.mood == Mood.FOCUSED


def test_pausing_tracking_while_idle_clears_idle_flag(tmp_path):
    store = Storage(tmp_path / "idle.db")
    probe = _StubProbe(ForegroundSnapshot("Code.exe", None, 400.0))
    tracker = ActivityTracker(store, probe)
    t0 = datetime(2026, 12, 9, 12, 0)
    tracker.poll(t0, AppSettings(idle_threshold_seconds=300, tracking_paused=False))
    assert tracker.is_idle is True

    tracker.poll(t0 + timedelta(seconds=3), AppSettings(idle_threshold_seconds=300, tracking_paused=True))
    assert tracker.is_idle is False
    store.close()


def test_idle_focus_tick_does_not_query_storage(tmp_path, monkeypatch):
    _app()
    app = DoomscrollMonkeyApp(
        db_path=tmp_path / "q.db",
        probe=_StubProbe(ForegroundSnapshot("Code.exe", None, 1.0)),
        start_timers=False,
    )
    calls = 0
    orig = app.storage.get_focus_sessions

    def counted(*args, **kwargs):
        nonlocal calls
        calls += 1
        return orig(*args, **kwargs)

    monkeypatch.setattr(app.storage, "get_focus_sessions", counted)
    assert app.focus.snapshot().phase == FocusPhase.IDLE
    app.step_focus(1)
    assert calls == 0
    app.shutdown()
