import ctypes
import os
import time
from ctypes import wintypes

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSlider,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from src.gui.i18n import t
from src.gui.theme import OBJ_MUTED, OBJ_PRIMARY, OBJ_WARNING, restyle
from src.utils.audio_player import AudioPlayerEngine
from src.utils.config import load_config
from src.utils.system_info import open_file_or_folder


def send_to_trash(filepath: str) -> bool:
    """Moves a file safely to the Windows Recycle Bin (Papierkorb)."""
    abs_path = os.path.abspath(filepath)
    if not os.path.exists(abs_path):
        return False
    try:
        try:
            import send2trash

            send2trash.send2trash(abs_path)
            return True
        except ImportError:
            # Fallback to Windows Shell API SHFileOperationW
            class SHFILEOPSTRUCTW(ctypes.Structure):
                _fields_ = [
                    ("hwnd", wintypes.HWND),
                    ("wFunc", wintypes.UINT),
                    ("pFrom", wintypes.LPCWSTR),
                    ("pTo", wintypes.LPCWSTR),
                    ("fFlags", wintypes.WORD),
                    ("fAnyOperationsAborted", wintypes.BOOL),
                    ("hNameMappings", wintypes.LPVOID),
                    ("lpszProgressTitle", wintypes.LPCWSTR),
                ]

            FO_DELETE = 3
            FOF_ALLOWUNDO = 0x0040
            FOF_NOCONFIRMATION = 0x0010

            buffer = abs_path + "\0\0"
            fileop = SHFILEOPSTRUCTW(
                hwnd=None,
                wFunc=FO_DELETE,
                pFrom=buffer,
                pTo=None,
                fFlags=FOF_ALLOWUNDO | FOF_NOCONFIRMATION,
                fAnyOperationsAborted=False,
                hNameMappings=None,
                lpszProgressTitle=None,
            )
            res = ctypes.windll.shell32.SHFileOperationW(ctypes.byref(fileop))
            if res == 0:
                return True
            os.remove(abs_path)
            return True
    except Exception as e:  # noqa: BLE001 - fall back to permanent deletion if trashing fails
        print(f"Trash error: {e}")
        if os.path.exists(abs_path):
            os.remove(abs_path)
        return True


def truncate_filename(filename: str, max_chars: int = 45) -> str:
    """Truncates long filenames while preserving extension."""
    if len(filename) <= max_chars:
        return filename
    name, ext = os.path.splitext(filename)
    avail = max_chars - len(ext) - 3
    if avail < 5:
        return filename[: max_chars - 3] + "..."
    return name[:avail] + "..." + ext


def format_time(seconds: float) -> str:
    """Formats seconds as mm:ss (or h:mm:ss for durations over an hour)."""
    total = max(0, int(seconds))
    hours, remainder = divmod(total, 3600)
    minutes, secs = divmod(remainder, 60)
    if hours:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    return f"{minutes:02d}:{secs:02d}"


def filter_and_sort_files(
    files: list, query: str = "", sort_by: str = "Datum (neueste)"
) -> list:
    filtered = [f for f in files if query.lower() in f["name"].lower()]
    sort_key = sort_by.lower()
    if "größe" in sort_key or "size" in sort_key:
        filtered.sort(key=lambda x: x["size"], reverse=True)
    elif "älteste" in sort_key or "oldest" in sort_key:
        filtered.sort(key=lambda x: x["mtime"])
    elif "name" in sort_key:
        filtered.sort(key=lambda x: x["name"].lower())
    else:
        # Default: Datum (neueste)
        filtered.sort(key=lambda x: x["mtime"], reverse=True)
    return filtered


class FilesTab(QWidget):
    """File manager tab: sortable file table plus embedded audio player."""

    COL_PLAY = 3
    COL_TRANSCRIBE = 4
    COL_RENAME = 5
    COL_DELETE = 6

    def __init__(self, app_instance):
        super().__init__()
        self.app = app_instance
        self.selected_files = set()
        self.player = AudioPlayerEngine()
        self._player_path: str | None = None
        self._player_ui_running = False
        self.is_dragging_slider = False
        self._file_play_buttons: dict[str, QPushButton] = {}
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)

        lbl_title = QLabel(t("fm_title"), self)
        lbl_title.setObjectName("headerLabel")
        layout.addWidget(lbl_title)

        # Top action & filter toolbar card
        frame_top = QFrame(self)
        frame_top.setObjectName("cardFrame")
        row_top = QHBoxLayout(frame_top)
        row_top.setContentsMargins(8, 8, 8, 8)

        btn_refresh = QPushButton(t("fm_btn_refresh"), frame_top)
        btn_refresh.clicked.connect(self.refresh_file_manager)
        row_top.addWidget(btn_refresh)

        btn_explorer = QPushButton(t("fm_btn_explorer"), frame_top)
        btn_explorer.clicked.connect(self._open_explorer)
        row_top.addWidget(btn_explorer)

        row_top.addWidget(QLabel(t("fm_lbl_search"), frame_top))
        self.ent_search = QLineEdit(frame_top)
        self.ent_search.setPlaceholderText(t("fm_search_placeholder"))
        self.ent_search.setFixedWidth(160)
        self.ent_search.textChanged.connect(lambda _t: self.refresh_file_manager())
        row_top.addWidget(self.ent_search)

        row_top.addWidget(QLabel(t("fm_lbl_sort"), frame_top))
        self.opt_sort = QComboBox(frame_top)
        self.opt_sort.addItems(
            [
                t("fm_sort_newest"),
                t("fm_sort_oldest"),
                t("fm_sort_name"),
                t("fm_sort_size"),
            ]
        )
        self.opt_sort.setFixedWidth(160)
        self.opt_sort.currentTextChanged.connect(lambda _v: self.refresh_file_manager())
        row_top.addWidget(self.opt_sort)
        row_top.addStretch(1)
        layout.addWidget(frame_top)

        # Embedded audio player card (anchored at the bottom of the tab)
        frame_player = QFrame(self)
        frame_player.setObjectName("cardFrame")
        col_player = QVBoxLayout(frame_player)
        col_player.setContentsMargins(8, 8, 8, 8)

        lbl_player_caption = QLabel(t("fm_player_title"), frame_player)
        lbl_player_caption.setObjectName(OBJ_MUTED)
        col_player.addWidget(lbl_player_caption)

        self.lbl_track = QLabel(t("fm_player_no_file"), frame_player)
        self.lbl_track.setStyleSheet("color: #f8fafc; font-weight: 600;")
        col_player.addWidget(self.lbl_track)

        row_controls = QHBoxLayout()
        self.btn_play_pause = QPushButton("▶", frame_player)
        self.btn_play_pause.setFixedWidth(65)
        self.btn_play_pause.setStyleSheet("font-family: 'Segoe UI Symbol', 'Segoe UI Emoji', sans-serif; font-size: 14px; font-weight: bold;")
        self.btn_play_pause.clicked.connect(self._toggle_play_pause)
        row_controls.addWidget(self.btn_play_pause)

        self.btn_stop = QPushButton("⏹", frame_player)
        self.btn_stop.setFixedWidth(65)
        self.btn_stop.setStyleSheet("font-family: 'Segoe UI Symbol', 'Segoe UI Emoji', sans-serif; font-size: 14px; font-weight: bold;")
        self.btn_stop.clicked.connect(self._stop_playback)
        row_controls.addWidget(self.btn_stop)

        self.lbl_time = QLabel("00:00 / 00:00", frame_player)
        self.lbl_time.setObjectName(OBJ_MUTED)
        row_controls.addWidget(self.lbl_time)
        row_controls.addStretch(1)
        col_player.addLayout(row_controls)

        self.sld_seek = QSlider(Qt.Orientation.Horizontal, frame_player)
        self.sld_seek.sliderPressed.connect(self._on_seek_slider_press)
        self.sld_seek.sliderReleased.connect(self._on_seek_slider_release)
        col_player.addWidget(self.sld_seek)

        row_volume = QHBoxLayout()
        row_volume.addWidget(QLabel(t("fm_player_volume"), frame_player))
        self.sld_volume = QSlider(Qt.Orientation.Horizontal, frame_player)
        self.sld_volume.setRange(0, 100)
        self.sld_volume.setValue(100)
        self.sld_volume.valueChanged.connect(self._on_volume_change)
        row_volume.addWidget(self.sld_volume, 1)
        col_player.addLayout(row_volume)
        layout.addWidget(frame_player)

        # Sortable file table
        self.table = QTableWidget(self)
        self.table.setColumnCount(7)
        self.table.setHorizontalHeaderLabels(
            [t("fm_col_name"), t("fm_col_size"), t("fm_col_modified"), "", "", "", ""]
        )
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setAlternatingRowColors(True)
        self.table.horizontalHeader().setSectionResizeMode(
            0, QHeaderView.ResizeMode.Stretch
        )
        for col in (1, 2):
            self.table.horizontalHeader().setSectionResizeMode(
                col, QHeaderView.ResizeMode.ResizeToContents
            )
        # Fixed explicit widths for action buttons so text changes (Play -> Pause -> Resume) never get clipped
        self.table.setColumnWidth(FilesTab.COL_PLAY, 105)
        self.table.setColumnWidth(FilesTab.COL_TRANSCRIBE, 125)
        self.table.setColumnWidth(FilesTab.COL_RENAME, 100)
        self.table.setColumnWidth(FilesTab.COL_DELETE, 90)
        for col in range(3, 7):
            self.table.horizontalHeader().setSectionResizeMode(
                col, QHeaderView.ResizeMode.Fixed
            )
        header = self.table.horizontalHeader()
        header.setSortIndicatorShown(True)
        header.setSortIndicator(2, Qt.SortOrder.DescendingOrder)
        header.sectionClicked.connect(self._on_header_clicked)
        layout.addWidget(self.table, 1)

        self.lbl_empty = QLabel(t("fm_no_files"), self)
        self.lbl_empty.setObjectName(OBJ_MUTED)
        self.lbl_empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.lbl_empty)

        # 100 ms player UI poll timer
        self._player_timer = QTimer(self)
        self._player_timer.setInterval(100)
        self._player_timer.timeout.connect(self._update_player_ui)

        self.refresh_file_manager()

    # ---- File list ----

    def _open_explorer(self):
        default_in_dir = os.path.abspath(os.path.join("data", "input"))
        dir_path = load_config().get("custom_input_dir", default_in_dir)
        os.makedirs(dir_path, exist_ok=True)
        try:
            open_file_or_folder(dir_path)
        except Exception as e:  # noqa: BLE001 - surface open-folder errors in the UI
            QMessageBox.critical(
                self, t("common_error"), t("fm_err_open_folder_fmt").format(error=e)
            )

    def _on_header_clicked(self, column: int):
        """Maps a header click to the matching sort mode of the sort dropdown."""
        mode = {0: t("fm_sort_name"), 1: t("fm_sort_size"), 2: t("fm_sort_newest")}
        if column in mode:
            self.opt_sort.setCurrentText(mode[column])
            self.refresh_file_manager()

    def refresh_file_manager(self):
        self._file_play_buttons.clear()
        self.table.setRowCount(0)

        default_in_dir = os.path.abspath(os.path.join("data", "input"))
        dir_path = load_config().get("custom_input_dir", default_in_dir)
        os.makedirs(dir_path, exist_ok=True)

        raw_files = []
        if os.path.exists(dir_path):
            for f in os.listdir(dir_path):
                fpath = os.path.join(dir_path, f)
                if os.path.isfile(fpath):
                    raw_files.append(
                        {
                            "name": f,
                            "path": fpath,
                            "size": os.path.getsize(fpath),
                            "mtime": os.path.getmtime(fpath),
                        }
                    )

        query = self.ent_search.text().strip()
        sort_by = self.opt_sort.currentText()
        files = filter_and_sort_files(raw_files, query=query, sort_by=sort_by)

        self.lbl_empty.setVisible(not files)

        for row, item in enumerate(files):
            fname = item["name"]
            fpath = item["path"]
            size_mb = item["size"] / (1024 * 1024)
            mtime_str = time.strftime(
                "%Y-%m-%d %H:%M:%S", time.localtime(item["mtime"])
            )

            self.table.insertRow(row)
            name_item = QTableWidgetItem(fname)
            name_item.setToolTip(fname)
            size_item = QTableWidgetItem(f"{size_mb:.2f} MB")
            mtime_item = QTableWidgetItem(mtime_str)
            self.table.setItem(row, 0, name_item)
            self.table.setItem(row, 1, size_item)
            self.table.setItem(row, 2, mtime_item)

            btn_play = QPushButton(t("fm_btn_play"), self.table)
            btn_play.clicked.connect(
                lambda _c, p=fpath: self._on_file_item_play_click(p)
            )
            self.table.setCellWidget(row, FilesTab.COL_PLAY, btn_play)
            self._file_play_buttons[fpath] = btn_play

            btn_transcribe = QPushButton(t("fm_btn_transcribe"), self.table)
            btn_transcribe.setObjectName(OBJ_PRIMARY)
            btn_transcribe.clicked.connect(
                lambda _c, p=fpath: self._load_file_to_transcribe(p)
            )
            self.table.setCellWidget(row, FilesTab.COL_TRANSCRIBE, btn_transcribe)

            btn_rename = QPushButton(t("fm_btn_rename"), self.table)
            btn_rename.clicked.connect(lambda _c, p=fpath: self._rename_file(p))
            self.table.setCellWidget(row, FilesTab.COL_RENAME, btn_rename)

            btn_delete = QPushButton(t("fm_btn_delete"), self.table)
            btn_delete.clicked.connect(lambda _c, p=fpath: self._delete_file(p))
            self.table.setCellWidget(row, FilesTab.COL_DELETE, btn_delete)

        self._update_file_buttons()

    # ---- Play button state sync ----

    def _on_file_item_play_click(self, filepath: str):
        current_norm = (
            os.path.normcase(os.path.abspath(self._player_path))
            if self._player_path
            else None
        )
        target_norm = os.path.normcase(os.path.abspath(filepath))
        if current_norm == target_norm and self.player.is_loaded():
            self._toggle_play_pause()
        else:
            self._play_file(filepath)

    def _update_file_buttons(self):
        current_norm = (
            os.path.normcase(os.path.abspath(self._player_path))
            if self._player_path
            else None
        )
        is_playing = self.player.is_playing()

        for fpath, btn in list(self._file_play_buttons.items()):
            fpath_norm = os.path.normcase(os.path.abspath(fpath))
            if current_norm == fpath_norm and is_playing:
                btn.setText(t("fm_btn_pause"))
                restyle(btn, OBJ_WARNING)
            else:
                btn.setText(t("fm_btn_play"))
                restyle(btn, "")

    # ---- Audio player ----

    def _play_file(self, filepath: str):
        if not os.path.exists(filepath):
            QMessageBox.warning(self, t("common_hint"), t("fm_file_gone"))
            return
        if not self.player.load(filepath):
            # Unsupported container (e.g. .m4a/.mp4) or corrupt file: system player fallback
            QMessageBox.information(
                self,
                t("common_hint"),
                t("fm_player_unsupported_fmt").format(name=os.path.basename(filepath)),
            )
            try:
                open_file_or_folder(filepath)
            except Exception as e:  # noqa: BLE001 - surface playback errors in the UI
                QMessageBox.critical(
                    self, t("common_error"), t("fm_err_play_fmt").format(error=e)
                )
            return
        self._player_path = filepath
        self.lbl_track.setText(os.path.basename(filepath))
        duration = self.player.get_duration_s()
        self.sld_seek.setRange(0, max(int(duration * 1000), 1000))
        self.sld_seek.setValue(0)
        self.lbl_time.setText(self._time_label_text())
        try:
            self.player.play()
        except Exception as e:  # noqa: BLE001 - surface playback errors in the UI
            QMessageBox.critical(
                self, t("common_error"), t("fm_err_play_fmt").format(error=e)
            )
            return
        self._set_play_button_playing(True)
        self._start_player_ui_timer()

    def _toggle_play_pause(self):
        if not self.player.is_loaded():
            return
        if self.player.is_playing():
            self.player.pause()
            self._set_play_button_playing(False)
            self._stop_player_ui_timer()
        else:
            try:
                self.player.play()
            except Exception as e:  # noqa: BLE001 - surface playback errors in the UI
                QMessageBox.critical(
                    self, t("common_error"), t("fm_err_play_fmt").format(error=e)
                )
                return
            self._set_play_button_playing(True)
            self._start_player_ui_timer()

    def _stop_playback(self):
        self.player.stop()
        self._player_path = None
        self.lbl_track.setText(t("fm_player_no_file"))
        self._set_play_button_playing(False)
        self._stop_player_ui_timer()
        self.sld_seek.setValue(0)
        self.lbl_time.setText("00:00 / 00:00")
        self._update_file_buttons()

    def _set_play_button_playing(self, playing: bool):
        self.btn_play_pause.setText("⏸" if playing else "▶")
        self._update_file_buttons()

    def _on_seek_slider_press(self):
        self.is_dragging_slider = True

    def _on_seek_slider_release(self):
        self.is_dragging_slider = False
        if self.player.is_loaded():
            self.player.seek(self.sld_seek.value() / 1000.0)
            self.lbl_time.setText(self._time_label_text())

    def _on_volume_change(self, value: int):
        self.player.set_volume(float(value) / 100.0)

    def _start_player_ui_timer(self):
        if self._player_ui_running:
            return
        self._player_ui_running = True
        self._player_timer.start()

    def _stop_player_ui_timer(self):
        self._player_ui_running = False
        self._player_timer.stop()

    def _update_player_ui(self):
        if not self._player_ui_running:
            return
        player = self.player
        if player.is_loaded():
            if not self.is_dragging_slider:
                self.sld_seek.setValue(int(player.get_position_s() * 1000))
            self.lbl_time.setText(self._time_label_text())
        playing = player.is_playing()
        self._set_play_button_playing(playing)
        if not playing:
            # Reached EOF or was stopped: stop polling, the UI already shows the final state.
            self._stop_player_ui_timer()

    def _time_label_text(self) -> str:
        return (
            f"{format_time(self.player.get_position_s())} / "
            f"{format_time(self.player.get_duration_s())}"
        )

    def _release_player_file(self, filepath: str):
        """Closes the player if it currently holds the given file open (Windows file locks)."""
        if not self._player_path:
            return
        current = os.path.normcase(os.path.abspath(self._player_path))
        target = os.path.normcase(os.path.abspath(filepath))
        if current != target:
            return
        self.player.close()
        self._player_path = None
        self._set_play_button_playing(False)
        self._stop_player_ui_timer()
        self.lbl_track.setText(t("fm_player_no_file"))
        self.sld_seek.setValue(0)
        self.lbl_time.setText("00:00 / 00:00")

    # ---- File actions ----

    def _load_file_to_transcribe(self, filepath: str):
        self.app.tab_transcribe_comp.load_file(filepath)
        self.app.tabview.setCurrentWidget(self.app.tab_transcribe_comp)

    def _rename_file(self, filepath: str):
        self._release_player_file(filepath)
        old_name = os.path.basename(filepath)
        new_name, ok = QInputDialog.getText(
            self,
            t("fm_rename_dialog_title"),
            t("fm_rename_prompt_fmt").format(name=old_name),
            QLineEdit.EchoMode.Normal,
            old_name,
        )
        if ok and new_name.strip():
            new_name = new_name.strip()
            if not os.path.splitext(new_name)[1]:
                new_name += os.path.splitext(old_name)[1]
            new_path = os.path.join(os.path.dirname(filepath), new_name)
            try:
                os.rename(filepath, new_path)
                QMessageBox.information(
                    self,
                    t("common_success"),
                    t("fm_renamed_msg_fmt").format(name=new_name),
                )
                self.refresh_file_manager()
            except Exception as e:  # noqa: BLE001 - surface rename errors in the UI
                QMessageBox.critical(
                    self, t("common_error"), t("fm_err_rename_fmt").format(error=e)
                )

    def _delete_file(self, filepath: str):
        self._release_player_file(filepath)
        fname = os.path.basename(filepath)
        answer = QMessageBox.question(
            self,
            t("fm_trash_confirm_title"),
            t("fm_trash_confirm_body_fmt").format(name=fname),
        )
        if answer == QMessageBox.StandardButton.Yes:
            if send_to_trash(filepath):
                QMessageBox.information(
                    self,
                    t("fm_trash_done_title"),
                    t("fm_trash_done_msg_fmt").format(name=fname),
                )
                self.refresh_file_manager()
            else:
                QMessageBox.critical(
                    self, t("common_error"), t("fm_err_trash_fmt").format(name=fname)
                )
