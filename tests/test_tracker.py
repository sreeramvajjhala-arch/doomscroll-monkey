from datetime import datetime, timedelta

from doomscroll_monkey.core.models import AppSettings, Category
from doomscroll_monkey.core.storage import Storage
from doomscroll_monkey.core.tracker import ActivityTracker, ForegroundSnapshot


class FakeProbe:
    def __init__(self, snapshots):
        self._snapshots = list(snapshots)
        self.raise_error = False

    def sample(self, include_window_title: bool, idle_threshold_seconds: int | None = None) -> ForegroundSnapshot:
        if self.raise_error:
            raise PermissionError("AccessDenied")
        return self._snapshots.pop(0)


def test_raw_browser_title_never_persisted_in_span(tmp_path):
    store = Storage(tmp_path / "t.db")
    probe = FakeProbe(
        [
            ForegroundSnapshot("chrome.exe", "My Secret Bank Statement - Google Chrome", 1.0),
            ForegroundSnapshot("chrome.exe", "My Secret Bank Statement - Google Chrome", 2.0),
        ]
    )
    tracker = ActivityTracker(store, probe)
    t0 = datetime(2026, 12, 9, 12, 0, 0)
    settings = AppSettings(poll_interval_seconds=3, browser_keyword_matching=True)
    tracker.poll(t0, settings)
    tracker.poll(t0 + timedelta(seconds=3), settings)
    tracker.flush()
    spans = store.get_activity_spans(t0 - timedelta(minutes=1), t0 + timedelta(minutes=5))
    assert len(spans) == 1
    assert spans[0].app_label == "chrome.exe"
    assert "Bank" not in spans[0].app_label
    store.close()


def test_tracker_handles_probe_errors_and_empty_process_gracefully(tmp_path):
    store = Storage(tmp_path / "t.db")
    probe = FakeProbe([ForegroundSnapshot(None, None, 1.0)])
    tracker = ActivityTracker(store, probe)
    t0 = datetime(2026, 12, 9, 12, 0, 0)
    assert tracker.poll(t0, AppSettings()) is None
    probe.raise_error = True
    assert tracker.poll(t0 + timedelta(seconds=3), AppSettings()) is None
    store.close()


def test_reclassifying_active_app_updates_in_memory_span(tmp_path):
    store = Storage(tmp_path / "t.db")
    probe = FakeProbe(
        [
            ForegroundSnapshot("myapp.exe", None, 1.0),
            ForegroundSnapshot("myapp.exe", None, 2.0),
        ]
    )
    tracker = ActivityTracker(store, probe)
    t0 = datetime(2026, 12, 9, 12, 0, 0)
    tracker.poll(t0, AppSettings())
    tracker.flush()
    store.reclassify_app_label("myapp.exe", Category.CREATIVE)
    tracker.on_label_reclassified("myapp.exe", Category.CREATIVE)
    tracker.poll(t0 + timedelta(seconds=3), AppSettings())
    tracker.flush()
    spans = store.get_activity_spans(t0 - timedelta(minutes=1), t0 + timedelta(minutes=5))
    assert len(spans) == 1
    assert spans[0].category == Category.CREATIVE
    store.close()


def test_idle_threshold_and_pause_tracking(tmp_path):
    store = Storage(tmp_path / "t.db")
    probe = FakeProbe(
        [
            ForegroundSnapshot("Code.exe", None, 310.0),
            ForegroundSnapshot("Code.exe", None, 1.0),
        ]
    )
    tracker = ActivityTracker(store, probe)
    t0 = datetime(2026, 12, 9, 12, 0, 0)
    idle_span = tracker.poll(t0, AppSettings(idle_threshold_seconds=300))
    assert idle_span is not None
    assert idle_span.category == Category.IDLE

    paused = tracker.poll(t0 + timedelta(seconds=3), AppSettings(tracking_paused=True))
    assert paused is None
    store.close()
