"""Shared cozy pixel-art theme, category colors, and duration formatting helpers."""

from __future__ import annotations

from doomscroll_monkey.core.models import Category

CATEGORY_COLORS: dict[Category, str] = {
    Category.WORK: "#5FA777",
    Category.LEARNING: "#5E9ED6",
    Category.CREATIVE: "#C084D4",
    Category.ENTERTAINMENT: "#E8985E",
    Category.SOCIAL: "#E07A8B",
    Category.UNKNOWN: "#8B93A0",
    Category.IDLE: "#555B66",
}


def format_duration(seconds: int) -> str:
    secs = max(0, int(seconds))
    hours, rem = divmod(secs, 3600)
    minutes = rem // 60
    if hours > 0:
        return f"{hours}h {minutes}m"
    if minutes > 0:
        return f"{minutes}m"
    return f"{secs}s"


def format_mmss(seconds: int) -> str:
    secs = max(0, int(seconds))
    mins, rem = divmod(secs, 60)
    return f"{mins:02d}:{rem:02d}"


PIXEL_QSS = """
QWidget {
    background-color: #1F2428;
    color: #EDE8DC;
    font-family: "Consolas", "Courier New", monospace;
    font-size: 12px;
}
QTabWidget::pane {
    border: 2px solid #3C464F;
    background-color: #242A2F;
    padding: 8px;
}
QTabBar::tab {
    background-color: #1A1E22;
    color: #B4B0A4;
    border: 2px solid #3C464F;
    border-bottom: none;
    padding: 6px 14px;
    margin-right: 2px;
}
QTabBar::tab:selected {
    background-color: #2C343B;
    color: #F4EFE3;
    border-color: #5FA777;
}
QPushButton {
    background-color: #2F3840;
    color: #F4EFE3;
    border: 2px solid #4E5B66;
    padding: 5px 10px;
}
QPushButton:hover {
    background-color: #3A4650;
    border-color: #78C291;
}
QPushButton:pressed {
    background-color: #262E35;
}
QPushButton#primaryBtn {
    background-color: #3D7352;
    border-color: #78C291;
}
QPushButton#primaryBtn:hover {
    background-color: #4B8A64;
}
QLineEdit, QSpinBox, QComboBox, QDateEdit {
    background-color: #191D21;
    color: #F4EFE3;
    border: 2px solid #45505A;
    padding: 4px 6px;
}
QTableWidget, QListWidget {
    background-color: #191D21;
    border: 2px solid #3C464F;
    gridline-color: #2D353C;
}
QHeaderView::section {
    background-color: #283037;
    color: #D7D1C3;
    border: 1px solid #3C464F;
    padding: 4px;
}
QGroupBox {
    border: 2px solid #3C464F;
    margin-top: 10px;
    padding-top: 8px;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 8px;
    padding: 0 4px;
    color: #8FD4A4;
}
"""
