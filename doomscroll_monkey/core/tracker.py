"""Lightweight local Windows foreground activity tracker with span aggregation."""

from __future__ import annotations

import ctypes
import sys
from ctypes import wintypes
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Protocol

import psutil

from doomscroll_monkey.core.classifier import KNOWN_BROWSERS, ActivityClassifier
from doomscroll_monkey.core.models import ActivitySpan, AppSettings, Category
from doomscroll_monkey.core.storage import Storage


@dataclass(frozen=True)
class ForegroundSnapshot:
    process_name: str | None
    window_title: str | None
    idle_seconds: float


class SystemProbe(Protocol):
    def sample(
        self,
        include_window_title: bool,
        idle_threshold_seconds: int | None = None,
    ) -> ForegroundSnapshot: ...


class _LASTINPUTINFO(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.UINT),
        ("dwTime", wintypes.DWORD),
    ]


class Win32SystemProbe:
    """Reads broad foreground process name, idle time, and (only for browsers) window title."""

    def sample(
        self,
        include_window_title: bool,
        idle_threshold_seconds: int | None = None,
    ) -> ForegroundSnapshot:
        if sys.platform != "win32":
            return ForegroundSnapshot(None, None, 0.0)

        user32 = ctypes.windll.user32
        kernel32 = ctypes.windll.kernel32
        user32.GetForegroundWindow.restype = wintypes.HWND
        user32.GetWindowThreadProcessId.argtypes = [
            wintypes.HWND,
            ctypes.POINTER(wintypes.DWORD),
        ]

        idle_seconds = self._get_idle_seconds(user32, kernel32)
        if idle_threshold_seconds is not None and idle_seconds >= idle_threshold_seconds:
            return ForegroundSnapshot(None, None, idle_seconds)

        hwnd = user32.GetForegroundWindow()
        if not hwnd:
            return ForegroundSnapshot(None, None, idle_seconds)

        pid = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if not pid.value:
            return ForegroundSnapshot(None, None, idle_seconds)

        try:
            proc_name = psutil.Process(pid.value).name()
        except (psutil.NoSuchProcess, psutil.AccessDenied, OSError):
            return ForegroundSnapshot(None, None, idle_seconds)

        title: str | None = None
        if include_window_title and proc_name.lower() in KNOWN_BROWSERS:
            length = user32.GetWindowTextLengthW(hwnd)
            if length > 0:
                buf = ctypes.create_unicode_buffer(length + 1)
                user32.GetWindowTextW(hwnd, buf, length + 1)
                title = buf.value

        return ForegroundSnapshot(proc_name, title, idle_seconds)

    @staticmethod
    def _get_idle_seconds(user32: ctypes.WinDLL, kernel32: ctypes.WinDLL) -> float:
        lii = _LASTINPUTINFO()
        lii.cbSize = ctypes.sizeof(_LASTINPUTINFO)
        if not user32.GetLastInputInfo(ctypes.byref(lii)):
            return 0.0
        tick_now = kernel32.GetTickCount()
        elapsed_ms = (tick_now - lii.dwTime) & 0xFFFFFFFF
        return elapsed_ms / 1000.0


class ActivityTracker:
    """Polls foreground activity, merges contiguous spans, and flushes periodically to SQLite."""

    def __init__(
        self,
        storage: Storage,
        probe: SystemProbe,
        classifier: ActivityClassifier | None = None,
        flush_interval_seconds: int = 30,
    ) -> None:
        self._storage = storage
        self._probe = probe
        self._classifier = classifier or ActivityClassifier()
        self._flush_interval_seconds = max(5, flush_interval_seconds)

        self.current_span: ActivitySpan | None = None
        self._last_flush_at: datetime | None = None
        self.is_idle: bool = False

    def poll(self, now: datetime, settings: AppSettings) -> ActivitySpan | None:
        if settings.tracking_paused:
            self.flush()
            self.current_span = None
            self.is_idle = False
            return None

        try:
            snap = self._probe.sample(
                include_window_title=settings.browser_keyword_matching,
                idle_threshold_seconds=settings.idle_threshold_seconds,
            )
        except Exception:
            return None

        if snap.idle_seconds >= settings.idle_threshold_seconds:
            self.is_idle = True
            return self._record_tick(now, "Idle", Category.IDLE, settings.poll_interval_seconds)

        self.is_idle = False
        if not snap.process_name:
            return None

        rules = self._storage.list_rules()
        excluded = self._storage.list_excluded_apps()
        result = self._classifier.classify(
            process_name=snap.process_name,
            window_title=snap.window_title,
            rules=rules,
            excluded_apps=excluded,
            browser_keyword_matching=settings.browser_keyword_matching,
        )
        if result.excluded:
            self.flush()
            self.current_span = None
            return None

        return self._record_tick(now, result.app_label, result.category, settings.poll_interval_seconds)

    def _record_tick(
        self,
        now: datetime,
        app_label: str,
        category: Category,
        poll_interval_seconds: int,
    ) -> ActivitySpan:
        tick_end = now + timedelta(seconds=max(1, poll_interval_seconds))
        max_gap = timedelta(seconds=max(10, poll_interval_seconds * 4))

        if (
            self.current_span is not None
            and self.current_span.app_label == app_label
            and self.current_span.category == category
            and timedelta(0) <= (now - self.current_span.ended_at) <= max_gap
        ):
            self.current_span.ended_at = tick_end
            if (
                self._last_flush_at is None
                or (now - self._last_flush_at).total_seconds() >= self._flush_interval_seconds
            ):
                self._persist_current(now)
            return self.current_span

        # Different app/category or large gap (e.g. sleep/resume): flush previous and start fresh
        self.flush()
        self.current_span = ActivitySpan(
            started_at=now,
            ended_at=tick_end,
            app_label=app_label,
            category=category,
        )
        self._persist_current(now)
        return self.current_span

    def _persist_current(self, now: datetime) -> None:
        if self.current_span is not None:
            self._storage.upsert_activity_span(self.current_span)
            self._last_flush_at = now

    def flush(self) -> None:
        if self.current_span is not None:
            self._storage.upsert_activity_span(self.current_span)

    def on_label_reclassified(self, app_label: str, new_category: Category) -> None:
        if self.current_span is not None and self.current_span.app_label == app_label:
            self.current_span.category = new_category
            self._storage.upsert_activity_span(self.current_span)

    def on_app_excluded(self, aliases: set[str], deleted_history: bool) -> None:
        if self.current_span is not None and self.current_span.app_label.lower() in aliases:
            if not deleted_history:
                self.flush()
            self.current_span = None
