# Audio transcription and diarization Whisper lab

Local audio and video transcription using OpenAI Whisper models and Pyannote speaker diarization, with a PySide6 (Qt) desktop GUI, instant native splash screen, live recording with level meters, and in-app file management. Configured for PyTorch with CUDA 12.8 on NVIDIA GPUs.

![Application Overview](readme_assets/app_01_overview.png)

## Features

- **Desktop interface.** PySide6 (Qt) GUI with tabs for transcription, speaker editing, live recording, file management, and system status, styled with a dark QSS theme.
- **Multilingual export.** Supports 99+ languages with auto-detection. Exports transcripts as TXT, SRT, WebVTT, and JSON.
- **Interactive text search.** Highlights all search matches in amber with the active match in indigo, and jumps between matches with buttons or `Enter`/`Shift+Enter`.
- **Speaker renaming.** Replaces generic speaker labels like SPEAKER_00 with real names directly after transcribing, or later on saved TXT transcripts in the speaker editor tab.
- **Live recording.** Records microphone and system loopback audio with real-time level meters, pause and resume support, and preview playback.
- **File manager.** Lists input files with built-in audio playback, search, sorting, and safe deletion to the Windows Recycle Bin.
- **Hardware monitoring.** Displays real-time GPU VRAM and system RAM usage and saves preferences in `data/config.json`.
- **Speaker diarization.** Identifies speaker timelines using Pyannote 3.1, with optional speaker-count limits.
- **VRAM caching.** Keeps models in GPU memory between runs for faster repeated processing, and supports canceling active runs.
- **Offline execution.** Runs completely offline after downloading model weights.
- **Automated test suite.** Includes 78 unit tests covering formatters, exporters, audio capture, system status, audio playback, and interactive text search, run headlessly against real Qt widgets.

## Known limitations

- **Denglish mixed audio.** For recordings containing a mix of German and English (Denglish), selecting English explicitly as the target language often improves accuracy compared to German or auto-detection.
- **Speaker diarization accuracy.** Pyannote speaker separation is not 100% accurate, especially on long audio files, overlapping speech, or rapid turns. Setting an expected speaker count guides clustering but may still produce misassignments, making manual post-editing in the speaker editor tab the recommended workaround.

## Project structure

```
├── main.py                   # Main desktop app entrypoint: QApplication + QSplashScreen (uv run python main.py)
├── requirements.txt          # Pip dependencies
├── build_exe.bat             # Windows executable compiler script
├── WhisperLabApp.spec        # PyInstaller specification file
├── LICENSE                   # MIT License
├── data/
│   ├── config.example.json   # Template configuration file
│   ├── config.json           # Local user preferences (git-ignored)
│   ├── input/                # Input audio and video files (.wav, .mp3, .mp4)
│   └── output/               # Generated transcripts (_transkript.txt, .srt, .vtt, .json)
├── docs/                     # Documentation and project journal
├── legacy_scripts/           # Original prototype scripts
├── scripts/                  # Executable CLI scripts and build_exe.py
├── tests/                    # Automated Pytest test suite (78 unit tests)
└── src/                      # Core Python package
    ├── diarization/          # Pyannote DiarizationEngine
    ├── gui/                  # PySide6 (Qt) GUI and tab components
    │   ├── theme.py          # QSS stylesheet and dark theme colors
    │   ├── splash.py         # QSplashScreen with progress pulse
    │   ├── search_highlighter.py  # QSyntaxHighlighter for search matches
    │   ├── styles.py         # Legacy Tk design-system wrapper (backward compat)
    │   └── tabs/             # Tab components (transcribe, edit speakers, record, files, settings)
    ├── recording/            # SoundCard audio recorder and loopback
    ├── transcription/        # WhisperEngine
    └── utils/                # Exporters, config, formatters, system info, and audio player
```

## Model licenses and revisions

Downloaded model weights include a `download_info.json` sidecar file containing revision SHAs and license metadata:

| Model Repository | Task | Revision SHA | License |
| :--- | :--- | :--- | :--- |
| `openai/whisper-large-v3-turbo` | Speech Recognition | `41f01f3fe87f28c78e2fbf8b568835947dd65ed9` | **MIT** |
| `pyannote/speaker-diarization-3.1` | Diarization Pipeline | `84fd25912480287da0247647c3d2b4853cb3ee5d` | **MIT** |
| `pyannote/segmentation-3.0` | Voice Activity & Segmentation | `e66f3d3b9eb0873085418a7b813d3b369bf160bb` | **MIT** |
| `pyannote/wespeaker-voxceleb-resnet34-LM` | Speaker Embeddings | `837717ddb9ff5507820346191109dc79c958d614` | **CC-BY-4.0** |
| `pyannote/speaker-diarization-community-1` | PLDA Speaker Clustering | `3533c8cf8e369892e6b79ff1bf80f7b0286a54ee` | **CC-BY-4.0** |

### Attributions and credits

- **Whisper:** Developed by [OpenAI](https://github.com/openai/whisper) under the MIT License.
- **Pyannote.audio:** Developed by [Hervé Bredin](https://github.com/pyannote/pyannote-audio) under the MIT License.
- **WeSpeaker ResNet34:** Developed by the [WeSpeaker Project](https://github.com/wenet-e2e/wespeaker) and VoxCeleb contributors under the CC-BY-4.0 License.

## Quick start

### 1. Install dependencies

#### Option A: Using `uv` (recommended)
```bash
uv sync
```

#### Option B: Using standard `pip`
```bash
# Install PyTorch with CUDA 12.8 support
pip install torch torchaudio --index-url https://download.pytorch.org/whl/cu128

# Install remaining project dependencies
pip install -r requirements.txt
```

### 2. Launch desktop GUI application
Run the main app:
```bash
# With uv:
uv run python main.py

# With standard Python:
python main.py
```

### 3. Build standalone Windows executable (.exe)
To compile a portable Windows `.exe` bundle:
Double-click `build_exe.bat` or run:
```bash
uv run python scripts/build_exe.py
```
The executable output is written to `dist/WhisperLabApp/WhisperLabApp.exe`.

### 4. Run automated tests
Run unit tests:
```bash
uv run pytest tests/ -v
```

### 5. CLI usage examples

#### Speech transcription (auto-detect language)
```bash
uv run python scripts/transcribe_ffmpeg.py "data/input/podcast.mp3"
```

#### Speech transcription with a specific language
```bash
uv run python scripts/transcribe_ffmpeg.py "data/input/podcast.mp3" english
```

#### Combined transcription and speaker attribution
```bash
uv run python scripts/transcribe_with_speakers.py "data/input/podcast.mp3"
```

#### Format transcript text
```bash
uv run python scripts/format_transcript.py "data/output/podcast_ffmpeg_transkript.txt"
```
