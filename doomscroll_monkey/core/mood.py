"""Gradual, non-punitive mood engine for Doomscroll Monkey."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

from doomscroll_monkey.core.models import ActivitySpan, Category, Mood


@dataclass(frozen=True)
class MoodSnapshot:
    mood: Mood
    reason: str


class MoodEngine:
    """Evaluates the monkey's current mood with gradual hysteresis."""

    def __init__(self, min_dwell_seconds: int = 180) -> None:
        self._min_dwell_seconds = max(0, min_dwell_seconds)
        self._current: MoodSnapshot | None = None
        self._last_changed_at: datetime | None = None
        self._last_pet_at: datetime | None = None

    def record_pet(self, now: datetime) -> None:
        self._last_pet_at = now

    def evaluate(
        self,
        now: datetime,
        recent_spans: list[ActivitySpan],
        focus_active: bool,
        recently_completed_focus: bool,
        is_idle: bool,
        petted_recently: bool,
    ) -> MoodSnapshot:
        pet_active = petted_recently or (
            self._last_pet_at is not None and (now - self._last_pet_at) <= timedelta(seconds=90)
        )

        # Explicit user/session events respond immediately so the monkey feels alive
        if focus_active:
            return self._set(MoodSnapshot(Mood.FOCUSED, "Working right beside you"), now)
        if recently_completed_focus:
            return self._set(MoodSnapshot(Mood.HAPPY, "Proud of that focus session"), now)
        if pet_active:
            return self._set(MoodSnapshot(Mood.HAPPY, "Enjoying the company"), now)

        candidate = self._evaluate_ambient(now, recent_spans, is_idle)

        if self._current is None:
            return self._set(candidate, now)

        if candidate.mood == self._current.mood:
            self._current = candidate
            return self._current

        elapsed = (now - self._last_changed_at).total_seconds() if self._last_changed_at else 0.0
        if elapsed >= self._min_dwell_seconds:
            return self._set(candidate, now)

        return self._current

    def _set(self, snap: MoodSnapshot, now: datetime) -> MoodSnapshot:
        self._current = snap
        self._last_changed_at = now
        return snap

    def _evaluate_ambient(
        self,
        now: datetime,
        recent_spans: list[ActivitySpan],
        is_idle: bool,
    ) -> MoodSnapshot:
        if is_idle:
            return MoodSnapshot(Mood.SLEEPY, "Resting quietly while things are still")

        if now.hour >= 23 or now.hour < 5:
            return MoodSnapshot(Mood.SLEEPY, "Getting cozy in the late hours")

        window_start = now - timedelta(minutes=75)
        totals: dict[Category, int] = {cat: 0 for cat in Category}
        for span in recent_spans:
            clipped_start = max(span.started_at, window_start)
            clipped_end = min(span.ended_at, now)
            secs = int((clipped_end - clipped_start).total_seconds())
            if secs > 0:
                totals[span.category] = totals.get(span.category, 0) + secs

        work_learn = totals[Category.WORK] + totals[Category.LEARNING]
        creative = totals[Category.CREATIVE]
        ent_social = totals[Category.ENTERTAINMENT] + totals[Category.SOCIAL]
        total_active = work_learn + creative + ent_social + totals[Category.UNKNOWN]

        if total_active == 0:
            return MoodSnapshot(Mood.RELAXED, "Hanging out on your desktop")

        if totals[Category.LEARNING] + creative >= 600 and (totals[Category.LEARNING] + creative) >= totals[Category.WORK]:
            return MoodSnapshot(Mood.CURIOUS, "Watching you explore and create")

        if work_learn >= 900 and work_learn >= ent_social:
            return MoodSnapshot(Mood.FOCUSED, "Settled into a steady rhythm")

        if ent_social >= 3600 and work_learn < 600:
            return MoodSnapshot(Mood.BORED, "Wondering what you're up to next")

        if ent_social >= 900:
            return MoodSnapshot(Mood.RELAXED, "Taking it easy with you")

        return MoodSnapshot(Mood.RELAXED, "Keeping you company")
