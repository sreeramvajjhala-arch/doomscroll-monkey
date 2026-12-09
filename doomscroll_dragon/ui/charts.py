"""Custom QPainter pixel-styled charts for daily category breakdown and 7-day trend."""

from __future__ import annotations

from PySide6.QtCore import QRect, Qt
from PySide6.QtGui import QColor, QPainter, QPaintEvent, QPen
from PySide6.QtWidgets import QWidget

from doomscroll_dragon.core.models import Category, DailyTrendPoint
from doomscroll_dragon.ui.theme import CATEGORY_COLORS, format_duration

ACTIVE_CATEGORIES: tuple[Category, ...] = (
    Category.WORK,
    Category.LEARNING,
    Category.CREATIVE,
    Category.ENTERTAINMENT,
    Category.SOCIAL,
    Category.UNKNOWN,
)


class CategoryBarChartWidget(QWidget):
    """Horizontal pixel-styled bar chart showing time spent per activity category."""

    def __init__(self) -> None:
        super().__init__()
        self._data: dict[Category, int] = {}
        self.setMinimumHeight(170)

    def set_data(self, category_seconds: dict[Category, int]) -> None:
        self._data = dict(category_seconds)
        self.update()

    def paintEvent(self, event: QPaintEvent) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, False)

        rect = self.rect()
        painter.fillRect(rect, QColor("#191D21"))
        painter.setPen(QPen(QColor("#3C464F"), 2))
        painter.drawRect(rect.adjusted(1, 1, -1, -1))

        total = sum(self._data.get(c, 0) for c in ACTIVE_CATEGORIES)
        if total <= 0:
            painter.setPen(QColor("#9EA5AE"))
            painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, "No activity recorded yet for this period.")
            return

        margin_x = 12
        margin_y = 12
        label_w = 108
        value_w = 88
        bar_area_w = max(40, rect.width() - margin_x * 2 - label_w - value_w)
        row_h = max(20, (rect.height() - margin_y * 2) // len(ACTIVE_CATEGORIES))

        for idx, cat in enumerate(ACTIVE_CATEGORIES):
            secs = self._data.get(cat, 0)
            y = margin_y + idx * row_h

            painter.setPen(QColor("#DDD6C8"))
            painter.drawText(
                QRect(margin_x, y, label_w - 6, row_h),
                Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
                cat.value,
            )

            track_rect = QRect(margin_x + label_w, y + 4, bar_area_w, max(10, row_h - 8))
            painter.fillRect(track_rect, QColor("#252B31"))

            if secs > 0:
                fill_w = max(4, int(bar_area_w * (secs / total)))
                fill_rect = QRect(track_rect.x(), track_rect.y(), fill_w, track_rect.height())
                painter.fillRect(fill_rect, QColor(CATEGORY_COLORS[cat]))
                painter.setPen(QColor("#14171A"))
                painter.drawRect(fill_rect)

            pct = int(round((secs / total) * 100)) if total else 0
            val_text = f"{format_duration(secs)} ({pct}%)" if secs > 0 else "0m"
            painter.setPen(QColor("#C6BFB2"))
            painter.drawText(
                QRect(rect.width() - margin_x - value_w, y, value_w, row_h),
                Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight,
                val_text,
            )


class WeeklyTrendChartWidget(QWidget):
    """7-day stacked pixel column chart showing honest daily totals across categories."""

    def __init__(self) -> None:
        super().__init__()
        self._trend: list[DailyTrendPoint] = []
        self.setMinimumHeight(170)

    def set_data(self, trend: list[DailyTrendPoint]) -> None:
        self._trend = list(trend)
        self.update()

    def paintEvent(self, event: QPaintEvent) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, False)

        rect = self.rect()
        painter.fillRect(rect, QColor("#191D21"))
        painter.setPen(QPen(QColor("#3C464F"), 2))
        painter.drawRect(rect.adjusted(1, 1, -1, -1))

        if not self._trend or all(pt.total_active_seconds <= 0 for pt in self._trend):
            painter.setPen(QColor("#9EA5AE"))
            painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, "No weekly trend data yet.")
            return

        max_secs = max(pt.total_active_seconds for pt in self._trend)
        pad_l, pad_r, pad_t, pad_b = 16, 16, 22, 28
        plot_w = max(70, rect.width() - pad_l - pad_r)
        plot_h = max(40, rect.height() - pad_t - pad_b)
        col_slot = plot_w / len(self._trend)
        bar_w = max(14, int(col_slot * 0.56))

        baseline_y = pad_t + plot_h
        painter.setPen(QColor("#3C464F"))
        painter.drawLine(pad_l, baseline_y, rect.width() - pad_r, baseline_y)

        for idx, pt in enumerate(self._trend):
            cx = int(pad_l + idx * col_slot + col_slot / 2)
            x = cx - bar_w // 2

            # Day label
            painter.setPen(QColor("#C6BFB2"))
            painter.drawText(
                QRect(int(pad_l + idx * col_slot), baseline_y + 4, int(col_slot), 20),
                Qt.AlignmentFlag.AlignCenter,
                pt.day.strftime("%a"),
            )

            if pt.total_active_seconds <= 0:
                continue

            cur_bottom = baseline_y
            for cat in ACTIVE_CATEGORIES:
                secs = pt.category_seconds.get(cat, 0)
                if secs <= 0:
                    continue
                seg_h = max(2, int(round(plot_h * (secs / max_secs))))
                seg_top = max(pad_t, cur_bottom - seg_h)
                seg_rect = QRect(x, seg_top, bar_w, cur_bottom - seg_top)
                painter.fillRect(seg_rect, QColor(CATEGORY_COLORS[cat]))
                cur_bottom = seg_top

            painter.setPen(QColor("#EDE8DC"))
            painter.drawText(
                QRect(int(pad_l + idx * col_slot), max(2, cur_bottom - 16), int(col_slot), 14),
                Qt.AlignmentFlag.AlignCenter,
                format_duration(pt.total_active_seconds),
            )
