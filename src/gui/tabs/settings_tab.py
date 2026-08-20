"""
Tab 4: Models & System Hardware Status Tab Component (PySide6).
"""

import os
import subprocess
import sys

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from src.gui.i18n import LANGUAGE_DISPLAY_NAMES, STRINGS, get_language, t
from src.gui.theme import COLORS, OBJ_MUTED, OBJ_PRIMARY
from src.utils.config import load_config, save_config
from src.utils.system_info import get_hardware_status


def _card(parent: QWidget) -> QFrame:
    """Creates a QSS-styled card frame."""
    frame = QFrame(parent)
    frame.setObjectName("cardFrame")
    return frame


class SettingsTab(QWidget):
    """Settings tab: language, VRAM mode, directories, hardware status, HF token."""

    def __init__(self, app_instance):
        super().__init__()
        self.app = app_instance
        self._setup_ui()

    def _setup_ui(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        container = QWidget()
        scroll.setWidget(container)
        layout = QVBoxLayout(container)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)
        outer.addWidget(scroll)

        lbl_title = QLabel(t("st_title"), container)
        lbl_title.setObjectName("headerLabel")
        layout.addWidget(lbl_title)

        # Language switcher card
        frame_lang = _card(container)
        row_lang = QHBoxLayout(frame_lang)
        row_lang.setContentsMargins(8, 8, 8, 8)
        row_lang.addWidget(QLabel(t("st_lbl_language_section"), frame_lang))
        self.cmb_language = QComboBox(frame_lang)
        self.cmb_language.addItems(
            [LANGUAGE_DISPLAY_NAMES["de"], LANGUAGE_DISPLAY_NAMES["en"]]
        )
        self.cmb_language.setCurrentText(LANGUAGE_DISPLAY_NAMES[get_language()])
        row_lang.addWidget(self.cmb_language)
        row_lang.addStretch(1)
        layout.addWidget(frame_lang)

        # VRAM caching mode card
        frame_vram_mode = _card(container)
        col_vram = QVBoxLayout(frame_vram_mode)
        col_vram.setContentsMargins(8, 8, 8, 8)
        row_vram_mode = QHBoxLayout()
        row_vram_mode.addWidget(QLabel(t("st_lbl_vram_mode"), frame_vram_mode))
        self.var_keep_vram = QCheckBox(frame_vram_mode)
        self.var_keep_vram.setChecked(load_config().get("keep_models_in_vram", False))
        row_vram_mode.addWidget(self.var_keep_vram)
        row_vram_mode.addStretch(1)
        col_vram.addLayout(row_vram_mode)
        lbl_vram_hint = QLabel(t("st_vram_mode_hint"), frame_vram_mode)
        lbl_vram_hint.setObjectName(OBJ_MUTED)
        lbl_vram_hint.setWordWrap(True)
        col_vram.addWidget(lbl_vram_hint)
        layout.addWidget(frame_vram_mode)

        # Input directory card
        frame_input = _card(container)
        col_in = QVBoxLayout(frame_input)
        col_in.setContentsMargins(8, 8, 8, 8)
        col_in.addWidget(QLabel(t("st_lbl_input_dir"), frame_input))
        default_in_dir = os.path.abspath(os.path.join("data", "input"))
        current_in_dir = load_config().get("custom_input_dir", default_in_dir)
        row_in = QHBoxLayout()
        self.ent_input_dir = QLineEdit(frame_input)
        self.ent_input_dir.setText(current_in_dir)
        row_in.addWidget(self.ent_input_dir, 1)
        btn_browse_in = QPushButton(t("st_btn_browse_input"), frame_input)
        btn_browse_in.setObjectName(OBJ_PRIMARY)
        btn_browse_in.clicked.connect(self._browse_input_dir)
        row_in.addWidget(btn_browse_in)
        btn_reset_in = QPushButton(t("st_btn_reset_input"), frame_input)
        btn_reset_in.clicked.connect(self._reset_input_dir)
        row_in.addWidget(btn_reset_in)
        col_in.addLayout(row_in)
        layout.addWidget(frame_input)

        # Output directory card
        frame_output = _card(container)
        col_out = QVBoxLayout(frame_output)
        col_out.setContentsMargins(8, 8, 8, 8)
        col_out.addWidget(QLabel(t("st_lbl_output_dir"), frame_output))
        default_out_dir = os.path.abspath(os.path.join("data", "output"))
        current_out_dir = load_config().get("custom_output_dir", default_out_dir)
        row_out = QHBoxLayout()
        self.ent_output_dir = QLineEdit(frame_output)
        self.ent_output_dir.setText(current_out_dir)
        row_out.addWidget(self.ent_output_dir, 1)
        btn_browse_out = QPushButton(t("st_btn_browse_output"), frame_output)
        btn_browse_out.setObjectName(OBJ_PRIMARY)
        btn_browse_out.clicked.connect(self._browse_output_dir)
        row_out.addWidget(btn_browse_out)
        btn_reset_out = QPushButton(t("st_btn_reset_output"), frame_output)
        btn_reset_out.clicked.connect(self._reset_output_dir)
        row_out.addWidget(btn_reset_out)
        col_out.addLayout(row_out)
        layout.addWidget(frame_output)

        # Hardware info card
        frame_hw = _card(container)
        col_hw = QVBoxLayout(frame_hw)
        col_hw.setContentsMargins(8, 8, 8, 8)
        status = get_hardware_status()

        self.lbl_gpu = QLabel(
            t("st_lbl_gpu_fmt").format(name=status["gpu_name"]), frame_hw
        )
        self.lbl_gpu.setStyleSheet("font-weight: 600;")
        col_hw.addWidget(self.lbl_gpu)

        row_vram = QHBoxLayout()
        row_vram.addWidget(QLabel(t("st_lbl_vram"), frame_hw))
        self.progress_vram = QProgressBar(frame_hw)
        self.progress_vram.setRange(0, 100)
        self.progress_vram.setValue(int(status["vram_pct"] * 100))
        row_vram.addWidget(self.progress_vram, 1)
        self.lbl_vram_val = QLabel(status["vram_text"], frame_hw)
        self.lbl_vram_val.setObjectName(OBJ_MUTED)
        row_vram.addWidget(self.lbl_vram_val)
        col_hw.addLayout(row_vram)

        row_ram = QHBoxLayout()
        row_ram.addWidget(QLabel(t("st_lbl_ram"), frame_hw))
        self.progress_ram = QProgressBar(frame_hw)
        self.progress_ram.setRange(0, 100)
        self.progress_ram.setValue(int(status["ram_pct"] * 100))
        row_ram.addWidget(self.progress_ram, 1)
        self.lbl_ram_val = QLabel(status["ram_text"], frame_hw)
        self.lbl_ram_val.setObjectName(OBJ_MUTED)
        row_ram.addWidget(self.lbl_ram_val)
        col_hw.addLayout(row_ram)
        layout.addWidget(frame_hw)

        # HuggingFace token card
        frame_token = _card(container)
        col_tok = QVBoxLayout(frame_token)
        col_tok.setContentsMargins(8, 8, 8, 8)
        col_tok.addWidget(QLabel(t("st_lbl_hf_token"), frame_token))
        saved_cfg = load_config()
        current_token = saved_cfg.get("hf_token", os.environ.get("HF_TOKEN", ""))
        row_tok = QHBoxLayout()
        self.ent_token = QLineEdit(frame_token)
        self.ent_token.setEchoMode(QLineEdit.EchoMode.Password)
        self.ent_token.setPlaceholderText("hf_...")
        self.ent_token.setText(current_token)
        self.ent_token.setFixedWidth(400)
        row_tok.addWidget(self.ent_token)
        btn_save_tok = QPushButton(t("st_btn_save_token"), frame_token)
        btn_save_tok.setObjectName(OBJ_PRIMARY)
        btn_save_tok.clicked.connect(self._save_token)
        row_tok.addWidget(btn_save_tok)
        row_tok.addStretch(1)
        col_tok.addLayout(row_tok)
        layout.addWidget(frame_token)

        # Models table card
        frame_models = _card(container)
        col_models = QVBoxLayout(frame_models)
        col_models.setContentsMargins(8, 8, 8, 8)
        lbl_mod_title = QLabel(t("st_lbl_models_section"), frame_models)
        lbl_mod_title.setObjectName("headerLabel")
        col_models.addWidget(lbl_mod_title)

        models_data = [
            ("openai/whisper-large-v3-turbo", "Speech Recognition", "MIT License"),
            ("pyannote/speaker-diarization-3.1", "Diarization Pipeline", "MIT License"),
            (
                "pyannote/segmentation-3.0",
                "Voice Activity & Segmentation",
                "MIT License",
            ),
            (
                "pyannote/wespeaker-voxceleb-resnet34-LM",
                "Speaker Embeddings",
                "CC-BY-4.0 License",
            ),
            (
                "pyannote/speaker-diarization-community-1",
                "PLDA Speaker Clustering",
                "CC-BY-4.0 License",
            ),
        ]

        for repo, task, license_name in models_data:
            item_frame = QFrame(frame_models)
            item_frame.setStyleSheet("background-color: #222222; border-radius: 6px;")
            row_m = QHBoxLayout(item_frame)
            row_m.setContentsMargins(8, 6, 8, 6)
            lbl_m = QLabel(
                t("st_lbl_model_task_fmt").format(repo=repo, task=task), item_frame
            )
            lbl_m.setStyleSheet(
                "font-family: 'Consolas'; font-size: 10px; background: transparent;"
            )
            row_m.addWidget(lbl_m, 1)
            lbl_lic = QLabel(license_name, item_frame)
            color = (
                COLORS["accent_success"]
                if "MIT" in license_name
                else COLORS["accent_warning"]
            )
            lbl_lic.setStyleSheet(
                f"color: {color}; font-weight: 600; background: transparent;"
            )
            row_m.addWidget(lbl_lic)
            col_models.addWidget(item_frame)
        layout.addWidget(frame_models)

        layout.addStretch(1)

        # Connect change signals only after initial values are set.
        self.cmb_language.currentTextChanged.connect(self._on_language_changed)
        self.var_keep_vram.toggled.connect(self._save_vram_mode)

        # Start live polling loop
        self._hw_timer = QTimer(self)
        self._hw_timer.setInterval(3000)
        self._hw_timer.timeout.connect(self._poll_hardware)
        self._hw_timer.start()

    # ---- Settings actions ----

    def _save_token(self):
        token = self.ent_token.text().strip()
        os.environ["HF_TOKEN"] = token
        save_config({"hf_token": token})
        QMessageBox.information(self, t("common_saved"), t("st_token_saved_msg"))

    def _save_vram_mode(self):
        save_config({"keep_models_in_vram": self.var_keep_vram.isChecked()})

    def _browse_input_dir(self):
        current_dir = self.ent_input_dir.text().strip()
        selected_dir = QFileDialog.getExistingDirectory(
            self,
            t("st_browse_input_title"),
            current_dir
            if os.path.exists(current_dir)
            else os.path.abspath(os.path.join("data", "input")),
        )
        if selected_dir:
            abs_dir = os.path.abspath(selected_dir)
            self.ent_input_dir.setText(abs_dir)
            save_config({"custom_input_dir": abs_dir})
            QMessageBox.information(
                self, t("common_saved"), t("st_input_dir_saved_msg")
            )
            if hasattr(self.app, "tab_files_comp"):
                self.app.tab_files_comp.refresh_file_manager()

    def _reset_input_dir(self):
        default_dir = os.path.abspath(os.path.join("data", "input"))
        self.ent_input_dir.setText(default_dir)
        save_config({"custom_input_dir": default_dir})
        QMessageBox.information(self, t("common_saved"), t("st_input_dir_saved_msg"))
        if hasattr(self.app, "tab_files_comp"):
            self.app.tab_files_comp.refresh_file_manager()

    def _browse_output_dir(self):
        current_dir = self.ent_output_dir.text().strip()
        selected_dir = QFileDialog.getExistingDirectory(
            self,
            t("st_browse_output_title"),
            current_dir
            if os.path.exists(current_dir)
            else os.path.abspath(os.path.join("data", "output")),
        )
        if selected_dir:
            abs_dir = os.path.abspath(selected_dir)
            self.ent_output_dir.setText(abs_dir)
            save_config({"custom_output_dir": abs_dir})
            QMessageBox.information(
                self, t("common_saved"), t("st_output_dir_saved_msg")
            )

    def _reset_output_dir(self):
        default_dir = os.path.abspath(os.path.join("data", "output"))
        self.ent_output_dir.setText(default_dir)
        save_config({"custom_output_dir": default_dir})
        QMessageBox.information(self, t("common_saved"), t("st_output_dir_saved_msg"))

    def _on_language_changed(self, selected_display: str):
        new_lang = next(
            code
            for code, name in LANGUAGE_DISPLAY_NAMES.items()
            if name == selected_display
        )
        if new_lang == get_language():
            return

        target_strings = STRINGS[new_lang]
        answer = QMessageBox.question(
            self,
            target_strings["st_restart_confirm_title"],
            target_strings["st_restart_confirm_body"],
        )
        if answer == QMessageBox.StandardButton.Yes:
            save_config({"language": new_lang})
            self._restart_app()
        else:
            self.cmb_language.setCurrentText(LANGUAGE_DISPLAY_NAMES[get_language()])

    def _restart_app(self):
        if getattr(sys, "frozen", False):
            subprocess.Popen([sys.executable])
        else:
            subprocess.Popen([sys.executable, os.path.abspath("main.py")])
        os._exit(0)

    def _poll_hardware(self):
        try:
            status = get_hardware_status()
            self.progress_vram.setValue(int(status["vram_pct"] * 100))
            self.lbl_vram_val.setText(status["vram_text"])
            self.progress_ram.setValue(int(status["ram_pct"] * 100))
            self.lbl_ram_val.setText(status["ram_text"])
        except Exception:  # noqa: BLE001, S110 - one bad poll must not kill the poller
            pass
