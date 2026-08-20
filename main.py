"""
Main Entrypoint: Launch the PySide6 Desktop Application.
Usage: uv run python main.py
"""

import multiprocessing
import sys

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from src.gui import WhisperLabApp, apply_theme, create_splash, finish_splash


def main():
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )
    app = QApplication(sys.argv)
    apply_theme(app)
    splash = create_splash(app)
    window = WhisperLabApp()
    window.show()
    finish_splash(app, splash, window)

    try:
        import pyi_splash

        pyi_splash.close()
    except ImportError:
        pass

    sys.exit(app.exec())


if __name__ == "__main__":
    multiprocessing.freeze_support()
    main()
