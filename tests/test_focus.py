from datetime import datetime, timedelta

from doomscroll_monkey.core.focus import FOCUS_PRESETS, FocusController
from doomscroll_monkey.core.models import FocusPhase, FocusStatus
from doomscroll_monkey.core.storage import Storage


def test_complete_focus_transitions_to_break_and_records_session(tmp_path):
    store = Storage(tmp_path / "f.db")
    ctrl = FocusController(store)
    assert (25, 5) in FOCUS_PRESETS and (50, 10) in FOCUS_PRESETS and (90, 15) in FOCUS_PRESETS

    t0 = datetime(2026, 12, 9, 14, 0, 0)
    ctrl.start(focus_minutes=1, break_minutes=1, now=t0)
    snap, event = ctrl.tick(60, now=t0 + timedelta(seconds=60))
    assert event == "focus_completed"
    assert snap.phase == FocusPhase.BREAK
    sessions = store.get_focus_sessions(t0 - timedelta(minutes=1), t0 + timedelta(minutes=5))
    assert len(sessions) == 1
    assert sessions[0].status == FocusStatus.COMPLETED
    assert sessions[0].actual_seconds == 60
    store.close()


def test_pause_resume_and_early_end_records_interrupted_neutrally(tmp_path):
    store = Storage(tmp_path / "f.db")
    ctrl = FocusController(store)
    t0 = datetime(2026, 12, 9, 14, 0, 0)
    ctrl.start(focus_minutes=25, break_minutes=5, now=t0)
    ctrl.tick(300, now=t0 + timedelta(seconds=300))
    ctrl.pause()
    snap_paused, _ = ctrl.tick(120, now=t0 + timedelta(seconds=420))
    assert snap_paused.phase == FocusPhase.PAUSED
    assert snap_paused.remaining_seconds == 1200

    ctrl.resume()
    session = ctrl.end_early(now=t0 + timedelta(seconds=425))
    assert session is not None
    assert session.status == FocusStatus.INTERRUPTED
    assert session.actual_seconds == 300
    assert ctrl.snapshot().phase == FocusPhase.IDLE
    store.close()


def test_skip_break_returns_to_idle(tmp_path):
    store = Storage(tmp_path / "f.db")
    ctrl = FocusController(store)
    t0 = datetime(2026, 12, 9, 14, 0, 0)
    ctrl.start(focus_minutes=1, break_minutes=5, now=t0)
    ctrl.tick(60, now=t0 + timedelta(seconds=60))
    snap = ctrl.skip_break(now=t0 + timedelta(seconds=70))
    assert snap.phase == FocusPhase.IDLE
    store.close()
