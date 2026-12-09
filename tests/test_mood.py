from datetime import datetime, timedelta

from doomscroll_dragon.core.models import ActivitySpan, Category, Mood
from doomscroll_dragon.core.mood import MoodEngine


def test_active_focus_steers_mood_to_focused():
    engine = MoodEngine(min_dwell_seconds=0)
    snap = engine.evaluate(
        now=datetime(2026, 12, 9, 14, 0),
        recent_spans=[],
        focus_active=True,
        recently_completed_focus=False,
        is_idle=False,
        petted_recently=False,
    )
    assert snap.mood == Mood.FOCUSED


def test_hysteresis_prevents_rapid_mood_flicker():
    engine = MoodEngine(min_dwell_seconds=300)
    t0 = datetime(2026, 12, 9, 14, 0)
    s1 = engine.evaluate(t0, [], False, False, True, False)
    assert s1.mood == Mood.SLEEPY
    spans = [ActivitySpan(t0 - timedelta(minutes=15), t0 + timedelta(minutes=5), "Code.exe", Category.WORK)]
    s2 = engine.evaluate(t0 + timedelta(seconds=30), spans, False, False, False, False)
    assert s2.mood == Mood.SLEEPY
    s3 = engine.evaluate(t0 + timedelta(seconds=301), spans, False, False, False, False)
    assert s3.mood in {Mood.FOCUSED, Mood.CURIOUS}


def test_long_entertainment_is_gentle_never_punitive():
    engine = MoodEngine(min_dwell_seconds=0)
    t0 = datetime(2026, 12, 9, 16, 0)
    spans = [ActivitySpan(t0 - timedelta(minutes=75), t0, "YouTube", Category.ENTERTAINMENT)]
    snap = engine.evaluate(t0, spans, False, False, False, False)
    assert snap.mood in {Mood.RELAXED, Mood.BORED}


def test_petting_gives_happy_boost():
    engine = MoodEngine(min_dwell_seconds=300)
    t0 = datetime(2026, 12, 9, 14, 0)
    engine.evaluate(t0, [], False, False, False, False)
    engine.record_pet(t0 + timedelta(seconds=10))
    snap = engine.evaluate(t0 + timedelta(seconds=15), [], False, False, False, True)
    assert snap.mood == Mood.HAPPY
