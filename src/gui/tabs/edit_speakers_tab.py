"""
Tab: Nachträgliche Sprecher-Bearbeitung für gespeicherte Transkripte (PySide6).
"""

import os

from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from src.gui.i18n import t
from src.gui.search_highlighter import SearchHighlighter
from src.gui.theme import OBJ_MUTED, OBJ_PRIMARY, restyle
from src.utils import apply_speaker_names, extract_speaker_labels, format_transcript
from src.utils.config import load_config
from src.utils.search_helper import find_matches, next_match_index


def _card(parent: QWidget) -> QFrame:
    """Creates a QSS-styled card frame."""
    frame = QFrame(parent)
    frame.setObjectName("cardFrame")
    return frame


def _button(
    parent: QWidget, text: str, object_name: str = "", on_click=None
) -> QPushButton:
    btn = QPushButton(text, parent)
    if object_name:
        btn.setObjectName(object_name)
    if on_click is not None:
        btn.clicked.connect(on_click)
    return btn


class EditSpeakersTab(QWidget):
    """Edit speakers of saved transcripts: load, search, rename, save."""

    def __init__(self, app_instance):
        super().__init__()
        self.app = app_instance
        self._match_ranges = []
        self._active_match = -1
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)

        lbl_title = QLabel(t("es_title"), self)
        lbl_title.setObjectName("headerLabel")
        layout.addWidget(lbl_title)

        # File selector card
        frame_file = _card(self)
        row_file = QHBoxLayout(frame_file)
        row_file.setContentsMargins(8, 8, 8, 8)
        row_file.addWidget(
            _button(frame_file, t("es_btn_load"), on_click=self._load_file)
        )
        self.lbl_file = QLabel(t("es_no_file"), frame_file)
        self.lbl_file.setObjectName(OBJ_MUTED)
        row_file.addWidget(self.lbl_file, 1)
        layout.addWidget(frame_file)

        # Search bar card
        frame_search = _card(self)
        row_search = QHBoxLayout(frame_search)
        row_search.setContentsMargins(8, 6, 8, 6)
        row_search.addWidget(QLabel(t("common_search_label"), frame_search))

        self.ent_search = QLineEdit(frame_search)
        self.ent_search.setPlaceholderText(t("common_search_placeholder"))
        self.ent_search.setFixedWidth(220)
        self.ent_search.textChanged.connect(self._search_text)
        self.ent_search.returnPressed.connect(lambda: self._jump_search_match(1))
        QShortcut(
            QKeySequence("Shift+Return"),
            self.ent_search,
            activated=lambda: self._jump_search_match(-1),
        )
        row_search.addWidget(self.ent_search)

        self.btn_search_prev = _button(
            frame_search,
            t("common_btn_search_prev"),
            on_click=lambda: self._jump_search_match(-1),
        )
        self.btn_search_prev.setFixedWidth(84)
        row_search.addWidget(self.btn_search_prev)

        self.btn_search_next = _button(
            frame_search,
            t("common_btn_search_next"),
            on_click=lambda: self._jump_search_match(1),
        )
        self.btn_search_next.setFixedWidth(84)
        row_search.addWidget(self.btn_search_next)

        self.lbl_search_count = QLabel("", frame_search)
        self.lbl_search_count.setObjectName(OBJ_MUTED)
        row_search.addWidget(self.lbl_search_count)
        row_search.addStretch(1)
        layout.addWidget(frame_search)

        # Text output box
        self.txt_output = QPlainTextEdit(self)
        self._highlighter = SearchHighlighter(self.txt_output.document())
        layout.addWidget(self.txt_output, 1)

        # Action bar under text box
        frame_buttons = _card(self)
        row_buttons = QHBoxLayout(frame_buttons)
        row_buttons.setContentsMargins(8, 8, 8, 8)
        row_buttons.addWidget(
            _button(frame_buttons, t("common_btn_format"), on_click=self._format_text)
        )
        row_buttons.addWidget(
            _button(
                frame_buttons,
                t("common_btn_rename_speakers"),
                on_click=self._rename_speakers,
            )
        )
        row_buttons.addWidget(
            _button(frame_buttons, t("common_btn_copy"), on_click=self._copy_text)
        )
        row_buttons.addWidget(
            _button(frame_buttons, t("es_btn_save"), OBJ_PRIMARY, self._save_text)
        )
        row_buttons.addStretch(1)
        layout.addWidget(frame_buttons)

    def _load_file(self):
        default_out_dir = os.path.abspath(os.path.join("data", "output"))
        initial_dir = load_config().get("custom_output_dir", default_out_dir)
        filename, _ = QFileDialog.getOpenFileName(
            self,
            t("es_load_dialog_title"),
            initial_dir if os.path.exists(initial_dir) else default_out_dir,
            "Textdatei (*.txt);;Alle Dateien (*.*)",
        )
        if not filename:
            return
        with open(filename, "r", encoding="utf-8") as f:
            content = f.read()
        self.txt_output.setPlainText(content)
        self.lbl_file.setText(os.path.basename(filename))
        restyle(self.lbl_file, "headerLabel")

    # ---- Search (Plan 013 parity: amber all, indigo active) ----

    def _search_text(self):
        """Highlights all query matches and activates the first one."""
        query = self.ent_search.text().strip()
        content = self.txt_output.toPlainText()
        if not query:
            self._match_ranges = []
            self._active_match = -1
            self._highlighter.set_matches([], -1)
            self.lbl_search_count.setText("")
            return
        self._match_ranges = find_matches(content, query)
        if not self._match_ranges:
            self._active_match = -1
            self._highlighter.set_matches([], -1)
            self.lbl_search_count.setText(t("common_search_no_match"))
            return
        self._active_match = 0
        self._highlighter.set_matches(self._match_ranges, 0)
        self.lbl_search_count.setText(
            t("common_search_match_fmt").format(
                current=self._active_match + 1, total=len(self._match_ranges)
            )
        )
        self._scroll_to(self._match_ranges[0][0])

    def _jump_search_match(self, direction):
        """Steps to the next (1) or previous (-1) match with wraparound and scrolls to it."""
        if not self._match_ranges:
            return
        self._active_match = next_match_index(
            self._active_match, len(self._match_ranges), direction
        )
        self._highlighter.set_matches(self._match_ranges, self._active_match)
        start, _ = self._match_ranges[self._active_match]
        self._scroll_to(start)
        self.lbl_search_count.setText(
            t("common_search_match_fmt").format(
                current=self._active_match + 1, total=len(self._match_ranges)
            )
        )

    def _scroll_to(self, pos: int):
        cursor = self.txt_output.textCursor()
        cursor.setPosition(pos)
        self.txt_output.setTextCursor(cursor)
        self.txt_output.centerCursor()

    # ---- Text actions ----

    def _format_text(self):
        self.txt_output.setPlainText(format_transcript(self.txt_output.toPlainText()))

    def _copy_text(self):
        text = self.txt_output.toPlainText().strip()
        if text:
            QApplication.clipboard().setText(text)
            QMessageBox.information(self, t("common_copied"), t("common_copied_msg"))

    def _rename_speakers(self):
        text = self.txt_output.toPlainText()
        labels = extract_speaker_labels(text)
        if not labels:
            QMessageBox.information(
                self, t("common_hint"), t("common_no_speaker_labels")
            )
            return

        dialog = QDialog(self)
        dialog.setWindowTitle(t("common_rename_dialog_title"))
        dlg_layout = QVBoxLayout(dialog)
        entries = {}
        for label in labels:
            row = QHBoxLayout()
            lbl = QLabel(label, dialog)
            lbl.setFixedWidth(110)
            row.addWidget(lbl)
            entry = QLineEdit(dialog)
            entry.setPlaceholderText(t("common_rename_entry_placeholder"))
            row.addWidget(entry, 1)
            dlg_layout.addLayout(row)
            entries[label] = entry

        btn_row = QHBoxLayout()
        btn_cancel = _button(dialog, t("common_cancel"), on_click=dialog.reject)
        btn_row.addStretch(1)
        btn_row.addWidget(btn_cancel)
        btn_ok = _button(dialog, t("common_apply"), OBJ_PRIMARY, dialog.accept)
        btn_row.addWidget(btn_ok)
        dlg_layout.addLayout(btn_row)

        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        mapping = {
            label: entry.text().strip()
            for label, entry in entries.items()
            if entry.text().strip()
        }
        if mapping:
            self.txt_output.setPlainText(
                apply_speaker_names(self.txt_output.toPlainText(), mapping)
            )

    def _save_text(self):
        text = self.txt_output.toPlainText().strip()
        if not text:
            QMessageBox.warning(self, t("common_hint"), t("common_nothing_to_save"))
            return
        default_out_dir = os.path.abspath(os.path.join("data", "output"))
        initial_dir = load_config().get("custom_output_dir", default_out_dir)
        filename, _ = QFileDialog.getSaveFileName(
            self,
            t("es_save_dialog_title"),
            initial_dir if os.path.exists(initial_dir) else default_out_dir,
            "Textdatei (*.txt);;Alle Dateien (*.*)",
        )
        if filename:
            with open(filename, "w", encoding="utf-8") as f:
                f.write(text)
            QMessageBox.information(
                self, t("common_saved"), t("common_saved_msg_fmt").format(path=filename)
            )
