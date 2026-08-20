"""PySide6 (Qt) main window shell for the Whisper & Pyannote desktop app.
"""

import sys

from PySide6.QtWidgets import QApplication, QMainWindow, QTabWidget

from src.gui.i18n import t
from src.gui.tabs import (
    EditSpeakersTab,
    FilesTab,
    RecordTab,
    SettingsTab,
    TranscribeTab,
)
from src.gui.theme import apply_theme


class WhisperLabApp(QMainWindow):
    """Main application window hosting the five feature tabs."""

    def __init__(self):
        super().__init__()
        self.setWindowTitle(t("app_title"))
        self.resize(1020, 780)
        self.setMinimumSize(880, 680)

        self.selected_file_path = None

        self.tabview = QTabWidget(self)
        self.setCentralWidget(self.tabview)

        self.tab_transcribe_comp = TranscribeTab(self)
        self.tab_edit_speakers_comp = EditSpeakersTab(self)
        self.tab_record_comp = RecordTab(self)
        self.tab_files_comp = FilesTab(self)
        self.tab_settings_comp = SettingsTab(self)

        self.tabview.addTab(self.tab_transcribe_comp, t("app_tab_transcribe"))
        self.tabview.addTab(self.tab_edit_speakers_comp, t("app_tab_edit_speakers"))
        self.tabview.addTab(self.tab_record_comp, t("app_tab_record"))
        self.tabview.addTab(self.tab_files_comp, t("app_tab_files"))
        self.tabview.addTab(self.tab_settings_comp, t("app_tab_settings"))

    def closeEvent(self, event):
        """Cancels a running transcription worker before the window closes."""
        tab = self.tab_transcribe_comp
        if getattr(tab, "_thread", None) is not None and tab._thread.isRunning():
            if tab._worker is not None:
                tab._worker.cancel_event.set()
            tab._thread.quit()
            tab._thread.wait(3000)
        super().closeEvent(event)


if __name__ == "__main__":
    from PySide6.QtCore import Qt
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )
    app = QApplication(sys.argv)
    apply_theme(app)
    window = WhisperLabApp()
    window.show()
    sys.exit(app.exec())
