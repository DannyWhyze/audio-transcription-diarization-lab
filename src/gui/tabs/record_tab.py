"""
Tab 2: Live Recording & Real-time VU-Meter Tab Component (PySide6).
"""

import os
import threading
import time
import winsound

from PySide6.QtCore import QTimer, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QRadioButton,
    QVBoxLayout,
    QWidget,
)

from src.gui.i18n import t
from src.gui.theme import (
    OBJ_DANGER,
    OBJ_PRIMARY,
    OBJ_SUCCESS,
    OBJ_VU_DANGER,
    OBJ_VU_OK,
    OBJ_VU_WARN,
    OBJ_WARNING,
    restyle,
)
from src.recording.audio_recorder import AudioRecorder, get_available_audio_devices
from src.utils.config import load_config, save_config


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


class RecordTab(QWidget):
    """Record tab: source/device selection, live recording with VU meter and preview."""

    peak_level = Signal(float)
    rec_finished = Signal()
    rec_error = Signal(str)

    def __init__(self, app_instance):
        super().__init__()
        self.app = app_instance
        self.is_recording = False
        self.is_paused = False
        self.is_playing_preview = False
        self.recording_start_time = 0
        self.paused_duration = 0
        self.pause_start_time = 0
        self.recorded_file_path = None
        self.rec_stop_event = threading.Event()
        self._current_level = 0.0
        self._setup_ui()

    def _setup_ui(self):
        saved_cfg = load_config()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)

        lbl_title = QLabel(t("rec_title"), self)
        lbl_title.setObjectName("headerLabel")
        layout.addWidget(lbl_title)

        # Audio source selection card
        frame_rec_mode = _card(self)
        row_mode = QHBoxLayout(frame_rec_mode)
        row_mode.setContentsMargins(8, 8, 8, 8)
        row_mode.addWidget(QLabel(t("rec_lbl_source"), frame_rec_mode))

        default_mode = saved_cfg.get("rec_mode", "both")
        self.rb_both = QRadioButton(t("rec_mode_both"), frame_rec_mode)
        self.rb_system_only = QRadioButton(t("rec_mode_system_only"), frame_rec_mode)
        self.rb_mic_only = QRadioButton(t("rec_mode_mic_only"), frame_rec_mode)
        self.rb_both.setChecked(default_mode == "both")
        self.rb_system_only.setChecked(default_mode == "system_only")
        self.rb_mic_only.setChecked(default_mode == "mic_only")
        row_mode.addWidget(self.rb_both)
        row_mode.addWidget(self.rb_system_only)
        row_mode.addWidget(self.rb_mic_only)
        row_mode.addStretch(1)
        layout.addWidget(frame_rec_mode)

        # Device dropdowns card
        devices = get_available_audio_devices()
        mics_list = devices.get("mics", ["Standard-Mikrofon"])
        loopback_list = devices.get("loopback", ["Standard System-Audio"])

        frame_dev = _card(self)
        row_dev = QHBoxLayout(frame_dev)
        row_dev.setContentsMargins(8, 8, 8, 8)
        row_dev.addWidget(QLabel(t("rec_lbl_mic"), frame_dev))

        default_mic = saved_cfg.get("mic_device")
        if default_mic not in mics_list:
            default_mic = mics_list[0]
        self.opt_mic = QComboBox(frame_dev)
        self.opt_mic.addItems(mics_list)
        self.opt_mic.setCurrentText(default_mic)
        self.opt_mic.setFixedWidth(220)
        row_dev.addWidget(self.opt_mic)

        row_dev.addWidget(QLabel(t("rec_lbl_system"), frame_dev))

        default_sys = saved_cfg.get("sys_device")
        if default_sys not in loopback_list:
            default_sys = loopback_list[0]
        self.opt_sys = QComboBox(frame_dev)
        self.opt_sys.addItems(loopback_list)
        self.opt_sys.setCurrentText(default_sys)
        self.opt_sys.setFixedWidth(220)
        row_dev.addWidget(self.opt_sys)
        row_dev.addStretch(1)
        layout.addWidget(frame_dev)

        # Recording status, timer and VU meter card
        frame_rec = _card(self)
        col_rec = QVBoxLayout(frame_rec)
        col_rec.setContentsMargins(8, 8, 8, 8)

        self.lbl_rec_status = QLabel(t("rec_status_ready"), frame_rec)
        self.lbl_rec_status.setObjectName("headerLabel")
        col_rec.addWidget(self.lbl_rec_status)

        self.lbl_timer = QLabel("00:00:00", frame_rec)
        self.lbl_timer.setStyleSheet(
            "color: #4f46e5; font-size: 16px; font-weight: 600;"
        )
        col_rec.addWidget(self.lbl_timer)

        row_vu = QHBoxLayout()
        row_vu.addWidget(QLabel(t("rec_lbl_level"), frame_rec))
        self.progress_vu = QProgressBar(frame_rec)
        self.progress_vu.setRange(0, 100)
        self.progress_vu.setValue(0)
        self.progress_vu.setObjectName(OBJ_VU_OK)
        row_vu.addWidget(self.progress_vu, 1)
        self.lbl_vu_val = QLabel("0%", frame_rec)
        row_vu.addWidget(self.lbl_vu_val)
        col_rec.addLayout(row_vu)
        layout.addWidget(frame_rec)

        # Action buttons card
        frame_rec_btns = _card(self)
        row_rec_btns = QHBoxLayout(frame_rec_btns)
        row_rec_btns.setContentsMargins(8, 8, 8, 8)
        self.btn_rec_start = _button(
            frame_rec_btns, t("rec_btn_start"), OBJ_DANGER, self._toggle_recording
        )
        self.btn_rec_start.setFixedHeight(40)
        row_rec_btns.addWidget(self.btn_rec_start)

        self.btn_rec_pause = _button(
            frame_rec_btns, t("rec_btn_pause"), OBJ_WARNING, self._toggle_pause
        )
        self.btn_rec_pause.setFixedHeight(40)
        self.btn_rec_pause.setEnabled(False)
        row_rec_btns.addWidget(self.btn_rec_pause)

        self.btn_preview = _button(
            frame_rec_btns, t("rec_btn_preview"), on_click=self._toggle_preview
        )
        self.btn_preview.setFixedHeight(40)
        self.btn_preview.setEnabled(False)
        row_rec_btns.addWidget(self.btn_preview)

        row_rec_btns.addStretch(1)

        self.btn_rec_transcribe = _button(
            frame_rec_btns,
            t("rec_btn_transfer"),
            OBJ_PRIMARY,
            self._transfer_recorded_audio_to_transcribe_tab,
        )
        self.btn_rec_transcribe.setFixedHeight(40)
        self.btn_rec_transcribe.setEnabled(False)
        row_rec_btns.addWidget(self.btn_rec_transcribe)
        layout.addWidget(frame_rec_btns)

        layout.addStretch(1)

        # Timers: 500 ms recording timer, ~30 FPS VU meter refresh
        self._timer_q = QTimer(self)
        self._timer_q.setInterval(500)
        self._timer_q.timeout.connect(self._update_timer)

        self._vu_timer = QTimer(self)
        self._vu_timer.setInterval(33)
        self._vu_timer.timeout.connect(self._update_vu_meter)

        self.peak_level.connect(self._on_peak_level)
        self.rec_finished.connect(self._on_rec_finished)
        self.rec_error.connect(self._on_rec_error)

        # Connect settings-change signals only after initial values are set.
        self.opt_mic.currentTextChanged.connect(lambda _v: self._on_setting_changed())
        self.opt_sys.currentTextChanged.connect(lambda _v: self._on_setting_changed())
        self.rb_both.toggled.connect(self._on_setting_changed)
        self.rb_system_only.toggled.connect(self._on_setting_changed)
        self.rb_mic_only.toggled.connect(self._on_setting_changed)

    # ---- Settings persistence ----

    def _on_setting_changed(self):
        mode = "both"
        if self.rb_system_only.isChecked():
            mode = "system_only"
        elif self.rb_mic_only.isChecked():
            mode = "mic_only"
        save_config(
            {
                "rec_mode": mode,
                "mic_device": self.opt_mic.currentText(),
                "sys_device": self.opt_sys.currentText(),
            }
        )

    # ---- VU meter ----

    def _on_peak_level(self, level: float):
        """Runs in the GUI thread (queued signal); the 30 FPS timer draws it."""
        self._current_level = level

    def _update_vu_meter(self):
        level = max(0.0, min(1.0, self._current_level))
        self.progress_vu.setValue(int(level * 100))
        if level > 0.9:
            restyle(self.progress_vu, OBJ_VU_DANGER)
        elif level > 0.7:
            restyle(self.progress_vu, OBJ_VU_WARN)
        else:
            restyle(self.progress_vu, OBJ_VU_OK)
        self.lbl_vu_val.setText(f"{int(level * 100)}%")

    # ---- Recording control ----

    def _toggle_recording(self):
        if not self.is_recording:
            mode = "both"
            if self.rb_system_only.isChecked():
                mode = "system_only"
            elif self.rb_mic_only.isChecked():
                mode = "mic_only"
            mode_labels = {
                "both": t("rec_mode_label_both"),
                "system_only": t("rec_mode_label_system_only"),
                "mic_only": t("rec_mode_label_mic_only"),
            }
            self.is_recording = True
            self.is_paused = False
            self.paused_duration = 0
            self.pause_start_time = 0
            self.rec_stop_event.clear()

            self.btn_rec_start.setText(t("rec_btn_stop"))
            self.btn_rec_pause.setEnabled(True)
            self.btn_rec_pause.setText(t("rec_btn_pause"))
            self.btn_preview.setEnabled(False)
            self.btn_rec_transcribe.setEnabled(False)
            self.lbl_rec_status.setText(
                t("rec_status_recording_fmt").format(mode=mode_labels.get(mode, mode))
            )
            self.recording_start_time = time.time()
            self._timer_q.start()
            self._vu_timer.start()

            default_in_dir = os.path.abspath(os.path.join("data", "input"))
            output_dir = load_config().get("custom_input_dir", default_in_dir)
            os.makedirs(output_dir, exist_ok=True)
            timestamp = time.strftime("%Y%m%d_%H%M%S")
            self.recorded_file_path = os.path.join(
                output_dir, f"aufnahme_{timestamp}.wav"
            )

            mic_name = self.opt_mic.currentText()
            system_name = self.opt_sys.currentText()

            threading.Thread(
                target=self._worker_record,
                args=(mode, mic_name, system_name),
                daemon=True,
            ).start()
        else:
            self.is_recording = False
            self.is_paused = False
            self.rec_stop_event.set()
            self._current_level = 0.0
            self.btn_rec_start.setText(t("rec_btn_start"))
            self.btn_rec_pause.setEnabled(False)
            self.btn_rec_pause.setText(t("rec_btn_pause"))
            self.lbl_rec_status.setText(t("rec_status_saving"))

    def _toggle_pause(self):
        if not self.is_recording:
            return
        self.is_paused = not self.is_paused
        if self.is_paused:
            self.pause_start_time = time.time()
            self._current_level = 0.0
            self.btn_rec_pause.setText(t("rec_btn_resume"))
            restyle(self.btn_rec_pause, OBJ_DANGER)
            self.lbl_rec_status.setText(t("rec_status_paused"))
        else:
            self.paused_duration += time.time() - self.pause_start_time
            self.btn_rec_pause.setText(t("rec_btn_pause"))
            restyle(self.btn_rec_pause, OBJ_WARNING)
            self.lbl_rec_status.setText(t("rec_status_recording_short"))

    def _toggle_preview(self):
        if not self.recorded_file_path or not os.path.exists(self.recorded_file_path):
            return
        if not self.is_playing_preview:
            try:
                winsound.PlaySound(
                    self.recorded_file_path, winsound.SND_FILENAME | winsound.SND_ASYNC
                )
                self.is_playing_preview = True
                self.btn_preview.setText(t("rec_btn_preview_stop"))
                restyle(self.btn_preview, OBJ_DANGER)
            except Exception as e:  # noqa: BLE001 - surface preview errors in the UI
                QMessageBox.critical(
                    self, t("common_error"), t("rec_err_preview_fmt").format(error=e)
                )
        else:
            try:
                winsound.PlaySound(None, winsound.SND_PURGE)
            except Exception:  # noqa: BLE001, S110 - stopping a sound must never throw
                pass
            self.is_playing_preview = False
            self.btn_preview.setText(t("rec_btn_preview"))
            restyle(self.btn_preview, OBJ_SUCCESS)

    def _transfer_recorded_audio_to_transcribe_tab(self):
        if not self.recorded_file_path or not os.path.exists(self.recorded_file_path):
            QMessageBox.warning(self, t("common_hint"), t("rec_no_valid_recording"))
            return
        self.app.tab_transcribe_comp.load_file(self.recorded_file_path)
        self.app.tabview.setCurrentWidget(self.app.tab_transcribe_comp)

    def _update_timer(self):
        if self.is_recording and not self.is_paused:
            elapsed = int(
                time.time() - self.recording_start_time - self.paused_duration
            )
            mins, secs = divmod(elapsed, 60)
            hrs, mins = divmod(mins, 60)
            self.lbl_timer.setText(f"{hrs:02d}:{mins:02d}:{secs:02d}")

    # ---- Recording worker (native thread, Qt signals for GUI updates) ----

    def _worker_record(
        self,
        mode: str = "both",
        mic_name: str | None = None,
        system_name: str | None = None,
    ):
        try:
            recorder = AudioRecorder(samplerate=48000)
            recorder.record_system_and_mic(
                output_path=self.recorded_file_path,
                mode=mode,
                stop_event=self.rec_stop_event,
                is_paused_func=lambda: self.is_paused,
                peak_callback=self.peak_level.emit,
                mic_name=mic_name,
                system_name=system_name,
            )
            self.rec_finished.emit()
        except Exception as e:  # noqa: BLE001 - surface worker failures in the UI
            self.rec_error.emit(str(e))

    def _on_rec_finished(self):
        self._timer_q.stop()
        self._vu_timer.stop()
        self._update_vu_meter()
        self.lbl_rec_status.setText(
            t("rec_status_finished_fmt").format(
                filename=os.path.basename(self.recorded_file_path)
            )
        )
        self.btn_preview.setEnabled(True)
        self.btn_rec_transcribe.setEnabled(True)
        self.app.tab_files_comp.refresh_file_manager()

    def _on_rec_error(self, error: str):
        self._timer_q.stop()
        self._vu_timer.stop()
        self.lbl_rec_status.setText(t("rec_status_error_fmt").format(error=error))
