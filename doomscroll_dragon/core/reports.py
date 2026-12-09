"""Daily and weekly honest activity reflection reports (zero double-counting)."""

from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime, time, timedelta

from doomscroll_dragon.core.models import (
    ActivitySpan,
    Category,
    DailyReport,
    DailyTrendPoint,
    FocusSession,
    FocusStatus,
    FocusSummary,
    WeeklyReport,
)
from doomscroll_dragon.core.storage import Storage


class ReportService:
    """Computes daily and weekly summaries directly from SQLite without fabricating data."""

    def __init__(self, storage: Storage) -> None:
        self._storage = storage

    def daily_report(self, day: date) -> DailyReport:
        day_start = datetime.combine(day, time.min)
        day_end = day_start + timedelta(days=1)
        spans = self._storage.get_activity_spans(day_start, day_end)
        sessions = self._storage.get_focus_sessions(day_start, day_end)

        cat_secs, app_secs = self._aggregate_spans(spans, day_start, day_end)
        total_active = sum(cat_secs.values())
        work_learning = cat_secs.get(Category.WORK, 0) + cat_secs.get(Category.LEARNING, 0)
        ent_social = cat_secs.get(Category.ENTERTAINMENT, 0) + cat_secs.get(Category.SOCIAL, 0)
        top_apps = sorted(app_secs.items(), key=lambda item: (-item[1], item[0]))[:8]

        return DailyReport(
            day=day,
            total_active_seconds=total_active,
            category_seconds=cat_secs,
            work_learning_seconds=work_learning,
            entertainment_social_seconds=ent_social,
            top_apps=top_apps,
            focus=self._summarize_focus(sessions),
        )

    def weekly_report(self, end_day: date) -> WeeklyReport:
        start_day = end_day - timedelta(days=6)
        week_start = datetime.combine(start_day, time.min)
        week_end = datetime.combine(end_day + timedelta(days=1), time.min)

        spans = self._storage.get_activity_spans(week_start, week_end)
        sessions = self._storage.get_focus_sessions(week_start, week_end)

        cat_secs, app_secs = self._aggregate_spans(spans, week_start, week_end)
        total_active = sum(cat_secs.values())
        work_learning = cat_secs.get(Category.WORK, 0) + cat_secs.get(Category.LEARNING, 0)
        ent_social = cat_secs.get(Category.ENTERTAINMENT, 0) + cat_secs.get(Category.SOCIAL, 0)
        top_apps = sorted(app_secs.items(), key=lambda item: (-item[1], item[0]))[:8]

        trend: list[DailyTrendPoint] = []
        for offset in range(7):
            d = start_day + timedelta(days=offset)
            d_start = datetime.combine(d, time.min)
            d_end = d_start + timedelta(days=1)
            d_cats, _ = self._aggregate_spans(spans, d_start, d_end)
            trend.append(
                DailyTrendPoint(
                    day=d,
                    total_active_seconds=sum(d_cats.values()),
                    category_seconds=d_cats,
                )
            )

        return WeeklyReport(
            start_day=start_day,
            end_day=end_day,
            total_active_seconds=total_active,
            category_seconds=cat_secs,
            work_learning_seconds=work_learning,
            entertainment_social_seconds=ent_social,
            top_apps=top_apps,
            focus=self._summarize_focus(sessions),
            daily_trend=trend,
        )

    @staticmethod
    def _aggregate_spans(
        spans: list[ActivitySpan],
        window_start: datetime,
        window_end: datetime,
    ) -> tuple[dict[Category, int], dict[str, int]]:
        cat_secs: dict[Category, int] = defaultdict(int)
        app_secs: dict[str, int] = defaultdict(int)

        for span in spans:
            if span.category == Category.IDLE:
                continue
            clipped_start = max(span.started_at, window_start)
            clipped_end = min(span.ended_at, window_end)
            secs = int((clipped_end - clipped_start).total_seconds())
            if secs <= 0:
                continue
            cat_secs[span.category] += secs
            app_secs[span.app_label] += secs

        return dict(cat_secs), dict(app_secs)

    @staticmethod
    def _summarize_focus(sessions: list[FocusSession]) -> FocusSummary:
        focus_only = [s for s in sessions if s.session_type == "focus"]
        completed = sum(1 for s in focus_only if s.status == FocusStatus.COMPLETED)
        interrupted = sum(1 for s in focus_only if s.status == FocusStatus.INTERRUPTED)
        total_secs = sum(s.actual_seconds for s in focus_only)
        longest = max((s.actual_seconds for s in focus_only), default=0)
        return FocusSummary(
            completed_count=completed,
            interrupted_count=interrupted,
            total_focus_seconds=total_secs,
            longest_uninterrupted_seconds=longest,
            sessions=focus_only,
        )
