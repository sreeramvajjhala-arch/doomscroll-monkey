import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from datetime import date, datetime, timedelta

from PySide6.QtWidgets import QApplication

from doomscroll_monkey.app import DoomscrollMonkeyApp
from doomscroll_monkey.core.models import Mood
from doomscroll_monkey.core.reports import ReportService
from doomscroll_monkey.core.storage import Storage
from doomscroll_monkey.core.tracker import ForegroundSnapshot


class StubProbe:
    def __init__(self, snap: ForegroundSnapshot) -> None:
        self.snap = snap

    def sample(self, include_window_title: bool, idle_threshold_seconds: int | None = None) -> ForegroundSnapshot:
        return self.snap


def test_end_to_end_tracking_focus_mood_and_reports(tmp_path):
    _ = QApplication.instance() or QApplication([])
    probe = StubProbe(ForegroundSnapshot("Code.exe", None, 1.0))
    app = DoomscrollMonkeyApp(db_path=tmp_path / "e2e.db", probe=probe, start_timers=False)
    t0 = datetime(2026, 12, 9, 15, 0, 0)

    # Simulate 20 contiguous 3-second polls = 60 seconds of active coding
    for step in range(20):
        app.step_tracker(now=t0 + timedelta(seconds=step * 3))

    app.focus.start(1, 0, now=t0)
    app.refresh_mood(now=t0 + timedelta(seconds=60))
    assert app.current_mood.mood == Mood.FOCUSED

    app.step_focus(elapsed_seconds=60, now=t0 + timedelta(seconds=60))
    app.shutdown()

    verify_store = Storage(tmp_path / "e2e.db")
    report = ReportService(verify_store).daily_report(date(2026, 12, 9))
    assert report.total_active_seconds == 60
    assert report.focus.completed_count == 1
    verify_store.close()
