"""Frameless, transparent, always-on-top draggable desktop dragon widget."""

from __future__ import annotations

from PySide6.QtCore import QPoint, Qt, QTimer, Signal
from PySide6.QtGui import QAction, QGuiApplication, QMouseEvent, QPainter, QPaintEvent
from PySide6.QtWidgets import QApplication, QMenu, QWidget

from doomscroll_dragon.core.behavior import DragonRenderState, WorkArea
from doomscroll_dragon.core.models import AnimationName, Mood
from doomscroll_dragon.core.sprites import SPRITE_SIZE
from doomscroll_dragon.ui.sprite_renderer import SpriteRenderer


class DragonWidget(QWidget):
    """Floating pixel-art desktop dragon with drag, click popover, double-click pet, and menu."""

    clicked = Signal()
    double_clicked = Signal()
    position_changed = Signal(int, int)
    context_action = Signal(str)

    def __init__(self, renderer: SpriteRenderer, scale: int = 3, palette: str = "moss") -> None:
        super().__init__(None)
        self._renderer = renderer
        self._scale = scale
        self._palette = palette
        self._pixmap = self._renderer.render_frame(
            AnimationName.IDLE_BREATHE, 0, Mood.RELAXED, palette, scale
        )

        self._dragging = False
        self._moved_during_press = False
        self._press_global_pos = QPoint()
        self._drag_offset = QPoint()

        self._click_timer = QTimer(self)
        self._click_timer.setSingleShot(True)
        self._click_timer.timeout.connect(self.clicked.emit)

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground, True)
        self.setFixedSize(SPRITE_SIZE * scale, SPRITE_SIZE * scale)
        self.setCursor(Qt.CursorShape.OpenHandCursor)

    def update_render(self, state: DragonRenderState, palette_name: str, scale: int) -> None:
        self._palette = palette_name
        if scale != self._scale:
            self._scale = scale
            size = SPRITE_SIZE * scale
            self.setFixedSize(size, size)

        self._pixmap = self._renderer.render_frame(
            state.animation,
            state.frame_index,
            state.mood,
            palette_name,
            scale,
            facing_left=state.facing_left,
        )
        if not self._dragging:
            cx, cy = self.clamp_to_screens(state.x, state.y)
            if self.x() != cx or self.y() != cy:
                self.move(cx, cy)
        self.update()

    def current_work_area(self) -> WorkArea:
        screen = QGuiApplication.screenAt(self.geometry().center()) or QGuiApplication.primaryScreen()
        if screen is None:
            return WorkArea(0, 0, 1280, 720)
        geo = screen.availableGeometry()
        return WorkArea(geo.x(), geo.y(), geo.width(), geo.height())

    def clamp_to_screens(self, x: int, y: int) -> tuple[int, int]:
        screens = QGuiApplication.screens()
        if not screens:
            return max(0, x), max(0, y)

        target_center = QPoint(x + self.width() // 2, y + self.height() // 2)
        chosen = None
        for scr in screens:
            if scr.availableGeometry().contains(target_center):
                chosen = scr
                break
        if chosen is None:
            chosen = QGuiApplication.primaryScreen() or screens[0]

        geo = chosen.availableGeometry()
        max_x = max(geo.x(), geo.x() + geo.width() - self.width())
        max_y = max(geo.y(), geo.y() + geo.height() - self.height())
        clamped_x = max(geo.x(), min(max_x, int(x)))
        clamped_y = max(geo.y(), min(max_y, int(y)))
        return clamped_x, clamped_y

    def paintEvent(self, event: QPaintEvent) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, False)
        painter.drawPixmap(0, 0, self._pixmap)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._dragging = True
            self._moved_during_press = False
            self._press_global_pos = event.globalPosition().toPoint()
            self._drag_offset = self._press_global_pos - self.frameGeometry().topLeft()
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
            event.accept()
        elif event.button() == Qt.MouseButton.RightButton:
            self._show_context_menu(event.globalPosition().toPoint())
            event.accept()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self._dragging and (event.buttons() & Qt.MouseButton.LeftButton):
            gpos = event.globalPosition().toPoint()
            if (gpos - self._press_global_pos).manhattanLength() > 5:
                self._moved_during_press = True
            new_pos = gpos - self._drag_offset
            cx, cy = self.clamp_to_screens(new_pos.x(), new_pos.y())
            self.move(cx, cy)
            self.position_changed.emit(cx, cy)
            event.accept()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton and self._dragging:
            self._dragging = False
            self.setCursor(Qt.CursorShape.OpenHandCursor)
            if not self._moved_during_press:
                interval = QApplication.doubleClickInterval() if QApplication.instance() else 250
                self._click_timer.start(min(260, max(150, interval)))
            event.accept()

    def mouseDoubleClickEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._click_timer.stop()
            self.double_clicked.emit()
            event.accept()

    def _show_context_menu(self, global_pos: QPoint) -> None:
        menu = QMenu(self)
        actions = [
            ("Pet Dragon", "pet"),
            ("Start Focus", "start_focus"),
            ("Pause / Resume Tracking", "toggle_tracking"),
            ("Open Reports", "open_reports"),
            ("Settings", "open_settings"),
            ("Hide Dragon", "hide_dragon"),
            ("Quit", "quit"),
        ]
        for text, code in actions:
            act = QAction(text, menu)
            act.triggered.connect(lambda _checked=False, c=code: self.context_action.emit(c))
            menu.addAction(act)
        menu.exec(global_pos)
