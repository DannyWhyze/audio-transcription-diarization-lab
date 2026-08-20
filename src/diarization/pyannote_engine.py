"""
Pyannote speaker diarization engine.
"""

import os
import time

import numpy as np
import torch
from dotenv import load_dotenv
from pyannote.audio import Pipeline

load_dotenv()
DEFAULT_CACHE_DIR = os.getenv(
    "MODEL_CACHE_DIR", os.getenv("HF_HOME", r"F:\KI_Model\Huggingface")
)
if not os.path.exists(DEFAULT_CACHE_DIR):
    DEFAULT_CACHE_DIR = os.path.abspath("./models")

DEFAULT_DIARIZATION_PATH = os.path.join(
    DEFAULT_CACHE_DIR, "pyannote--speaker-diarization-3.1", "config.yaml"
)


class DiarizationEngine:
    def __init__(
        self, config_path: str = DEFAULT_DIARIZATION_PATH, device: str | None = None
    ):
        os.environ["HF_HOME"] = DEFAULT_CACHE_DIR
        os.environ["HF_HUB_OFFLINE"] = "1"

        self.config_path = config_path
        self.device = torch.device(
            device or ("cuda" if torch.cuda.is_available() else "cpu")
        )

        print(
            f"Initializing DiarizationEngine ({self.device}) from: {self.config_path}"
        )
        self.pipeline = Pipeline.from_pretrained(self.config_path)
        self.pipeline.to(self.device)

    def diarize(
        self,
        audio_array: np.ndarray,
        sample_rate: int = 16000,
        num_speakers: int | None = None,
    ) -> list[dict]:
        """
        Runs speaker diarization on a 1D float32 audio numpy array and returns a list of speaker turns.
        Optionally accepts num_speakers to constrain speaker clustering.
        """
        t0 = time.time()
        waveform = torch.from_numpy(audio_array).unsqueeze(0)
        audio_dict = {"waveform": waveform, "sample_rate": sample_rate}

        kwargs = {}
        if (
            num_speakers is not None
            and isinstance(num_speakers, int)
            and num_speakers > 0
        ):
            kwargs["num_speakers"] = num_speakers

        output = self.pipeline(audio_dict, **kwargs)
        diarization = getattr(output, "speaker_diarization", output)

        speaker_turns = []
        for turn, _, speaker in diarization.itertracks(yield_label=True):
            speaker_turns.append(
                {
                    "start": turn.start,
                    "end": turn.end,
                    "speaker": speaker,
                }
            )

        print(
            f"  -> Found {len(speaker_turns)} speaker segments in {time.time() - t0:.1f}s."
        )
        return speaker_turns
