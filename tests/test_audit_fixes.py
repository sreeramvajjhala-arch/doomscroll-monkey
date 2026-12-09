import os
import sys
import wave

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from datetime import datetime, timedelta

from PySide6.QtWidgets import QApplication

from doomscroll_monkey.app import DoomscrollMonkeyApp
from doomscroll_monkey.core.classifier import ActivityClassifier
from doomscroll_monkey.core.models import AppSettings, Category, Mood
from doomscroll_monkey.core.storage import Storage
from doomscroll_monkey.core.tracker import ActivityTracker, ForegroundSnapshot, Win32SystemProbe
from doomscroll_monkey.ui.sound import SoundPlayer


class _StubProbe:
    def __init__(self, snap: ForegroundSnapshot) -> None:
        self.snap = snap

    def sample(self, include_window_title: bool, idle_threshold_seconds: int | None = None) -> ForegroundSnapshot:
        return self.snap


def _app():
    return QApplication.instance() or QApplication([])


def test_settings_edit_preserves_paused_tracking_and_dragged_position(tmp_path):
    _app()
    app = DoomscrollMonkeyApp(
        db_path=tmp_path / "s.db",
        probe=_StubProbe(ForegroundSnapshot("Code.exe", None, 1.0)),
        start_timers=False,
    )
    app._toggle_tracking()
    app._on_monkey_dragged(222, 333)
    assert app.settings.tracking_paused is True

    app.main_window.sound_cb.setChecked(True)
    assert app.settings.tracking_paused is True
    assert (app.settings.monkey_x, app.settings.monkey_y) == (222, 333)
    app.shutdown()


def test_backward_clock_jump_does_not_corrupt_active_span(tmp_path):
    store = Storage(tmp_path / "clk.db")
    probe = _StubProbe(ForegroundSnapshot("Code.exe", None, 1.0))
    tracker = ActivityTracker(store, probe)
    t0 = datetime(2026, 11, 1, 1, 50, 0)
    settings = AppSettings(poll_interval_seconds=3)

    tracker.poll(t0, settings)
    tracker.poll(t0 + timedelta(seconds=3), settings)
    # Simulate DST fallback (1 hour earlier)
    tracker.poll(t0 - timedelta(minutes=59), settings)
    tracker.flush()

    spans = store.get_activity_spans(t0 - timedelta(hours=2), t0 + timedelta(hours=1))
    assert len(spans) == 2
    assert all(s.duration_seconds > 0 for s in spans)
    store.close()


def test_custom_browser_keyword_rule_beats_default_rule(tmp_path):
    store = Storage(tmp_path / "kw.db")
    store.add_rule("browser_keyword", "music.youtube", "YouTube Music", Category.CREATIVE)
    res = ActivityClassifier().classify(
        "chrome.exe",
        "Lo-Fi Beats - music.youtube.com - Google Chrome",
        store.list_rules(),
        set(),
        browser_keyword_matching=True,
    )
    assert res.app_label == "YouTube Music"
    assert res.category == Category.CREATIVE
    store.close()


def test_win32_probe_and_sound_wav_smoke(tmp_path):
    if sys.platform == "win32":
        snap = Win32SystemProbe().sample(include_window_title=False)
        assert snap.idle_seconds >= 0.0

    player = SoundPlayer()
    player._temp_dir = tmp_path / "sfx"
    wav_path = player._ensure_wav("pet")
    assert wav_path is not None and wav_path.exists()
    with wave.open(str(wav_path), "rb") as wf:
        assert wf.getnchannels() == 1
        assert wf.getnframes() > 0


def test_clear_history_refreshes_mood(tmp_path):
    _app()
    app = DoomscrollMonkeyApp(
        db_path=tmp_path / "clr.db",
        probe=_StubProbe(ForegroundSnapshot("Code.exe", None, 1.0)),
        start_timers=False,
    )
    app.mood_engine._min_dwell_seconds = 0
    now = datetime.now()
    for i in range(400):
        app.step_tracker(now=now - timedelta(minutes=20) + timedelta(seconds=i * 3))
    app.tracker.flush()
    app.refresh_mood(now=now)
    assert app.current_mood.mood == Mood.FOCUSED

    app._on_clear_history()
    assert app.current_mood.mood == Mood.RELAXED
    app.shutdown()
