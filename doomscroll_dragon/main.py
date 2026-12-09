"""Entry point for launching Doomscroll Dragon on Windows desktop."""

from __future__ import annotations

import sys

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from doomscroll_dragon.app import DoomscrollDragonApp


def main() -> int:
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )
    qt_app = QApplication(sys.argv)
    qt_app.setApplicationName("Doomscroll Dragon")
    qt_app.setQuitOnLastWindowClosed(False)

    companion = DoomscrollDragonApp()
    qt_app.aboutToQuit.connect(companion.shutdown)
    companion.start()
    return qt_app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
