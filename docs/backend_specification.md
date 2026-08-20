# Backend architecture specification

This document specifies the technical architecture, module file paths, data structures, and Python API contracts for the core package in `src/`.

## Package structure

The backend is built as an independent Python package in `src/`. It separates processing logic, model engines, file exporters, audio recording, and hardware polling from the PySide6 presentation layer.

```
src/
├── diarization/
│   ├── __init__.py
│   └── pyannote_engine.py      # Pyannote speaker diarization
├── recording/
│   ├── __init__.py
│   └── audio_recorder.py       # WASAPI audio capture and live VU meters
├── transcription/
│   ├── __init__.py
│   └── whisper_engine.py       # HuggingFace Whisper transcription
└── utils/
    ├── __init__.py
    ├── audio_player.py         # Thread-safe audio player engine
    ├── config.py               # JSON configuration management
    ├── exporters.py            # Transcript export to TXT, SRT, VTT, JSON
    ├── formatter.py            # Text formatting and speaker renaming
    └── system_info.py          # Real-time CUDA VRAM and RAM status
```

---

## 1. Transcription engine (`src/transcription/whisper_engine.py`)

### Dependencies and constants
- **Dependencies.** `transformers.pipeline`, `torch`, `numpy`, `dotenv`, `subprocess`.
- **Default cache directory.** `MODEL_CACHE_DIR` environment variable, falling back to `HF_HOME` or `./models/openai--whisper-large-v3-turbo`.
- **Audio sample rate.** `16000` Hz mono float32.

### API Contract

#### `WhisperEngine.__init__(model_path: str = DEFAULT_WHISPER_PATH, device: str | None = None)`
- **`model_path`** (`str`). Local path or HuggingFace ID for the Whisper model.
- **`device`** (`str | None`). Target device string (`"cuda:0"` or `"cpu"`). Defaults to CUDA if available.
- **Behavior.** Initializes a HuggingFace `automatic-speech-recognition` pipeline with `chunk_length_s=30`, `batch_size=8`, and `torch.float16` on CUDA (`torch.float32` on CPU). Runs a 1-second silence warmup inference upon initialization.

#### `WhisperEngine.load_audio_ffmpeg(file_path: str, sr: int = 16000) -> np.ndarray`
- **Inputs.** File path string, target sample rate integer.
- **Output.** 1D `numpy.ndarray` of dtype `float32`, normalized to `[-1.0, 1.0]`.
- **Implementation details.** Invokes FFmpeg via `subprocess.Popen` with arguments `["-f", "s16le", "-ac", "1", "-ar", str(sr), "-"]`. Converts output buffer `np.int16` to `np.float32 / 32768.0`.

#### `WhisperEngine.transcribe(audio_data: np.ndarray, language: str | None = None) -> dict`
- **Inputs.** 1D float32 audio array, optional language string (`None` or `"auto"` for automatic detection).
- **Return schema.**
  ```python
  {
      "text": str,                      # Full transcript text
      "chunks": list[dict],             # Segments: [{"text": str, "timestamp": (float, float)}]
      "duration_s": float,              # Audio length in seconds
      "transcribe_time_s": float,       # Processing duration in seconds
      "rtf": float,                     # Real-Time Factor (transcribe_time_s / duration_s)
      "vram_gb": float                  # Peak PyTorch VRAM allocated in GB
  }
  ```

---

## 2. Speaker diarization engine (`src/diarization/pyannote_engine.py`)

### Dependencies and constants
- **Dependencies.** `pyannote.audio.Pipeline`, `torch`, `numpy`, `dotenv`.
- **Default cache directory.** `./models/pyannote--speaker-diarization-3.1/config.yaml`.

### API Contract

#### `DiarizationEngine.__init__(config_path: str = DEFAULT_DIARIZATION_PATH, device: str | None = None)`
- **`config_path`** (`str`). Path to `config.yaml` or HuggingFace repository name.
- **`device`** (`str | None`). Target device string (`"cuda"` or `"cpu"`).

#### `DiarizationEngine.diarize(audio_array: np.ndarray, sample_rate: int = 16000, num_speakers: int | None = None) -> list[dict]`
- **Inputs.** 1D float32 audio array, sample rate integer, optional `num_speakers` integer constraint.
- **Return schema.** List of turn dictionaries:
  ```python
  [
      {
          "start": float,    # Segment start time in seconds
          "end": float,      # Segment end time in seconds
          "speaker": str     # Speaker label (e.g. "SPEAKER_00")
      }
  ]
  ```

---

## 3. Audio recorder engine (`src/recording/audio_recorder.py`)

### Dependencies and constants
- **Dependencies.** `soundcard`, `numpy`, `scipy.io.wavfile`, `threading`.

### API Contract

#### `AudioRecorder.__init__()`
- Instantiates background recording state variables (`is_recording`, `is_paused`, `frames_buffer`).

#### `AudioRecorder.start_recording(mic_device_name: str | None, sys_device_name: str | None, rec_mode: str, vu_callback: Callable[[float], None] | None = None)`
- **`rec_mode`** (`str`). `"mic_only"`, `"system_only"`, or `"both"`.
- **`vu_callback`** (`Callable`). Callback receiving normalized peak amplitude floats (`0.0` to `1.0`) at 20 Hz.
- **Behavior.** Launches a daemon background thread capturing audio via `soundcard`.

#### `AudioRecorder.stop_recording(output_wav_path: str) -> str`
- Stops background recording thread, flattens audio frame buffer, normalizes, and writes a 16-bit WAV file to `output_wav_path`. Returns output file path string.

---

## 4. In-app audio player engine (`src/utils/audio_player.py`)

### Dependencies and constants
- **Dependencies.** `sounddevice`, `soundfile`, `threading`.

### API Contract

#### `AudioPlayerEngine`
- **Thread safety.** All internal state mutations use `self._lock = threading.Lock()`.

#### `AudioPlayerEngine.load(filepath: str) -> bool`
- Opens `soundfile.SoundFile(filepath)`. Catches unsupported container formats (`.m4a`, `.mp4`) or corrupt files and returns `False`. Returns `True` on success.

#### `AudioPlayerEngine.play() -> None`
- Starts background `sounddevice.OutputStream` with callback supplying audio samples from the opened file buffer.

#### `AudioPlayerEngine.pause() -> None`
- Pauses stream output while preserving frame position.

#### `AudioPlayerEngine.stop() -> None`
- Stops playback stream and rewinds position to 0.

#### `AudioPlayerEngine.seek(position_s: float) -> None`
- Moves playback read pointer to `int(position_s * samplerate)`.

#### `AudioPlayerEngine.set_volume(volume: float) -> None`
- Sets output volume multiplier clamped to `[0.0, 1.0]`.

#### `AudioPlayerEngine.close() -> None`
- Aborts active `OutputStream`, calls `sf.SoundFile.close()`, and sets file handle to `None` to release Windows file handle locks.

---

## 5. Exporters, formatters, and utilities (`src/utils/`)

### Formatter (`src/utils/formatter.py`)

#### `format_transcript(text: str, sentences_per_paragraph: int = 4) -> str`
- Group sentences into paragraphs separated by double newlines (`\n\n`), preserving speaker lines (`[00:00 - 00:05] SPEAKER_00: ...`).

#### `extract_speaker_labels(text: str) -> list[str]`
- Matches regex `^(\[.*?\]\s+)([^\s:]+)(:.*)$` to find unique speaker labels in order of appearance.

#### `apply_speaker_names(text: str, mapping: dict[str, str]) -> str`
- Replaces speaker label tokens in formatted transcript text using `mapping`.

#### `rename_segment_speakers(segments: list[dict], mapping: dict[str, str]) -> list[dict]`
- Returns a new list of segment dictionaries with updated `"speaker"` values without mutating inputs.

### Exporters (`src/utils/exporters.py`)

#### `export_to_srt(segments: list[dict]) -> str`
- Formats segments into SubRip `.srt` string with comma decimal timestamps (`HH:MM:SS,mmm`).

#### `export_to_vtt(segments: list[dict]) -> str`
- Formats segments into WebVTT `.vtt` string with dot decimal timestamps (`WEBVTT\n\nHH:MM:SS.mmm`).

#### `export_to_json(segments: list[dict], metadata: dict | None = None) -> str`
- Returns formatted JSON string containing `{"metadata": metadata or {}, "segments": segments}`.

### System info (`src/utils/system_info.py`)

#### `open_file_or_folder(path: str) -> None`
- Opens a file or directory using the operating system default application cross-platform (Windows `os.startfile`, macOS `open`, Linux `xdg-open`).

#### `get_hardware_status() -> dict`
- **Return schema.**
  ```python
  {
      "gpu_name": str,       # e.g. "NVIDIA GeForce RTX 4080"
      "vram_pct": float,     # Used VRAM / Total VRAM (0.0 to 1.0)
      "vram_text": str,      # e.g. "1.26 / 15.92 GB (7%)"
      "ram_pct": float,      # RAM percent (0.0 to 1.0)
      "ram_text": str        # e.g. "12.4 / 31.9 GB (38%)"
  }
  ```
- **Implementation.** Uses `torch.cuda.mem_get_info(0)` for physical GPU VRAM and `psutil.virtual_memory()` for system RAM.

### Configuration persistence (`src/utils/config.py`)

#### `load_config() -> dict`
- Loads `data/config.json`. Returns fallback defaults if missing or invalid:
  ```python
  {
      "keep_models_in_vram": False,
      "language": "auto",
      "hf_token": "",
      "mic_device": None,
      "sys_device": None,
      "rec_mode": "both"
  }
  ```

#### `save_config(cfg: dict) -> None`
- Writes updated dictionary to `data/config.json` with indentation.
