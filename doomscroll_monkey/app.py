"""Top-level application wiring for Doomscroll Monkey."""

from __future__ import annotations

from datetime import date, datetime, timedelta
from pathlib import Path

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QSystemTrayIcon

from doomscroll_monkey.core.behavior import BehaviorController
from doomscroll_monkey.core.classifier import ActivityClassifier
from doomscroll_monkey.core.focus import FocusController
from doomscroll_monkey.core.models import AppSettings, Category, FocusPhase, Mood
from doomscroll_monkey.core.mood import MoodEngine, MoodSnapshot
from doomscroll_monkey.core.reports import ReportService
from doomscroll_monkey.core.sprites import SPRITE_SIZE
from doomscroll_monkey.core.storage import Storage
from doomscroll_monkey.core.tracker import ActivityTracker, SystemProbe, Win32SystemProbe
from doomscroll_monkey.ui.monkey_widget import MonkeyWidget
from doomscroll_monkey.ui.main_window import MainWindow
from doomscroll_monkey.ui.quick_popover import QuickPopover
from doomscroll_monkey.ui.sound import SoundPlayer
from doomscroll_monkey.ui.sprite_renderer import SpriteRenderer
from doomscroll_monkey.ui.tray import MonkeyTrayIcon


class DoomscrollMonkeyApp:
    """Wires core engines, SQLite storage, timers, desktop monkey widget, popover, tray, and companion window."""

    def __init__(
        self,
        db_path: Path | None = None,
        probe: SystemProbe | None = None,
        start_timers: bool = True,
    ) -> None:
        self.storage = Storage(db_path)
        self.settings = self.storage.load_settings()
        self.classifier = ActivityClassifier()
        self.tracker = ActivityTracker(self.storage, probe or Win32SystemProbe(), self.classifier)
        self.focus = FocusController(self.storage)
        self.reports = ReportService(self.storage)
        self.mood_engine = MoodEngine()
        self.current_mood = MoodSnapshot(Mood.RELAXED, "Hanging out on your desktop")

        self.renderer = SpriteRenderer()
        self.sound = SoundPlayer()
        self.monkey_widget = MonkeyWidget(self.renderer, self.settings.scale, self.settings.palette)
        self.popover = QuickPopover()
        self.main_window = MainWindow()
        self.tray = MonkeyTrayIcon(self.renderer.render_icon(self.settings.palette))

        work_area = self.monkey_widget.current_work_area()
        sprite_px = SPRITE_SIZE * self.settings.scale
        init_x = (
            self.settings.monkey_x
            if self.settings.monkey_x is not None
            else work_area.x + work_area.width - sprite_px - 36
        )
        init_y = (
            self.settings.monkey_y
            if self.settings.monkey_y is not None
            else work_area.y + work_area.height - sprite_px - 24
        )
        cx, cy = self.monkey_widget.clamp_to_screens(init_x, init_y)
        self.monkey_widget.move(cx, cy)
        self.behavior = BehaviorController(cx, cy, sprite_px=sprite_px)

        self.main_window.set_settings(self.settings)
        self.tray.set_tracking_paused(self.settings.tracking_paused)
        self._connect_signals()

        self._anim_timer = QTimer()
        self._anim_timer.setInterval(60)
        self._anim_timer.timeout.connect(self._on_anim_tick)

        self._tracker_timer = QTimer()
        self._tracker_timer.setInterval(max(1, self.settings.poll_interval_seconds) * 1000)
        self._tracker_timer.timeout.connect(lambda: self.step_tracker())

        self._focus_timer = QTimer()
        self._focus_timer.setInterval(1000)
        self._focus_timer.timeout.connect(lambda: self.step_focus(1))

        self._mood_timer = QTimer()
        self._mood_timer.setInterval(15000)
        self._mood_timer.timeout.connect(lambda: self.refresh_mood())

        self._start_timers = start_timers
        self._is_shutdown = False

    def start(self) -> None:
        self.refresh_mood()
        self._refresh_all_views()
        self.monkey_widget.show()
        if QSystemTrayIcon.isSystemTrayAvailable():
            self.tray.show()
        if self._start_timers:
            self._anim_timer.start()
            self._tracker_timer.start()
            self._focus_timer.start()
            self._mood_timer.start()

    def shutdown(self) -> None:
        if self._is_shutdown:
            return
        self._is_shutdown = True
        for timer in (self._anim_timer, self._tracker_timer, self._focus_timer, self._mood_timer):
            timer.stop()
        self.tracker.flush()
        self.settings.monkey_x = self.monkey_widget.x()
        self.settings.monkey_y = self.monkey_widget.y()
        self.storage.save_settings(self.settings)
        self.tray.hide()
        self.storage.close()

    def step_tracker(self, now: datetime | None = None) -> None:
        self.tracker.poll(now or datetime.now(), self.settings)

    def step_focus(self, elapsed_seconds: int = 1, now: datetime | None = None) -> None:
        if self.focus.snapshot().phase == FocusPhase.IDLE:
            return
        ts = now or datetime.now()
        snap, event = self.focus.tick(elapsed_seconds, now=ts)
        if event == "focus_completed":
            self.behavior.trigger_celebrate()
            self.sound.play("celebrate", self.settings.sound_enabled)
            self.refresh_mood(now=ts)
            if self.settings.notifications_enabled and QSystemTrayIcon.isSystemTrayAvailable():
                self.tray.showMessage(
                    "Doomscroll Monkey",
                    "Focus session complete! Time for a breather.",
                    QSystemTrayIcon.MessageIcon.Information,
                    4000,
                )
            self._refresh_reports_tab()
            self._sync_focus_and_popover(snap, refresh_history=True)
            return
        self._sync_focus_and_popover(snap, refresh_history=False)

    def refresh_mood(self, now: datetime | None = None) -> None:
        ts = now or datetime.now()
        recent = self.storage.get_activity_spans(ts - timedelta(minutes=75), ts + timedelta(seconds=5))
        focus_snap = self.focus.snapshot()
        recently_completed = (
            self.focus.last_completed_at is not None
            and (ts - self.focus.last_completed_at) <= timedelta(minutes=5)
        )
        self.current_mood = self.mood_engine.evaluate(
            now=ts,
            recent_spans=recent,
            focus_active=(focus_snap.phase == FocusPhase.FOCUSING),
            recently_completed_focus=recently_completed,
            is_idle=self.tracker.is_idle,
            petted_recently=False,
        )
        self._sync_focus_and_popover(focus_snap)

    # -------------------------------------------------------------- Internal UI
    def _connect_signals(self) -> None:
        self.monkey_widget.clicked.connect(self._on_monkey_clicked)
        self.monkey_widget.double_clicked.connect(self._on_pet)
        self.monkey_widget.position_changed.connect(self._on_monkey_dragged)
        self.monkey_widget.context_action.connect(self._on_context_action)

        self.popover.start_focus_requested.connect(self._start_default_focus)
        self.popover.toggle_pause_focus_requested.connect(self._toggle_focus_pause)
        self.popover.toggle_tracking_requested.connect(self._toggle_tracking)
        self.popover.open_reports_requested.connect(lambda: self._open_window(0))
        self.popover.pet_requested.connect(self._on_pet)

        self.tray.toggle_monkey_requested.connect(self._toggle_monkey_visibility)
        self.tray.start_focus_requested.connect(self._start_default_focus)
        self.tray.toggle_tracking_requested.connect(self._toggle_tracking)
        self.tray.open_reports_requested.connect(lambda: self._open_window(0))
        self.tray.open_settings_requested.connect(lambda: self._open_window(3))
        self.tray.quit_requested.connect(self._quit_app)

        self.main_window.report_refresh_requested.connect(self._on_report_refresh)
        self.main_window.focus_start_requested.connect(self._start_focus)
        self.main_window.focus_pause_toggled.connect(self._toggle_focus_pause)
        self.main_window.focus_end_requested.connect(self._end_focus_early)
        self.main_window.focus_skip_break_requested.connect(self._skip_break)
        self.main_window.reclassify_requested.connect(self._on_reclassify)
        self.main_window.add_keyword_rule_requested.connect(self._on_add_keyword_rule)
        self.main_window.delete_rule_requested.connect(self._on_delete_rule)
        self.main_window.exclude_app_requested.connect(self._on_exclude_app)
        self.main_window.unexclude_app_requested.connect(self._on_unexclude_app)
        self.main_window.settings_changed.connect(self._on_settings_changed)
        self.main_window.clear_history_requested.connect(self._on_clear_history)

    def _on_anim_tick(self) -> None:
        focus_active = self.focus.snapshot().phase == FocusPhase.FOCUSING
        state = self.behavior.tick(
            dt_ms=60,
            mood=self.current_mood.mood,
            focus_active=focus_active,
            is_idle=self.tracker.is_idle,
            settings=self.settings,
            work_area=self.monkey_widget.current_work_area(),
        )
        self.monkey_widget.update_render(state, self.settings.palette, self.settings.scale)

    def _on_monkey_clicked(self) -> None:
        self._sync_focus_and_popover(self.focus.snapshot())
        self.popover.show_near(self.monkey_widget.geometry())

    def _on_monkey_dragged(self, x: int, y: int) -> None:
        self.behavior.set_position(x, y)
        self.settings.monkey_x = x
        self.settings.monkey_y = y

    def _on_pet(self) -> None:
        now = datetime.now()
        self.mood_engine.record_pet(now)
        self.behavior.trigger_pet()
        self.sound.play("pet", self.settings.sound_enabled)
        self.refresh_mood(now=now)

    def _on_context_action(self, action: str) -> None:
        if action == "pet":
            self._on_pet()
        elif action == "start_focus":
            self._start_default_focus()
        elif action == "toggle_tracking":
            self._toggle_tracking()
        elif action == "open_reports":
            self._open_window(0)
        elif action == "open_settings":
            self._open_window(3)
        elif action == "hide_monkey":
            self.monkey_widget.hide()
        elif action == "quit":
            self._quit_app()

    def _toggle_monkey_visibility(self) -> None:
        if self.monkey_widget.isVisible():
            self.monkey_widget.hide()
        else:
            self.monkey_widget.show()
            self.monkey_widget.raise_()

    def _toggle_tracking(self) -> None:
        self.settings.tracking_paused = not self.settings.tracking_paused
        if self.settings.tracking_paused:
            self.tracker.is_idle = False
        self.storage.save_settings(self.settings)
        self.tray.set_tracking_paused(self.settings.tracking_paused)
        self.refresh_mood()
        self._sync_focus_and_popover(self.focus.snapshot(), refresh_history=False)

    def _start_default_focus(self) -> None:
        if self.focus.snapshot().phase == FocusPhase.IDLE:
            self._start_focus(self.settings.default_focus_minutes, self.settings.default_break_minutes)
        else:
            self._open_window(1)

    def _start_focus(self, focus_minutes: int, break_minutes: int) -> None:
        now = datetime.now()
        snap = self.focus.start(focus_minutes, break_minutes, now=now)
        self.refresh_mood(now=now)
        self._sync_focus_and_popover(snap, refresh_history=True)

    def _toggle_focus_pause(self) -> None:
        phase = self.focus.snapshot().phase
        snap = self.focus.pause() if phase == FocusPhase.FOCUSING else self.focus.resume()
        self._sync_focus_and_popover(snap)

    def _end_focus_early(self) -> None:
        now = datetime.now()
        self.focus.end_early(now=now)
        self.refresh_mood(now=now)
        self._refresh_all_views()

    def _skip_break(self) -> None:
        snap = self.focus.skip_break(now=datetime.now())
        self._sync_focus_and_popover(snap)

    def _on_reclassify(self, app_label: str, category: Category) -> None:
        self.storage.reclassify_app_label(app_label, category)
        self.tracker.on_label_reclassified(app_label, category)
        self.refresh_mood()
        self._refresh_reports_tab()

    def _on_add_keyword_rule(self, pattern: str, label: str, category: Category) -> None:
        self.storage.add_rule("browser_keyword", pattern, label, category)
        self._refresh_categories_tab()

    def _on_delete_rule(self, rule_id: int) -> None:
        self.storage.delete_rule(rule_id)
        self._refresh_categories_tab()

    def _on_exclude_app(self, process_name: str, delete_history: bool) -> None:
        aliases = self.storage.resolve_exclusion_aliases(process_name)
        self.storage.exclude_app(process_name, delete_history=delete_history)
        self.tracker.on_app_excluded(aliases, deleted_history=delete_history)
        self.refresh_mood()
        self._refresh_categories_tab()
        self._refresh_reports_tab()

    def _on_unexclude_app(self, process_name: str) -> None:
        self.storage.unexclude_app(process_name)
        self._refresh_categories_tab()

    def _on_settings_changed(self, updated: AppSettings) -> None:
        updated.tracking_paused = self.settings.tracking_paused
        updated.monkey_x = self.settings.monkey_x
        updated.monkey_y = self.settings.monkey_y
        updated.poll_interval_seconds = self.settings.poll_interval_seconds
        self.settings = updated
        self.storage.save_settings(updated)
        self.behavior.set_sprite_px(SPRITE_SIZE * updated.scale)
        self.tray.setIcon(self.renderer.render_icon(updated.palette))

    def _on_clear_history(self) -> None:
        self.storage.clear_activity_history()
        self.tracker.current_span = None
        self.refresh_mood()
        self._refresh_all_views()

    def _open_window(self, tab_index: int) -> None:
        self._refresh_all_views()
        self.main_window.show_tab(tab_index)

    def _on_report_refresh(self, mode: str, chosen_day: date) -> None:
        if mode == "weekly":
            self.main_window.set_weekly_report(self.reports.weekly_report(chosen_day))
        else:
            self.main_window.set_daily_report(self.reports.daily_report(chosen_day))

    def _refresh_reports_tab(self) -> None:
        mode, chosen_day = self.main_window.current_report_query()
        self._on_report_refresh(mode, chosen_day)

    def _refresh_categories_tab(self) -> None:
        self.main_window.set_categories_data(
            self.storage.get_observed_app_labels(),
            self.storage.list_rules(),
            self.storage.list_excluded_apps(),
        )

    def _sync_focus_and_popover(self, snap, refresh_history: bool = False) -> None:
        self.popover.update_state(
            self.current_mood.mood,
            self.current_mood.reason,
            snap,
            self.settings.tracking_paused,
        )
        recent = None
        if refresh_history:
            now = datetime.now()
            recent = self.storage.get_focus_sessions(now - timedelta(days=7), now + timedelta(days=1))
        self.main_window.set_focus_state(snap, recent)

    def _refresh_all_views(self) -> None:
        self._refresh_reports_tab()
        self._refresh_categories_tab()
        self._sync_focus_and_popover(self.focus.snapshot(), refresh_history=True)

    def _quit_app(self) -> None:
        self.shutdown()
        app = QApplication.instance()
        if app is not None:
            app.quit()
