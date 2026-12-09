import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from datetime import date

from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QApplication

from doomscroll_monkey.core.models import (
    AppSettings,
    Category,
    DailyReport,
    DailyTrendPoint,
    FocusSummary,
)
from doomscroll_monkey.ui.charts import CategoryBarChartWidget, WeeklyTrendChartWidget
from doomscroll_monkey.ui.main_window import MainWindow


def _app():
    return QApplication.instance() or QApplication([])


def test_charts_paint_cleanly_for_empty_and_populated_data():
    _app()
    cat_chart = CategoryBarChartWidget()
    cat_chart.resize(400, 180)
    cat_chart.set_data({})
    pm1 = QPixmap(cat_chart.size())
    cat_chart.render(pm1)
    assert not pm1.isNull()

    cat_chart.set_data({Category.WORK: 3600, Category.LEARNING: 1800})
    cat_chart.render(pm1)

    week_chart = WeeklyTrendChartWidget()
    week_chart.resize(420, 180)
    week_chart.set_data(
        [
            DailyTrendPoint(
                date(2026, 12, d),
                1200 if d % 2 else 0,
                {Category.WORK: 1200} if d % 2 else {},
            )
            for d in range(3, 10)
        ]
    )
    pm2 = QPixmap(week_chart.size())
    week_chart.render(pm2)
    assert not pm2.isNull()


def test_main_window_has_all_four_tabs_and_displays_report():
    _app()
    win = MainWindow()
    assert win.tabs.count() == 4
    win.set_settings(AppSettings())
    report = DailyReport(
        day=date(2026, 12, 9),
        total_active_seconds=3600,
        category_seconds={Category.WORK: 3600},
        work_learning_seconds=3600,
        entertainment_social_seconds=0,
        top_apps=[("Code.exe", 3600)],
        focus=FocusSummary(1, 0, 1500, 1500, []),
    )
    win.set_daily_report(report)
    assert "1h 0m" in win.total_active_label.text()
