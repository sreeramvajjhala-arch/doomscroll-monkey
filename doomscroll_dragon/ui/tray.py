"""System tray icon and menu for unobtrusive access to Doomscroll Dragon."""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtGui import QAction, QIcon
from PySide6.QtWidgets import QMenu, QSystemTrayIcon


class DragonTrayIcon(QSystemTrayIcon):
    """System tray controller for showing/hiding the dragon and opening companion views."""

    toggle_dragon_requested = Signal()
    start_focus_requested = Signal()
    toggle_tracking_requested = Signal()
    open_reports_requested = Signal()
    open_settings_requested = Signal()
    quit_requested = Signal()

    def __init__(self, icon: QIcon) -> None:
        super().__init__(icon)
        self.setToolTip("Doomscroll Dragon")

        menu = QMenu()
        self.toggle_dragon_action = QAction("Hide / Show Dragon", menu)
        self.toggle_dragon_action.triggered.connect(self.toggle_dragon_requested.emit)

        self.start_focus_action = QAction("Start Focus Session", menu)
        self.start_focus_action.triggered.connect(self.start_focus_requested.emit)

        self.toggle_tracking_action = QAction("Pause Tracking", menu)
        self.toggle_tracking_action.triggered.connect(self.toggle_tracking_requested.emit)

        self.reports_action = QAction("Reports & Companion", menu)
        self.reports_action.triggered.connect(self.open_reports_requested.emit)

        self.settings_action = QAction("Settings", menu)
        self.settings_action.triggered.connect(self.open_settings_requested.emit)

        self.quit_action = QAction("Quit", menu)
        self.quit_action.triggered.connect(self.quit_requested.emit)

        menu.addAction(self.toggle_dragon_action)
        menu.addAction(self.start_focus_action)
        menu.addAction(self.toggle_tracking_action)
        menu.addSeparator()
        menu.addAction(self.reports_action)
        menu.addAction(self.settings_action)
        menu.addSeparator()
        menu.addAction(self.quit_action)
        self.setContextMenu(menu)

        self.activated.connect(self._on_activated)

    def set_tracking_paused(self, paused: bool) -> None:
        self.toggle_tracking_action.setText("Resume Tracking" if paused else "Pause Tracking")

    def _on_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            self.open_reports_requested.emit()
