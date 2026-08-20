"""
Custom QSplashScreen module for WhisperLabApp.

Provides a clean, instant dark-themed splash screen painted on a QPixmap
during application startup matching the speech_agent_control architecture.
"""

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPixmap
from PySide6.QtWidgets import QApplication, QSplashScreen


class SplashScreen(QSplashScreen):
    """Frameless dark slate splash screen displaying title and startup message."""

    def __init__(self):
        pixmap = QPixmap(QSize(420, 220))
        pixmap.fill(QColor("#0F172A"))  # Slate-900

        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Title text
        title_font = QFont("Segoe UI", 16)
        title_font.setBold(True)
        painter.setFont(title_font)
        painter.setPen(QColor("#F8FAFC"))  # Slate-50
        painter.drawText(30, 70, "Whisper Lab Desktop App")

        # Status / loading text
        sub_font = QFont("Segoe UI", 10)
        painter.setFont(sub_font)
        painter.setPen(QColor("#94A3B8"))  # Slate-400
        painter.drawText(30, 115, "Wird gestartet... Bitte warten")

        # Accent indicator bar (Sky-400)
        painter.setBrush(QColor("#38BDF8"))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(30, 155, 360, 4, 2, 2)

        painter.end()

        super().__init__(pixmap, Qt.WindowType.WindowStaysOnTopHint)


def create_splash(app: QApplication = None) -> SplashScreen:
    """Creates the splash, shows it and switches to the busy cursor."""
    if app is not None:
        app.setOverrideCursor(Qt.CursorShape.WaitCursor)
    splash = SplashScreen()
    splash.show()
    if app is not None:
        app.processEvents()
    return splash


def finish_splash(app: QApplication = None, splash: QSplashScreen = None, window=None) -> None:
    """Hides the splash screen (via finish when window is ready) and restores the cursor."""
    if splash is not None:
        if window is not None:
            splash.finish(window)
        else:
            splash.close()
    if app is not None:
        app.restoreOverrideCursor()
