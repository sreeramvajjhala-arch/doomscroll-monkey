"""Non-punitive Pomodoro focus session state machine."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from doomscroll_dragon.core.models import FocusPhase, FocusSession, FocusStatus
from doomscroll_dragon.core.storage import Storage

FOCUS_PRESETS: tuple[tuple[int, int], ...] = (
    (25, 5),
    (50, 10),
    (90, 15),
)


@dataclass(frozen=True)
class FocusSnapshot:
    phase: FocusPhase
    remaining_seconds: int
    planned_seconds: int
    elapsed_seconds: int
    break_minutes: int


class FocusController:
    """Manages Pomodoro focus/break sessions without double-counting activity spans."""

    def __init__(self, storage: Storage) -> None:
        self._storage = storage
        self._phase = FocusPhase.IDLE
        self._started_at: datetime | None = None
        self._planned_seconds = 0
        self._elapsed_seconds = 0
        self._break_minutes = 5
        self._last_completed_at: datetime | None = None

    @property
    def last_completed_at(self) -> datetime | None:
        return self._last_completed_at

    def snapshot(self) -> FocusSnapshot:
        remaining = max(0, self._planned_seconds - self._elapsed_seconds)
        return FocusSnapshot(
            phase=self._phase,
            remaining_seconds=remaining,
            planned_seconds=self._planned_seconds,
            elapsed_seconds=self._elapsed_seconds,
            break_minutes=self._break_minutes,
        )

    def start(self, focus_minutes: int, break_minutes: int, now: datetime) -> FocusSnapshot:
        if focus_minutes < 1:
            raise ValueError("focus_minutes must be at least 1")
        if break_minutes < 0:
            raise ValueError("break_minutes cannot be negative")

        if self._phase in {FocusPhase.FOCUSING, FocusPhase.PAUSED} and self._elapsed_seconds > 0:
            self.end_early(now)

        self._phase = FocusPhase.FOCUSING
        self._started_at = now
        self._planned_seconds = focus_minutes * 60
        self._elapsed_seconds = 0
        self._break_minutes = break_minutes
        return self.snapshot()

    def pause(self) -> FocusSnapshot:
        if self._phase == FocusPhase.FOCUSING:
            self._phase = FocusPhase.PAUSED
        return self.snapshot()

    def resume(self) -> FocusSnapshot:
        if self._phase == FocusPhase.PAUSED:
            self._phase = FocusPhase.FOCUSING
        return self.snapshot()

    def end_early(self, now: datetime) -> FocusSession | None:
        if self._phase not in {FocusPhase.FOCUSING, FocusPhase.PAUSED}:
            self._reset()
            return None

        session = FocusSession(
            started_at=self._started_at or now,
            ended_at=now,
            planned_seconds=self._planned_seconds,
            actual_seconds=self._elapsed_seconds,
            session_type="focus",
            status=FocusStatus.INTERRUPTED,
        )
        self._storage.record_focus_session(session)
        self._reset()
        return session

    def skip_break(self, now: datetime) -> FocusSnapshot:
        if self._phase == FocusPhase.BREAK:
            self._reset()
        return self.snapshot()

    def tick(self, elapsed_seconds: int, now: datetime) -> tuple[FocusSnapshot, str | None]:
        dt = max(0, elapsed_seconds)
        if self._phase == FocusPhase.FOCUSING:
            self._elapsed_seconds = min(self._planned_seconds, self._elapsed_seconds + dt)
            if self._elapsed_seconds >= self._planned_seconds:
                session = FocusSession(
                    started_at=self._started_at or now,
                    ended_at=now,
                    planned_seconds=self._planned_seconds,
                    actual_seconds=self._planned_seconds,
                    session_type="focus",
                    status=FocusStatus.COMPLETED,
                )
                self._storage.record_focus_session(session)
                self._last_completed_at = now
                if self._break_minutes > 0:
                    self._phase = FocusPhase.BREAK
                    self._started_at = now
                    self._planned_seconds = self._break_minutes * 60
                    self._elapsed_seconds = 0
                else:
                    self._reset()
                return self.snapshot(), "focus_completed"
        elif self._phase == FocusPhase.BREAK:
            self._elapsed_seconds = min(self._planned_seconds, self._elapsed_seconds + dt)
            if self._elapsed_seconds >= self._planned_seconds:
                self._reset()
                return self.snapshot(), "break_completed"

        return self.snapshot(), None

    def _reset(self) -> None:
        self._phase = FocusPhase.IDLE
        self._started_at = None
        self._planned_seconds = 0
        self._elapsed_seconds = 0
