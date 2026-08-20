"""
Whisper transcription engine supporting Librosa loading and FFmpeg stream decoding.
"""

import os
import shutil
import subprocess
import time

import numpy as np
import torch
from dotenv import load_dotenv
from transformers import pipeline

load_dotenv()
DEFAULT_CACHE_DIR = os.getenv(
    "MODEL_CACHE_DIR", os.getenv("HF_HOME", r"F:\KI_Model\Huggingface")
)
if not os.path.exists(DEFAULT_CACHE_DIR):
    DEFAULT_CACHE_DIR = os.path.abspath("./models")

DEFAULT_WHISPER_PATH = os.path.join(DEFAULT_CACHE_DIR, "openai--whisper-large-v3-turbo")
DEFAULT_SAMPLE_RATE = 16000

FFMPEG_BIN_PATH = os.getenv("FFMPEG_BIN_PATH", r"C:\ffmpeg\bin")
if hasattr(os, "add_dll_directory") and os.path.exists(FFMPEG_BIN_PATH):
    try:
        os.add_dll_directory(FFMPEG_BIN_PATH)
    except (AttributeError, OSError):
        pass


class WhisperEngine:
    def __init__(
        self, model_path: str = DEFAULT_WHISPER_PATH, device: str | None = None
    ):
        self.model_path = model_path
        self.device = device or ("cuda:0" if torch.cuda.is_available() else "cpu")
        self.sample_rate = DEFAULT_SAMPLE_RATE

        print(f"Initializing WhisperEngine ({self.device}) from: {self.model_path}")
        self.pipe = pipeline(
            "automatic-speech-recognition",
            model=self.model_path,
            dtype=torch.float16 if self.device.startswith("cuda") else torch.float32,
            device=self.device,
            chunk_length_s=30,
            batch_size=8,
        )
        self.pipe.model.generation_config.max_new_tokens = 256

        # Warmup pipeline
        _ = self.pipe(
            np.zeros(16000, dtype=np.float32), generate_kwargs={"temperature": 0.0}
        )
        if self.device.startswith("cuda"):
            torch.cuda.synchronize()

    @staticmethod
    def load_audio_ffmpeg(file_path: str, sr: int = DEFAULT_SAMPLE_RATE) -> np.ndarray:
        """
        Decodes audio/video directly into a mono float32 numpy array using FFmpeg streaming.
        """
        bin_name = "ffmpeg.exe" if hasattr(os, "startfile") else "ffmpeg"
        custom_exe = os.path.join(FFMPEG_BIN_PATH, bin_name)
        ffmpeg_cmd = custom_exe if os.path.exists(custom_exe) else (shutil.which("ffmpeg") or "ffmpeg")

        cmd = [
            ffmpeg_cmd,
            "-nostdin",
            "-threads",
            "0",
            "-i",
            file_path,
            "-f",
            "s16le",
            "-ac",
            "1",
            "-ar",
            str(sr),
            "-",
        ]

        try:
            process = subprocess.Popen(
                cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE
            )
            out, err = process.communicate()
            if process.returncode != 0:
                raise RuntimeError(
                    f"FFmpeg decoding failed: {err.decode('utf-8', errors='ignore')}"
                )
        except Exception as e:  # noqa: BLE001 - wrap any FFmpeg failure as RuntimeError
            raise RuntimeError(f"Failed to execute FFmpeg: {e}")

        return np.frombuffer(out, dtype=np.int16).astype(np.float32) / 32768.0

    def transcribe(self, audio_data: np.ndarray, language: str | None = None) -> dict:
        """
        Transcribes a float32 audio numpy array.
        If language is None or 'auto', Whisper detects the language automatically.
        """
        t0 = time.time()
        gen_kwargs = {"temperature": 0.0}
        if language and language.lower() not in (
            "auto",
            "none",
            "automatisch erkennen",
        ):
            gen_kwargs["language"] = language.lower()

        result = self.pipe(
            audio_data,
            generate_kwargs=gen_kwargs,
            return_timestamps=True,
        )
        transcribe_time = time.time() - t0
        audio_duration = len(audio_data) / self.sample_rate

        return {
            "text": result["text"].strip(),
            "chunks": result.get("chunks", []),
            "duration_s": audio_duration,
            "transcribe_time_s": transcribe_time,
            "rtf": transcribe_time / audio_duration if audio_duration > 0 else 0,
            "vram_gb": torch.cuda.max_memory_allocated() / 1024**3
            if self.device.startswith("cuda")
            else 0.0,
        }
