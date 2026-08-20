"""
Tab 1: Audio & Video Transcription Tab Component (PySide6).
"""

import os
import threading
import traceback

import torch
from PySide6.QtCore import QObject, QThread, Signal
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QDialog,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QRadioButton,
    QVBoxLayout,
    QWidget,
)

from src.diarization import DiarizationEngine
from src.gui.i18n import t
from src.gui.search_highlighter import SearchHighlighter
from src.gui.theme import OBJ_DANGER, OBJ_MUTED, OBJ_PRIMARY, restyle
from src.transcription import WhisperEngine
from src.utils import (
    apply_speaker_names,
    extract_speaker_labels,
    format_transcript,
    rename_segment_speakers,
)
from src.utils.config import load_config
from src.utils.exporters import export_to_json, export_to_srt, export_to_vtt
from src.utils.search_helper import find_matches, next_match_index

MEDIA_FILTER = (
    "Media Dateien (*.mp3 *.wav *.m4a *.mp4 *.mkv *.flac *.ogg);;Alle Dateien (*.*)"
)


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


class TranscribeWorker(QObject):
    """Runs the transcription pipeline in a worker thread and reports via signals."""

    status = Signal(str)
    done = Signal(str, list, dict)
    error = Signal(str)
    finished = Signal()

    def __init__(self, mode, audio_path, target_lang, num_speakers):
        super().__init__()
        self.mode = mode
        self.audio_path = audio_path
        self.target_lang = target_lang
        self.num_speakers = num_speakers
        self.cancel_event = threading.Event()
        self.keep_vram = False
        self.diarizer = None
        self.transcriber = None

    def run(self):
        try:
            if self.mode == "diarize":
                self.status.emit(t("tr_status_step1"))
                audio_array = WhisperEngine.load_audio_ffmpeg(self.audio_path, sr=16000)
                if self.cancel_event.is_set():
                    return

                keep = self.keep_vram
                diarizer = self.diarizer if keep else None
                if diarizer is None:
                    diarizer = DiarizationEngine()
                if keep:
                    self.diarizer = diarizer
                turns = diarizer.diarize(
                    audio_array, sample_rate=16000, num_speakers=self.num_speakers
                )
                if not keep:
                    del diarizer
                    torch.cuda.empty_cache()
                if self.cancel_event.is_set():
                    return

                self.status.emit(t("tr_status_step2"))
                transcriber = self.transcriber if keep else None
                if transcriber is None:
                    transcriber = WhisperEngine()
                if keep:
                    self.transcriber = transcriber
                res = transcriber.transcribe(audio_array, language=self.target_lang)
                if not keep:
                    del transcriber
                    torch.cuda.empty_cache()
                if self.cancel_event.is_set():
                    return

                duration = res["duration_s"]
                chunks = res["chunks"]
                lines = []
                curr_spk, curr_txt, curr_s, curr_e = None, "", None, None
                segments_list = []
                for chunk in chunks:
                    txt = chunk["text"].strip()
                    if not txt:
                        continue
                    c_start, c_end = chunk["timestamp"]
                    if c_end is None:
                        c_end = duration

                    spk = "UNKNOWN"
                    overlaps = {}
                    for turn in turns:
                        ov_start = max(c_start, turn["start"])
                        ov_end = min(c_end, turn["end"])
                        if ov_start < ov_end:
                            overlaps[turn["speaker"]] = overlaps.get(
                                turn["speaker"], 0
                            ) + (ov_end - ov_start)
                    if overlaps:
                        spk = max(overlaps, key=overlaps.get)

                    segments_list.append(
                        {"start": c_start, "end": c_end, "speaker": spk, "text": txt}
                    )

                    if spk == curr_spk:
                        curr_txt += " " + txt
                        curr_e = c_end
                    else:
                        if curr_spk is not None:
                            lines.append(
                                f"[{curr_s:05.1f}s - {curr_e:05.1f}s] {curr_spk}: {curr_txt}"
                            )
                        curr_spk, curr_s, curr_e, curr_txt = spk, c_start, c_end, txt

                if curr_spk is not None:
                    lines.append(
                        f"[{curr_s:05.1f}s - {curr_e:05.1f}s] {curr_spk}: {curr_txt}"
                    )

                self.done.emit(
                    "\n".join(lines),
                    segments_list,
                    {"file": os.path.basename(self.audio_path), "duration_s": duration},
                )
            else:
                self.status.emit(t("tr_status_whisper_only"))
                audio_array = WhisperEngine.load_audio_ffmpeg(self.audio_path, sr=16000)
                if self.cancel_event.is_set():
                    return

                keep = self.keep_vram
                transcriber = self.transcriber if keep else None
                if transcriber is None:
                    transcriber = WhisperEngine()
                if keep:
                    self.transcriber = transcriber
                res = transcriber.transcribe(audio_array, language=self.target_lang)
                if not keep:
                    del transcriber
                    torch.cuda.empty_cache()
                if self.cancel_event.is_set():
                    return

                self.done.emit(
                    res["text"],
                    res.get("chunks", []),
                    {"file": os.path.basename(self.audio_path)},
                )
        except Exception as e:  # noqa: BLE001 - surface worker failures in the UI
            full_tb = traceback.format_exc()
            print("TRANSCRIPTION EXCEPTION:\n", full_tb)
            try:
                os.makedirs("data/output", exist_ok=True)
                with open(
                    os.path.join("data", "output", "app_error.log"),
                    "w",
                    encoding="utf-8",
                ) as f:
                    f.write(full_tb)
            except Exception:  # noqa: BLE001, S110 - never mask the original error
                pass
            self.error.emit(str(e))
        finally:
            self.finished.emit()


class TranscribeTab(QWidget):
    """Transcription tab: file picker, options, progress, search and output."""

    def __init__(self, app_instance):
        super().__init__()
        self.app = app_instance
        self.last_segments = []
        self.last_metadata = {}
        self._match_ranges = []
        self._active_match = -1
        self._vram_diarizer = None
        self._vram_transcriber = None
        self._thread: QThread | None = None
        self._worker: TranscribeWorker | None = None
        self.setAcceptDrops(True)
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)

        lbl_title = QLabel(t("tr_title"), self)
        lbl_title.setObjectName("headerLabel")
        layout.addWidget(lbl_title)

        # File selector card
        frame_file = _card(self)
        row_file = QHBoxLayout(frame_file)
        row_file.setContentsMargins(8, 8, 8, 8)
        btn_browse = _button(frame_file, t("tr_btn_browse"), on_click=self._browse_file)
        btn_browse.setFixedWidth(160)
        row_file.addWidget(btn_browse)
        self.lbl_file = QLabel(t("tr_no_file"), frame_file)
        self.lbl_file.setObjectName(OBJ_MUTED)
        row_file.addWidget(self.lbl_file, 1)
        layout.addWidget(frame_file)

        # Mode & language card
        frame_options = _card(self)
        col_options = QVBoxLayout(frame_options)
        col_options.setContentsMargins(8, 8, 8, 8)
        col_options.setSpacing(6)

        row_mode = QHBoxLayout()
        row_mode.setSpacing(12)
        row_mode.addWidget(QLabel(t("tr_lbl_mode"), frame_options))
        self.rb_diarize = QRadioButton(t("tr_mode_diarize"), frame_options)
        self.rb_whisper_only = QRadioButton(t("tr_mode_whisper_only"), frame_options)
        self.rb_diarize.setMinimumWidth(250)
        self.rb_whisper_only.setMinimumWidth(180)
        self.rb_diarize.setChecked(True)
        row_mode.addWidget(self.rb_diarize)
        row_mode.addWidget(self.rb_whisper_only)
        row_mode.addStretch(1)
        col_options.addLayout(row_mode)

        row_settings = QHBoxLayout()
        row_settings.addWidget(QLabel(t("tr_lbl_language"), frame_options))

        # Maps the displayed (translated) language option text back to the
        # Whisper language code, so transcription-language selection stays
        # correct regardless of which UI language is active.
        self._lang_option_map = {
            t("tr_lang_auto"): None,
            t("tr_lang_de"): "german",
            t("tr_lang_en"): "english",
            t("tr_lang_fr"): "french",
            t("tr_lang_es"): "spanish",
            t("tr_lang_it"): "italian",
        }
        self.opt_language = QComboBox(frame_options)
        self.opt_language.addItems(list(self._lang_option_map.keys()))
        self.opt_language.setFixedWidth(160)
        row_settings.addWidget(self.opt_language)

        lbl_spk = QLabel(t("tr_lbl_num_speakers"), frame_options)
        row_settings.addWidget(lbl_spk)
        self.ent_num_speakers = QLineEdit(frame_options)
        self.ent_num_speakers.setFixedWidth(50)
        row_settings.addWidget(self.ent_num_speakers)
        row_settings.addStretch(1)
        col_options.addLayout(row_settings)

        row_hint = QHBoxLayout()
        lbl_hint = QLabel(t("tr_hint_mixed_lang"), frame_options)
        lbl_hint.setObjectName(OBJ_MUTED)
        row_hint.addWidget(lbl_hint)
        row_hint.addStretch(1)
        col_options.addLayout(row_hint)
        layout.addWidget(frame_options)

        # Start button & status card
        frame_action = _card(self)
        row_action = QHBoxLayout(frame_action)
        row_action.setContentsMargins(8, 8, 8, 8)
        self.btn_start = _button(
            frame_action, t("tr_btn_start"), OBJ_PRIMARY, self._on_start_clicked
        )
        self.btn_start.setFixedWidth(180)
        row_action.addWidget(self.btn_start)
        self.lbl_status = QLabel(t("tr_status_ready"), frame_action)
        row_action.addWidget(self.lbl_status, 1)
        layout.addWidget(frame_action)

        self.progress_bar = QProgressBar(self)
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        layout.addWidget(self.progress_bar)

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
            _button(frame_buttons, t("tr_btn_save"), OBJ_PRIMARY, self._save_text)
        )
        row_buttons.addStretch(1)
        layout.addWidget(frame_buttons)

    # ---- File handling & drag & drop ----

    def load_file(self, filepath: str):
        if filepath and os.path.exists(filepath):
            self.app.selected_file_path = filepath
            size_mb = os.path.getsize(filepath) / (1024 * 1024)
            self.lbl_file.setText(f"{os.path.basename(filepath)} ({size_mb:.2f} MB)")
            restyle(self.lbl_file, "headerLabel")
            self.lbl_status.setText(t("tr_status_loaded"))

    def _browse_file(self):
        filename, _ = QFileDialog.getOpenFileName(
            self, t("tr_btn_browse"), "", MEDIA_FILTER
        )
        if filename:
            self.load_file(filename)

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event):
        for url in event.mimeData().urls():
            path = url.toLocalFile()
            if path and os.path.exists(path):
                self.load_file(path)
                break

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
            self.last_segments = rename_segment_speakers(self.last_segments, mapping)

    def _save_text(self):
        text = self.txt_output.toPlainText().strip()
        if not text:
            QMessageBox.warning(self, t("common_hint"), t("common_nothing_to_save"))
            return

        default_out_dir = os.path.abspath(os.path.join("data", "output"))
        initial_dir = load_config().get("custom_output_dir", default_out_dir)
        if not os.path.exists(initial_dir):
            try:
                os.makedirs(initial_dir, exist_ok=True)
            except Exception:  # noqa: BLE001 - fallback to default if directory creation fails
                initial_dir = default_out_dir

        filename, _ = QFileDialog.getSaveFileName(
            self,
            t("tr_save_dialog_title"),
            initial_dir,
            "Text (*.txt);;SRT (*.srt);;VTT (*.vtt);;JSON (*.json);;Alle Dateien (*.*)",
        )
        if filename:
            ext = os.path.splitext(filename)[1].lower()
            if ext == ".srt" and self.last_segments:
                content = export_to_srt(self.last_segments)
            elif ext == ".vtt" and self.last_segments:
                content = export_to_vtt(self.last_segments)
            elif ext == ".json" and self.last_segments:
                content = export_to_json(self.last_segments, self.last_metadata)
            else:
                content = text

            with open(filename, "w", encoding="utf-8") as f:
                f.write(content)
            QMessageBox.information(
                self, t("common_saved"), t("common_saved_msg_fmt").format(path=filename)
            )

    # ---- Transcription worker lifecycle ----

    def _on_start_clicked(self):
        if self._thread is not None and self._thread.isRunning():
            self._cancel_transcription()
        else:
            self._start_transcription_thread()

    def _start_transcription_thread(self):
        if not self.app.selected_file_path or not os.path.exists(
            self.app.selected_file_path
        ):
            QMessageBox.warning(self, t("common_error"), t("tr_err_no_input_file"))
            return

        # Optional speaker count: reject invalid input before the worker starts.
        raw_speakers = self.ent_num_speakers.text().strip()
        num_speakers = None
        if raw_speakers:
            try:
                num_speakers = int(raw_speakers)
                if num_speakers <= 0:
                    raise ValueError
            except ValueError:
                QMessageBox.warning(
                    self, t("common_error"), t("tr_err_num_speakers_invalid")
                )
                return

        mode = "diarize" if self.rb_diarize.isChecked() else "whisper_only"
        target_lang = self._lang_option_map.get(self.opt_language.currentText())
        keep_vram = load_config().get("keep_models_in_vram", False)

        self._set_cancel_mode()
        self.progress_bar.setRange(0, 0)  # indeterminate
        self.lbl_status.setText(t("tr_status_starting"))

        self._thread = QThread(self)
        self._worker = TranscribeWorker(
            mode, self.app.selected_file_path, target_lang, num_speakers
        )
        self._worker.keep_vram = keep_vram
        if keep_vram:
            self._worker.diarizer = self._vram_diarizer
            self._worker.transcriber = self._vram_transcriber
        self._worker.moveToThread(self._thread)
        self._thread.started.connect(self._worker.run)
        self._worker.status.connect(self.lbl_status.setText)
        self._worker.done.connect(self._on_transcribe_done)
        self._worker.error.connect(self._on_transcribe_error)
        self._worker.finished.connect(self._thread.quit)
        self._thread.finished.connect(self._on_thread_finished)
        self._thread.start()

    def _set_cancel_mode(self):
        """Turns the start button into a cancel button while a run is active."""
        self.btn_start.setText(t("tr_btn_cancel"))
        restyle(self.btn_start, OBJ_DANGER)

    def _restore_start_button(self):
        """Restores the start button after a run finishes, errors or is cancelled."""
        self.btn_start.setText(t("tr_btn_start"))
        restyle(self.btn_start, OBJ_PRIMARY)

    def _cancel_transcription(self):
        """Requests cancellation; the worker checks the event between pipeline steps."""
        if self._worker is not None:
            self._worker.cancel_event.set()

    def _on_thread_finished(self):
        if self._worker is not None and self._worker.cancel_event.is_set():
            self._finish_cancelled()
        worker, thread = self._worker, self._thread
        self._worker, self._thread = None, None
        if worker is not None:
            worker.deleteLater()
        if thread is not None:
            thread.deleteLater()

    def _finish_cancelled(self):
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.lbl_status.setText(t("tr_status_cancelled"))
        self._restore_start_button()

    def _on_transcribe_done(self, final_text: str, segments: list, metadata: dict):
        self.last_segments = segments
        self.last_metadata = metadata
        if self._worker is not None and self._worker.keep_vram:
            self._vram_diarizer = self._worker.diarizer
            self._vram_transcriber = self._worker.transcriber
        self.txt_output.setPlainText(final_text)
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(100)
        self.lbl_status.setText(t("tr_status_done"))
        self._restore_start_button()

    def _on_transcribe_error(self, error: str):
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.lbl_status.setText(t("tr_status_error_fmt").format(error=error))
        self._restore_start_button()
        QMessageBox.critical(
            self,
            t("tr_transcription_error_title"),
            t("tr_transcription_error_msg_fmt").format(error=error),
        )
