"""
Unit tests for DiarizationEngine kwargs handling (num_speakers).
The real Pipeline is never loaded; a fake pipeline captures the call kwargs.
"""

import numpy as np

from src.diarization.pyannote_engine import DiarizationEngine


class _FakeDiarization:
    def itertracks(self, yield_label=True):
        return iter([])


class _FakeOutput:
    def __init__(self):
        self.speaker_diarization = _FakeDiarization()


class _FakePipeline:
    def __init__(self):
        self.calls = []

    def __call__(self, audio_dict, **kwargs):
        self.calls.append(kwargs)
        return _FakeOutput()


def _make_engine() -> DiarizationEngine:
    engine = DiarizationEngine.__new__(DiarizationEngine)
    engine.config_path = "unused"
    engine.device = None
    engine.pipeline = _FakePipeline()
    return engine


def test_diarize_passes_num_speakers_when_valid():
    engine = _make_engine()
    engine.diarize(np.zeros(16000, dtype=np.float32), sample_rate=16000, num_speakers=2)
    assert engine.pipeline.calls[0] == {"num_speakers": 2}


def test_diarize_omits_num_speakers_when_none():
    engine = _make_engine()
    engine.diarize(
        np.zeros(16000, dtype=np.float32), sample_rate=16000, num_speakers=None
    )
    assert engine.pipeline.calls[0] == {}


def test_diarize_omits_num_speakers_when_zero_or_negative():
    for bad in (0, -3):
        engine = _make_engine()
        engine.diarize(
            np.zeros(16000, dtype=np.float32), sample_rate=16000, num_speakers=bad
        )
        assert engine.pipeline.calls[0] == {}


def test_diarize_omits_num_speakers_when_not_an_int():
    engine = _make_engine()
    engine.diarize(
        np.zeros(16000, dtype=np.float32), sample_rate=16000, num_speakers="2"
    )
    assert engine.pipeline.calls[0] == {}
