# Frontend Architecture Specification

This document details the PySide6 (Qt 6) desktop interface, QSS design system, signal/slot thread-safety architecture, localization, and tab components in `src/gui/`.

## Architecture Overview

The frontend is a native desktop application built with PySide6 (Qt 6). The application shell (`WhisperLabApp`) inherits from `QMainWindow` and uses a central `QTabWidget` to host 5 self-contained feature tabs.

```
src/gui/
├── desktop_app.py        # Main PySide6 QMainWindow application shell and window lifecycle
├── i18n.py               # Internationalization dictionary (German and English)
├── splash.py             # Instant QSplashScreen startup window with QPixmap painting
├── theme.py              # QSS stylesheet, Slate-900 / Sky-400 theme palette, and restyle helper
├── search_highlighter.py  # QSyntaxHighlighter for text search match highlighting
├── styles.py             # Theme constants bridge (THEME_COLORS, FONTS, PADDINGS) for backward compatibility
└── tabs/
    ├── edit_speakers_tab.py  # Tab 2: Retroactive speaker editing & QTableWidget mapping
    ├── files_tab.py          # Tab 4: File manager table & embedded audio player
    ├── record_tab.py         # Tab 3: Live audio recorder, QTimer level meter & device selection
    ├── settings_tab.py       # Tab 5: Real-time hardware status gauges & HF Token configuration
    └── transcribe_tab.py     # Tab 1: Audio/video transcription, Pyannote diarization & search
```

---

## 1. Application Shell & Lifecycle (`main.py`, `desktop_app.py`, `splash.py`)

- **High-DPI Scale Factor Policy.** `main.py` initializes `QApplication.setHighDpiScaleFactorRoundingPolicy(PassThrough)` before `QApplication` instantiation to guarantee crisp, unblurred vector font rendering across Windows display scaling levels (125%, 150%, 200%).
- **Startup Sequence.** Displays an instant, dark Slate-900 native splash screen (`splash.py`), painted on a static 420x220 `QPixmap` with title, subtitle, and Sky-400 accent bar. Calls `app.processEvents()` for immediate rendering without UI thread freeze.
- **Application Shell.** `WhisperLabApp` inherits `QMainWindow`, applying the dark slate QSS stylesheet via `apply_theme(app)` using the cross-platform `"Fusion"` Qt widget style plugin.
- **Thread Safety.** Asynchronous AI operations (Whisper transcription & Pyannote diarization) run in dedicated `QThread` workers emitting Qt signals (`progress_signal`, `finished_signal`, `error_signal`) via `Qt.QueuedConnection`, preventing UI freezes and cross-thread access violations.
- **Shutdown Hooks.** Intercepts `closeEvent` to safely signal cancel events to running background worker threads, wait for thread join, release audio input streams, and close open file handles.

---

## 2. Design System (`src/gui/theme.py`, `src/gui/styles.py`)

### Theme Palette (Modern Dark Slate)

- **Main Background (`bg_main`).** `#121215` (Deep Carbon)
- **Cards and Containers (`bg_card`).** `#1c1c22` with 1px border `#2e2e38` and 8px border-radius
- **Input Fields (`bg_input`).** `#16161a` with 1px border `#2e2e38`
- **Text Header.** `#f8fafc` (Slate-50)
- **Text Body.** `#e2e8f0` (Slate-200)
- **Text Muted.** `#94a3b8` (Slate-400)
- **Accent Primary.** `#4f46e5` (Electric Indigo)
- **Accent Warning.** `#d97706` (Amber)
- **Accent Danger.** `#dc2626` (Crimson Red)
- **Accent Success.** `#059669` (Emerald Green)

### Typography & Font Fallbacks

- **Primary Font Family.** `"Segoe UI", "Segoe UI Symbol", "Segoe UI Emoji", sans-serif`
- **Monospace Font.** `"Consolas"` for transcript text outputs and code fields.

---

## 3. Internationalization (`src/gui/i18n.py`)

- **Bilingual Support.** Provides German (`de`) and English (`en`) dictionary lookups via `t(key)`.
- **Key Parity.** Verified 1:1 key parity between German and English strings to prevent missing string errors or fallback glitches.

---

## 4. Feature Tabs (`src/gui/tabs/`)

### Tab 1: Transcribe Tab (`transcribe_tab.py`)

- **File Selection & Native Drag-and-Drop.** `setAcceptDrops(True)` supporting audio/video file dragging directly onto the tab shell (`dragEnterEvent`, `dropEvent`).
- **3-Row Options Card.**
  - *Row 1:* Mode selection (`QRadioButton`: Diarization + Transcription vs. Whisper-only) with constant 2px indicator borders and right padding to prevent text shift or descender clipping.
  - *Row 2:* Target language dropdown (`QComboBox`) and optional speaker count input (`QLineEdit`).
  - *Row 3:* Hint label for mixed-language audio (`QLabel`).
- **Interactive Search.** `QLineEdit` search bar powered by `QSyntaxHighlighter` highlighting all matches in amber (`#b45309`) with active match navigation, match counter (`X / Y`), and `Shift+Return` shortcut.
- **Segment Output Table.** `QTableWidget` displaying segment timestamps, assigned speakers, and transcribed text.

### Tab 2: Edit Speakers Tab (`edit_speakers_tab.py`)

- Loads existing `.txt` transcript files.
- Automatically extracts unique speaker labels (`SPEAKER_00`, `SPEAKER_01`).
- `QTableWidget` for interactive speaker mapping and batch text replacement.
- Interactive text search with `QSyntaxHighlighter` navigation.

### Tab 3: Record Tab (`record_tab.py`)

- Source selector (`QRadioButton`): System Audio (WASAPI Loopback), Microphone, or Both.
- Device selection dropdown (`QComboBox`).
- 30-FPS `QTimer` driving `QProgressBar` for live audio VU level visualization.
- Controls: Start, Stop, Pause, Resume, Preview audio, and one-click transfer to Transcribe tab.

### Tab 4: File Manager Tab (`files_tab.py`)

- `QTableWidget` file list for `data/input/` with real-time search filtering, sorting, and safe deletion to the Windows Recycle Bin (`send2trash` / `SHFileOperationW`).
- Dynamic row buttons (*Abspielen*, *Transkribieren*, *Umbenennen*, *Löschen*) with fixed column widths preventing text clipping.
- Embedded Audio Player card featuring Play/Pause (`▶`/`⏸`), Stop (`⏹`), time display, volume slider, and interactive seek slider.
- **Player Sync.** Clicking Stop (`⏹`) in the embedded player clears track selection and resets all file table row buttons back to *Abspielen* in 100% real-time sync.

### Tab 5: Settings Tab (`settings_tab.py`)

- 2-second `QTimer` polling `system_info.py` for real-time CUDA VRAM (`torch.cuda.mem_get_info()`) and system RAM usage gauges.
- VRAM model caching toggle (`keep_models_in_vram`).
- Default input and output directory selectors with directory pickers.
- HuggingFace access token input field (`QLineEdit.EchoMode.Password`).
