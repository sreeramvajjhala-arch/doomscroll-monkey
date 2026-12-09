import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from doomscroll_monkey.core.focus import FocusSnapshot
from doomscroll_monkey.core.models import AnimationName, FocusPhase, Mood
from doomscroll_monkey.ui.monkey_widget import MonkeyWidget
from doomscroll_monkey.ui.quick_popover import QuickPopover
from doomscroll_monkey.ui.sprite_renderer import SpriteRenderer


def _app():
    return QApplication.instance() or QApplication([])


def test_sprite_renderer_outputs_exact_integer_scaled_pixmap():
    _app()
    renderer = SpriteRenderer()
    pm = renderer.render_frame(AnimationName.IDLE_BREATHE, 0, Mood.HAPPY, "moss", scale=3)
    assert (pm.width(), pm.height()) == (96, 96)
    pm_flipped = renderer.render_frame(AnimationName.WALK, 1, Mood.CURIOUS, "ember", scale=2, facing_left=True)
    assert (pm_flipped.width(), pm_flipped.height()) == (64, 64)


def test_monkey_widget_clamps_offscreen_position_into_work_area():
    _app()
    widget = MonkeyWidget(SpriteRenderer())
    assert bool(widget.windowFlags() & Qt.WindowType.FramelessWindowHint)
    assert bool(widget.windowFlags() & Qt.WindowType.WindowStaysOnTopHint)
    cx, cy = widget.clamp_to_screens(-9999, 99999)
    area = widget.current_work_area()
    assert area.x <= cx <= area.x + area.width
    assert area.y <= cy <= area.y + area.height


def test_quick_popover_updates_mood_and_focus_labels():
    _app()
    pop = QuickPopover()
    pop.update_state(
        Mood.FOCUSED,
        "Working beside you",
        FocusSnapshot(FocusPhase.FOCUSING, 900, 1500, 600, 5),
        False,
    )
    assert "Focused" in pop.mood_label.text()
    assert "15:00" in pop.focus_status_label.text()
