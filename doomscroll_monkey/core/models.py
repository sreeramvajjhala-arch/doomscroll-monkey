"""Core data models and enums for Doomscroll Monkey."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from enum import Enum


class Mood(str, Enum):
    HAPPY = "Happy"
    FOCUSED = "Focused"
    CURIOUS = "Curious"
    SLEEPY = "Sleepy"
    BORED = "Bored"
    RELAXED = "Relaxed"


class Category(str, Enum):
    WORK = "Work"
    LEARNING = "Learning"
    ENTERTAINMENT = "Entertainment"
    SOCIAL = "Social"
    CREATIVE = "Creative"
    IDLE = "Idle"
    UNKNOWN = "Unknown"


class AnimationName(str, Enum):
    IDLE_BREATHE = "idle_breathe"
    IDLE_BLINK = "idle_blink"
    LOOK_AROUND = "look_around"
    WALK = "walk"
    SLEEP = "sleep"
    FOCUS_WORK = "focus_work"
    CELEBRATE = "celebrate"
    PET_REACT = "pet_react"


class FocusPhase(str, Enum):
    IDLE = "idle"
    FOCUSING = "focusing"
    PAUSED = "paused"
    BREAK = "break"


class FocusStatus(str, Enum):
    COMPLETED = "completed"
    INTERRUPTED = "interrupted"


@dataclass
class ActivitySpan:
    started_at: datetime
    ended_at: datetime
    app_label: str
    category: Category
    id: int | None = None

    @property
    def duration_seconds(self) -> int:
        return max(0, int((self.ended_at - self.started_at).total_seconds()))


@dataclass
class FocusSession:
    started_at: datetime
    ended_at: datetime
    planned_seconds: int
    actual_seconds: int
    session_type: str  # "focus" | "break"
    status: FocusStatus
    id: int | None = None


@dataclass
class ClassificationRule:
    id: int | None
    match_type: str  # "process" | "browser_keyword"
    pattern: str
    label: str
    category: Category
    is_default: bool = False


@dataclass
class AppSettings:
    scale: int = 3
    palette: str = "moss"
    allow_wandering: bool = True
    calm_mode: bool = False
    sound_enabled: bool = False
    notifications_enabled: bool = True
    browser_keyword_matching: bool = True
    idle_threshold_seconds: int = 300
    poll_interval_seconds: int = 3
    tracking_paused: bool = False
    monkey_x: int | None = None
    monkey_y: int | None = None
    default_focus_minutes: int = 25
    default_break_minutes: int = 5


@dataclass
class FocusSummary:
    completed_count: int
    interrupted_count: int
    total_focus_seconds: int
    longest_uninterrupted_seconds: int
    sessions: list[FocusSession] = field(default_factory=list)


@dataclass
class DailyTrendPoint:
    day: date
    total_active_seconds: int
    category_seconds: dict[Category, int] = field(default_factory=dict)


@dataclass
class DailyReport:
    day: date
    total_active_seconds: int
    category_seconds: dict[Category, int]
    work_learning_seconds: int
    entertainment_social_seconds: int
    top_apps: list[tuple[str, int]]
    focus: FocusSummary


@dataclass
class WeeklyReport:
    start_day: date
    end_day: date
    total_active_seconds: int
    category_seconds: dict[Category, int]
    work_learning_seconds: int
    entertainment_social_seconds: int
    top_apps: list[tuple[str, int]]
    focus: FocusSummary
    daily_trend: list[DailyTrendPoint]
