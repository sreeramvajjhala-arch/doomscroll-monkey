"""Compact pixel-styled quick popover anchored near the dragon."""

from __future__ import annotations

from PySide6.QtCore import QRect, Qt, Signal
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from doomscroll_dragon.core.focus import FocusSnapshot
from doomscroll_dragon.core.models import FocusPhase, Mood
from doomscroll_dragon.ui.theme import PIXEL_QSS, format_mmss


class QuickPopover(QWidget):
    """Lightweight popup card showing mood, quick focus controls, and tracking toggle."""

    start_focus_requested = Signal()
    toggle_pause_focus_requested = Signal()
    toggle_tracking_requested = Signal()
    open_reports_requested = Signal()
    pet_requested = Signal()

    def __init__(self) -> None:
        super().__init__(None)
        self.setWindowFlags(Qt.WindowType.Popup | Qt.WindowType.FramelessWindowHint)
        self.setStyleSheet(PIXEL_QSS)
        self.setFixedWidth(250)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)

        self.mood_label = QLabel("Mood: Relaxed")
        self.mood_label.setStyleSheet("font-size: 13px; font-weight: bold; color: #8FD4A4;")
        self.reason_label = QLabel("Hanging out on your desktop")
        self.reason_label.setWordWrap(True)
        self.reason_label.setStyleSheet("color: #C7C1B5;")

        self.focus_status_label = QLabel("Focus: Ready")
        self.focus_status_label.setStyleSheet("color: #EDE8DC;")

        row1 = QHBoxLayout()
        self.focus_btn = QPushButton("Start Focus")
        self.focus_btn.setObjectName("primaryBtn")
        self.focus_btn.clicked.connect(self._on_focus_btn)
        self.pet_btn = QPushButton("Pet")
        self.pet_btn.clicked.connect(self.pet_requested.emit)
        row1.addWidget(self.focus_btn)
        row1.addWidget(self.pet_btn)

        row2 = QHBoxLayout()
        self.tracking_btn = QPushButton("Pause Tracking")
        self.tracking_btn.clicked.connect(self.toggle_tracking_requested.emit)
        self.reports_btn = QPushButton("Reports")
        self.reports_btn.clicked.connect(self._on_reports)
        row2.addWidget(self.tracking_btn)
        row2.addWidget(self.reports_btn)

        layout.addWidget(self.mood_label)
        layout.addWidget(self.reason_label)
        layout.addWidget(self.focus_status_label)
        layout.addLayout(row1)
        layout.addLayout(row2)

        self._focus_phase = FocusPhase.IDLE

    def update_state(
        self,
        mood: Mood,
        mood_reason: str,
        focus: FocusSnapshot,
        tracking_paused: bool,
    ) -> None:
        self._focus_phase = focus.phase
        self.mood_label.setText(f"Mood: {mood.value}")
        self.reason_label.setText(mood_reason)

        if focus.phase == FocusPhase.FOCUSING:
            self.focus_status_label.setText(f"Focusing: {format_mmss(focus.remaining_seconds)}")
            self.focus_btn.setText("Pause Focus")
        elif focus.phase == FocusPhase.PAUSED:
            self.focus_status_label.setText(f"Paused: {format_mmss(focus.remaining_seconds)}")
            self.focus_btn.setText("Resume Focus")
        elif focus.phase == FocusPhase.BREAK:
            self.focus_status_label.setText(f"Break: {format_mmss(focus.remaining_seconds)}")
            self.focus_btn.setText("Open Focus")
        else:
            self.focus_status_label.setText("Focus: Ready")
            self.focus_btn.setText("Start Focus")

        self.tracking_btn.setText("Resume Tracking" if tracking_paused else "Pause Tracking")

    def show_near(self, anchor_rect: QRect) -> None:
        self.adjustSize()
        screen = QGuiApplication.screenAt(anchor_rect.center()) or QGuiApplication.primaryScreen()
        x = anchor_rect.left()
        y = anchor_rect.top() - self.height() - 8
        if screen is not None:
            geo = screen.availableGeometry()
            if y < geo.top():
                y = anchor_rect.bottom() + 8
            x = max(geo.left(), min(geo.right() - self.width(), x))
            y = max(geo.top(), min(geo.bottom() - self.height(), y))
        self.move(x, y)
        self.show()

    def _on_focus_btn(self) -> None:
        if self._focus_phase in {FocusPhase.FOCUSING, FocusPhase.PAUSED}:
            self.toggle_pause_focus_requested.emit()
        else:
            self.start_focus_requested.emit()

    def _on_reports(self) -> None:
        self.hide()
        self.open_reports_requested.emit()
