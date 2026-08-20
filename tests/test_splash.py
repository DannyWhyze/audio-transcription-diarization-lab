"""
Unit tests for the Qt SplashScreen component.
"""

from PySide6.QtCore import Qt

from src.gui.splash import SplashScreen, create_splash, finish_splash


def test_splash_screen_init(qapp):
    splash = SplashScreen()
    assert splash.width() == 420
    assert splash.height() == 220
    splash.show()
    assert splash.isVisible()


def test_splash_stays_on_top(qapp):
    splash = SplashScreen()
    assert splash.windowFlags() & Qt.WindowType.WindowStaysOnTopHint


def test_create_and_finish_splash_sets_busy_cursor(qapp):
    splash = create_splash(qapp)
    assert splash.isVisible()
    cursor = qapp.overrideCursor()
    assert cursor is not None
    assert cursor.shape() == Qt.CursorShape.WaitCursor
    finish_splash(qapp, splash)
    assert qapp.overrideCursor() is None
