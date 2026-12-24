"""Tabbed companion window for Reports, Focus, Categories & Rules, and Settings."""

from __future__ import annotations

from datetime import date

from PySide6.QtCore import QDate, Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDateEdit,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QListWidget,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from doomscroll_monkey.core.focus import FOCUS_PRESETS, FocusSnapshot
from doomscroll_monkey.core.models import (
    AppSettings,
    Category,
    ClassificationRule,
    DailyReport,
    FocusPhase,
    FocusSession,
    WeeklyReport,
)
from doomscroll_monkey.core.sprites import PALETTES
from doomscroll_monkey.ui.charts import CategoryBarChartWidget, WeeklyTrendChartWidget
from doomscroll_monkey.ui.theme import PIXEL_QSS, format_duration, format_mmss

ASSIGNABLE_CATEGORIES: tuple[Category, ...] = (
    Category.WORK,
    Category.LEARNING,
    Category.CREATIVE,
    Category.ENTERTAINMENT,
    Category.SOCIAL,
    Category.UNKNOWN,
)


class _ExcludeConfirmDialog(QDialog):
    """Confirms app exclusion (going forward) with optional deletion of past spans."""

    def __init__(self, process_name: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Exclude Application")
        self.setStyleSheet(PIXEL_QSS)
        layout = QVBoxLayout(self)
        layout.addWidget(
            QLabel(
                f"Stop tracking '{process_name}' going forward.\n"
                "Excluded apps are skipped immediately and never recorded."
            )
        )
        self.delete_history_cb = QCheckBox("Also delete past recorded history for this app")
        self.delete_history_cb.setChecked(False)
        layout.addWidget(self.delete_history_cb)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)


class MainWindow(QWidget):
    """Unobtrusive pixel-styled companion window with Reports, Focus, Categories, and Settings."""

    report_refresh_requested = Signal(str, object)  # ("daily"|"weekly", date)
    focus_start_requested = Signal(int, int)
    focus_pause_toggled = Signal()
    focus_end_requested = Signal()
    focus_skip_break_requested = Signal()
    reclassify_requested = Signal(str, object)  # (app_label, Category)
    add_keyword_rule_requested = Signal(str, str, object)  # (pattern, label, Category)
    delete_rule_requested = Signal(int)
    exclude_app_requested = Signal(str, bool)  # (process_name, delete_history)
    unexclude_app_requested = Signal(str)
    settings_changed = Signal(object)  # AppSettings
    clear_history_requested = Signal()

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Doomscroll Monkey")
        self.resize(760, 620)
        self.setStyleSheet(PIXEL_QSS)

        self._settings = AppSettings()
        self._loading_settings = False
        self._report_mode = "daily"

        root = QVBoxLayout(self)
        self.tabs = QTabWidget()
        root.addWidget(self.tabs)

        self._build_reports_tab()
        self._build_focus_tab()
        self._build_categories_tab()
        self._build_settings_tab()

    # ------------------------------------------------------------------ Reports
    def _build_reports_tab(self) -> None:
        tab = QWidget()
        layout = QVBoxLayout(tab)

        controls = QHBoxLayout()
        self.daily_btn = QPushButton("Daily")
        self.daily_btn.setObjectName("primaryBtn")
        self.daily_btn.clicked.connect(lambda: self._switch_report_mode("daily"))
        self.weekly_btn = QPushButton("Weekly (7 Days)")
        self.weekly_btn.clicked.connect(lambda: self._switch_report_mode("weekly"))

        self.date_edit = QDateEdit(QDate.currentDate())
        self.date_edit.setCalendarPopup(True)
        self.date_edit.dateChanged.connect(lambda _d: self._emit_report_refresh())

        refresh_btn = QPushButton("Refresh")
        refresh_btn.clicked.connect(self._emit_report_refresh)

        controls.addWidget(self.daily_btn)
        controls.addWidget(self.weekly_btn)
        controls.addStretch()
        controls.addWidget(QLabel("Date:"))
        controls.addWidget(self.date_edit)
        controls.addWidget(refresh_btn)
        layout.addLayout(controls)

        # Summary strip (honest reflection, no scores)
        summary_box = QGroupBox("Summary")
        s_layout = QHBoxLayout(summary_box)
        self.total_active_label = QLabel("Active Screen Time: 0m")
        self.balance_label = QLabel("Work & Learning: 0m  |  Entertainment & Social: 0m")
        self.focus_summary_label = QLabel("Focus: 0 completed, 0 interrupted (Longest: 0m)")
        s_layout.addWidget(self.total_active_label)
        s_layout.addStretch()
        s_layout.addWidget(self.balance_label)
        layout.addWidget(summary_box)
        layout.addWidget(self.focus_summary_label)

        self.category_chart = CategoryBarChartWidget()
        layout.addWidget(self.category_chart)

        self.weekly_chart = WeeklyTrendChartWidget()
        self.weekly_chart.setVisible(False)
        layout.addWidget(self.weekly_chart)

        top_box = QGroupBox("Frequently Used Apps && Sites")
        top_layout = QVBoxLayout(top_box)
        self.top_apps_list = QListWidget()
        self.top_apps_list.setMaximumHeight(130)
        top_layout.addWidget(self.top_apps_list)
        layout.addWidget(top_box)

        self.tabs.addTab(tab, "Reports")

    def _switch_report_mode(self, mode: str) -> None:
        self._report_mode = mode
        self.weekly_chart.setVisible(mode == "weekly")
        self.daily_btn.setObjectName("primaryBtn" if mode == "daily" else "")
        self.weekly_btn.setObjectName("primaryBtn" if mode == "weekly" else "")
        for btn in (self.daily_btn, self.weekly_btn):
            btn.style().unpolish(btn)
            btn.style().polish(btn)
        self._emit_report_refresh()

    def current_report_query(self) -> tuple[str, date]:
        qd = self.date_edit.date()
        return self._report_mode, date(qd.year(), qd.month(), qd.day())

    def _emit_report_refresh(self) -> None:
        mode, chosen = self.current_report_query()
        self.report_refresh_requested.emit(mode, chosen)

    def set_daily_report(self, report: DailyReport) -> None:
        self.weekly_chart.setVisible(False)
        self._apply_report_common(
            report.total_active_seconds,
            report.work_learning_seconds,
            report.entertainment_social_seconds,
            report.category_seconds,
            report.top_apps,
            report.focus,
        )

    def set_weekly_report(self, report: WeeklyReport) -> None:
        self.weekly_chart.setVisible(True)
        self.weekly_chart.set_data(report.daily_trend)
        self._apply_report_common(
            report.total_active_seconds,
            report.work_learning_seconds,
            report.entertainment_social_seconds,
            report.category_seconds,
            report.top_apps,
            report.focus,
        )

    def _apply_report_common(
        self,
        total_active: int,
        work_learn: int,
        ent_social: int,
        category_seconds: dict[Category, int],
        top_apps: list[tuple[str, int]],
        focus,
    ) -> None:
        self.total_active_label.setText(f"Active Screen Time: {format_duration(total_active)}")
        self.balance_label.setText(
            f"Work & Learning: {format_duration(work_learn)}  |  "
            f"Entertainment & Social: {format_duration(ent_social)}"
        )
        self.focus_summary_label.setText(
            f"Focus Sessions: {focus.completed_count} completed, {focus.interrupted_count} interrupted  |  "
            f"Focus Time: {format_duration(focus.total_focus_seconds)}  |  "
            f"Longest Uninterrupted: {format_duration(focus.longest_uninterrupted_seconds)}"
        )
        self.category_chart.set_data(category_seconds)
        self.top_apps_list.clear()
        if not top_apps:
            self.top_apps_list.addItem("No app activity recorded for this period.")
        else:
            for label, secs in top_apps:
                self.top_apps_list.addItem(f"{label} — {format_duration(secs)}")

    # -------------------------------------------------------------------- Focus
    def _build_focus_tab(self) -> None:
        tab = QWidget()
        layout = QVBoxLayout(tab)

        self.focus_timer_label = QLabel("25:00")
        self.focus_timer_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.focus_timer_label.setStyleSheet("font-size: 36px; font-weight: bold; color: #8FD4A4;")
        self.focus_phase_label = QLabel("Ready to work alongside your monkey")
        self.focus_phase_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.focus_timer_label)
        layout.addWidget(self.focus_phase_label)

        preset_row = QHBoxLayout()
        for work_m, brk_m in FOCUS_PRESETS:
            btn = QPushButton(f"{work_m} / {brk_m}")
            btn.clicked.connect(lambda _c=False, w=work_m, b=brk_m: self._apply_preset(w, b))
            preset_row.addWidget(btn)
        layout.addLayout(preset_row)

        custom_row = QHBoxLayout()
        self.focus_mins_spin = QSpinBox()
        self.focus_mins_spin.setRange(1, 240)
        self.focus_mins_spin.setValue(25)
        self.focus_mins_spin.setKeyboardTracking(False)
        self.focus_mins_spin.valueChanged.connect(self._emit_settings_changed)
        self.break_mins_spin = QSpinBox()
        self.break_mins_spin.setRange(0, 60)
        self.break_mins_spin.setValue(5)
        self.break_mins_spin.setKeyboardTracking(False)
        self.break_mins_spin.valueChanged.connect(self._emit_settings_changed)
        custom_row.addWidget(QLabel("Focus (min):"))
        custom_row.addWidget(self.focus_mins_spin)
        custom_row.addWidget(QLabel("Break (min):"))
        custom_row.addWidget(self.break_mins_spin)
        custom_row.addStretch()
        layout.addLayout(custom_row)

        ctrl_row = QHBoxLayout()
        self.start_focus_btn = QPushButton("Start Focus")
        self.start_focus_btn.setObjectName("primaryBtn")
        self.start_focus_btn.clicked.connect(
            lambda: self.focus_start_requested.emit(
                self.focus_mins_spin.value(), self.break_mins_spin.value()
            )
        )
        self.pause_focus_btn = QPushButton("Pause")
        self.pause_focus_btn.clicked.connect(self.focus_pause_toggled.emit)
        self.end_focus_btn = QPushButton("End Session")
        self.end_focus_btn.clicked.connect(self.focus_end_requested.emit)
        self.skip_break_btn = QPushButton("Skip Break")
        self.skip_break_btn.clicked.connect(self.focus_skip_break_requested.emit)
        for btn in (self.start_focus_btn, self.pause_focus_btn, self.end_focus_btn, self.skip_break_btn):
            ctrl_row.addWidget(btn)
        layout.addLayout(ctrl_row)

        hist_box = QGroupBox("Recent Focus Sessions")
        hist_layout = QVBoxLayout(hist_box)
        self.focus_history_list = QListWidget()
        hist_layout.addWidget(self.focus_history_list)
        layout.addWidget(hist_box)

        self.tabs.addTab(tab, "Focus")

    def _apply_preset(self, work_m: int, brk_m: int) -> None:
        self.focus_mins_spin.setValue(work_m)
        self.break_mins_spin.setValue(brk_m)

    def set_focus_state(
        self, snap: FocusSnapshot, recent_sessions: list[FocusSession] | None = None
    ) -> None:
        if snap.phase == FocusPhase.IDLE:
            self.focus_timer_label.setText(f"{self.focus_mins_spin.value():02d}:00")
            self.focus_phase_label.setText("Ready to work alongside your monkey")
            self.pause_focus_btn.setText("Pause")
        elif snap.phase == FocusPhase.FOCUSING:
            self.focus_timer_label.setText(format_mmss(snap.remaining_seconds))
            self.focus_phase_label.setText("Focusing — your monkey is at its desk")
            self.pause_focus_btn.setText("Pause")
        elif snap.phase == FocusPhase.PAUSED:
            self.focus_timer_label.setText(format_mmss(snap.remaining_seconds))
            self.focus_phase_label.setText("Paused — resume whenever you're ready")
            self.pause_focus_btn.setText("Resume")
        elif snap.phase == FocusPhase.BREAK:
            self.focus_timer_label.setText(format_mmss(snap.remaining_seconds))
            self.focus_phase_label.setText("Break time — take a breather")

        if recent_sessions is not None:
            self.focus_history_list.clear()
            if not recent_sessions:
                self.focus_history_list.addItem("No focus sessions recorded yet.")
            else:
                for s in recent_sessions[:15]:
                    stamp = s.started_at.strftime("%b %d %H:%M")
                    self.focus_history_list.addItem(
                        f"{stamp} — {format_duration(s.actual_seconds)} / {format_duration(s.planned_seconds)} ({s.status.value})"
                    )

    # --------------------------------------------------------------- Categories
    def _build_categories_tab(self) -> None:
        tab = QWidget()
        layout = QVBoxLayout(tab)

        obs_box = QGroupBox("Observed Apps & Sites (reclassifying updates past reports)")
        obs_layout = QVBoxLayout(obs_box)
        self.observed_table = QTableWidget(0, 2)
        self.observed_table.setHorizontalHeaderLabels(["App / Site Label", "Category"])
        self.observed_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        obs_layout.addWidget(self.observed_table)
        layout.addWidget(obs_box)

        kw_box = QGroupBox("Browser Keyword Rules (matched locally in memory; applies going forward)")
        kw_layout = QVBoxLayout(kw_box)
        add_row = QHBoxLayout()
        self.kw_pattern_input = QLineEdit()
        self.kw_pattern_input.setPlaceholderText("Keyword (e.g. youtube)")
        self.kw_label_input = QLineEdit()
        self.kw_label_input.setPlaceholderText("Label (e.g. YouTube)")
        self.kw_cat_combo = QComboBox()
        for cat in ASSIGNABLE_CATEGORIES:
            self.kw_cat_combo.addItem(cat.value, cat)
        add_kw_btn = QPushButton("Add Rule")
        add_kw_btn.clicked.connect(self._on_add_keyword_rule)
        add_row.addWidget(self.kw_pattern_input)
        add_row.addWidget(self.kw_label_input)
        add_row.addWidget(self.kw_cat_combo)
        add_row.addWidget(add_kw_btn)
        kw_layout.addLayout(add_row)

        self.rules_list = QListWidget()
        self.rules_list.setMaximumHeight(110)
        kw_layout.addWidget(self.rules_list)
        del_rule_btn = QPushButton("Delete Selected Rule")
        del_rule_btn.clicked.connect(self._on_delete_selected_rule)
        kw_layout.addWidget(del_rule_btn)
        layout.addWidget(kw_box)

        excl_box = QGroupBox("Excluded Applications (never tracked)")
        excl_layout = QVBoxLayout(excl_box)
        ex_row = QHBoxLayout()
        self.exclude_input = QLineEdit()
        self.exclude_input.setPlaceholderText("Process name (e.g. keepass.exe)")
        ex_add_btn = QPushButton("Exclude App")
        ex_add_btn.clicked.connect(self._on_exclude_app)
        ex_rem_btn = QPushButton("Remove Selected")
        ex_rem_btn.clicked.connect(self._on_unexclude_selected)
        ex_row.addWidget(self.exclude_input)
        ex_row.addWidget(ex_add_btn)
        ex_row.addWidget(ex_rem_btn)
        excl_layout.addLayout(ex_row)
        self.excluded_list = QListWidget()
        self.excluded_list.setMaximumHeight(90)
        excl_layout.addWidget(self.excluded_list)
        layout.addWidget(excl_box)

        self.tabs.addTab(tab, "Categories")

    def set_categories_data(
        self,
        observed: list[tuple[str, Category]],
        rules: list[ClassificationRule],
        excluded: set[str],
    ) -> None:
        self.observed_table.setRowCount(len(observed))
        for row_idx, (label, cat) in enumerate(observed):
            item = QTableWidgetItem(label)
            item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            self.observed_table.setItem(row_idx, 0, item)

            combo = QComboBox()
            for c in ASSIGNABLE_CATEGORIES:
                combo.addItem(c.value, c)
            combo.setCurrentText(cat.value)
            combo.currentIndexChanged.connect(
                lambda _i, lbl=label, cb=combo: self.reclassify_requested.emit(lbl, cb.currentData())
            )
            self.observed_table.setCellWidget(row_idx, 1, combo)

        self.rules_list.clear()
        self._rule_ids: list[int] = []
        for rule in rules:
            if rule.match_type == "browser_keyword" and rule.id is not None:
                self.rules_list.addItem(f"'{rule.pattern}' -> {rule.label} [{rule.category.value}]")
                self._rule_ids.append(rule.id)

        self.excluded_list.clear()
        for proc in sorted(excluded):
            self.excluded_list.addItem(proc)

    def _on_add_keyword_rule(self) -> None:
        pattern = self.kw_pattern_input.text().strip()
        label = self.kw_label_input.text().strip()
        if not pattern or not label:
            return
        cat = self.kw_cat_combo.currentData()
        self.add_keyword_rule_requested.emit(pattern, label, cat)
        self.kw_pattern_input.clear()
        self.kw_label_input.clear()

    def _on_delete_selected_rule(self) -> None:
        row = self.rules_list.currentRow()
        if 0 <= row < len(getattr(self, "_rule_ids", [])):
            self.delete_rule_requested.emit(self._rule_ids[row])

    def _on_exclude_app(self) -> None:
        proc = self.exclude_input.text().strip()
        if not proc:
            return
        dlg = _ExcludeConfirmDialog(proc, self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self.exclude_app_requested.emit(proc, dlg.delete_history_cb.isChecked())
            self.exclude_input.clear()

    def _on_unexclude_selected(self) -> None:
        item = self.excluded_list.currentItem()
        if item is not None:
            self.unexclude_app_requested.emit(item.text())

    # ----------------------------------------------------------------- Settings
    def _build_settings_tab(self) -> None:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        form = QFormLayout()

        self.scale_combo = QComboBox()
        for sc in (2, 3, 4):
            self.scale_combo.addItem(f"{sc}x ({sc * 32}px)", sc)
        self.scale_combo.currentIndexChanged.connect(self._emit_settings_changed)

        self.palette_combo = QComboBox()
        for name in PALETTES:
            self.palette_combo.addItem(name.title(), name)
        self.palette_combo.currentIndexChanged.connect(self._emit_settings_changed)

        self.wandering_cb = QCheckBox("Allow monkey to wander around desktop")
        self.wandering_cb.toggled.connect(self._emit_settings_changed)

        self.calm_cb = QCheckBox("Calm mode (fewer idle movements)")
        self.calm_cb.toggled.connect(self._emit_settings_changed)

        self.sound_cb = QCheckBox("Subtle retro sound effects")
        self.sound_cb.toggled.connect(self._emit_settings_changed)

        self.notif_cb = QCheckBox("Gentle tray notification when focus finishes")
        self.notif_cb.toggled.connect(self._emit_settings_changed)

        self.browser_kw_cb = QCheckBox("Match browser window titles locally against keyword list")
        self.browser_kw_cb.toggled.connect(self._emit_settings_changed)

        self.idle_spin = QSpinBox()
        self.idle_spin.setRange(60, 3600)
        self.idle_spin.setSuffix(" sec")
        self.idle_spin.setKeyboardTracking(False)
        self.idle_spin.valueChanged.connect(self._emit_settings_changed)

        form.addRow("Monkey Size:", self.scale_combo)
        form.addRow("Monkey Palette:", self.palette_combo)
        form.addRow("Movement:", self.wandering_cb)
        form.addRow("Animation Pace:", self.calm_cb)
        form.addRow("Audio:", self.sound_cb)
        form.addRow("Notifications:", self.notif_cb)
        form.addRow("Browser Privacy:", self.browser_kw_cb)
        form.addRow("Idle Threshold:", self.idle_spin)
        layout.addLayout(form)

        layout.addStretch()
        clear_btn = QPushButton("Clear All Local Activity History")
        clear_btn.clicked.connect(self._on_clear_history)
        layout.addWidget(clear_btn)

        self.tabs.addTab(tab, "Settings")

    def set_settings(self, settings: AppSettings) -> None:
        self._loading_settings = True
        self._settings = settings
        idx_scale = self.scale_combo.findData(settings.scale)
        if idx_scale >= 0:
            self.scale_combo.setCurrentIndex(idx_scale)
        idx_pal = self.palette_combo.findData(settings.palette)
        if idx_pal >= 0:
            self.palette_combo.setCurrentIndex(idx_pal)
        self.wandering_cb.setChecked(settings.allow_wandering)
        self.calm_cb.setChecked(settings.calm_mode)
        self.sound_cb.setChecked(settings.sound_enabled)
        self.notif_cb.setChecked(settings.notifications_enabled)
        self.browser_kw_cb.setChecked(settings.browser_keyword_matching)
        self.idle_spin.setValue(settings.idle_threshold_seconds)
        self.focus_mins_spin.setValue(settings.default_focus_minutes)
        self.break_mins_spin.setValue(settings.default_break_minutes)
        self._loading_settings = False

    def _emit_settings_changed(self) -> None:
        if self._loading_settings:
            return
        updated = AppSettings(
            scale=int(self.scale_combo.currentData() or 3),
            palette=str(self.palette_combo.currentData() or "moss"),
            allow_wandering=self.wandering_cb.isChecked(),
            calm_mode=self.calm_cb.isChecked(),
            sound_enabled=self.sound_cb.isChecked(),
            notifications_enabled=self.notif_cb.isChecked(),
            browser_keyword_matching=self.browser_kw_cb.isChecked(),
            idle_threshold_seconds=self.idle_spin.value(),
            poll_interval_seconds=self._settings.poll_interval_seconds,
            tracking_paused=self._settings.tracking_paused,
            monkey_x=self._settings.monkey_x,
            monkey_y=self._settings.monkey_y,
            default_focus_minutes=self.focus_mins_spin.value(),
            default_break_minutes=self.break_mins_spin.value(),
        )
        self._settings = updated
        self.settings_changed.emit(updated)

    def _on_clear_history(self) -> None:
        reply = QMessageBox.question(
            self,
            "Clear Activity History",
            "Delete all locally recorded activity spans? Focus sessions and rules will be kept.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.clear_history_requested.emit()

    def show_tab(self, index: int) -> None:
        self.tabs.setCurrentIndex(index)
        self.show()
        self.raise_()
        self.activateWindow()
