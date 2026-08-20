"""Unit tests for the in-app audio playback engine (audio device mocked away)."""

import struct
import wave
from unittest.mock import Mock

import numpy as np
import pytest
import sounddevice as sd

from src.utils.audio_player import AudioPlayerEngine

_SAMPLERATE = 8000
_AMPLITUDE = 10000


def _write_wav(path, seconds=1.0, samplerate=_SAMPLERATE, channels=1):
    """Writes a small PCM WAV with constant amplitude using only the stdlib."""
    total_frames = int(seconds * samplerate)
    sample = struct.pack("<h", _AMPLITUDE)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(channels)
        w.setsampwidth(2)
        w.setframerate(samplerate)
        w.writeframes(sample * total_frames * channels)
    return path


@pytest.fixture
def engine(tmp_path, monkeypatch):
    """An AudioPlayerEngine with sounddevice.OutputStream replaced by a Mock."""
    wav_file = _write_wav(tmp_path / "silence.wav")
    streams = []

    def make_stream(**kwargs):
        stream = Mock()
        stream.callback = kwargs.get("callback")
        streams.append(stream)
        return stream

    monkeypatch.setattr(
        "src.utils.audio_player.sd.OutputStream",
        Mock(side_effect=make_stream),
    )
    engine = AudioPlayerEngine()
    assert engine.load(str(wav_file)) is True
    return engine, streams


def _call_callback(engine, streams, frames=100, channels=1):
    """Invokes the current stream's audio callback like PortAudio would."""
    outdata = np.zeros((frames, channels), dtype="float32")
    streams[-1].callback(outdata, frames, None, None)
    return outdata


def _expected_amplitude(volume=1.0):
    return (_AMPLITUDE / 32768.0) * volume


def test_load_success_and_duration(engine):
    eng, _ = engine
    assert eng.is_loaded()
    assert eng.get_duration_s() == pytest.approx(1.0)
    assert eng.get_position_s() == 0.0


def test_load_rejects_unsupported_or_corrupt_files(tmp_path):
    eng = AudioPlayerEngine()
    broken = tmp_path / "broken.m4a"
    broken.write_bytes(b"this is not a real audio file")
    assert eng.load(str(broken)) is False
    assert not eng.is_loaded()
    assert eng.load(str(tmp_path / "missing.wav")) is False


def test_play_without_loaded_file():
    eng = AudioPlayerEngine()
    assert eng.play() is False
    assert not eng.is_playing()


def test_state_machine(engine):
    eng, _ = engine
    assert not eng.is_playing()
    assert eng.play() is True
    assert eng.is_playing()
    eng.pause()
    assert not eng.is_playing()
    assert eng.play() is True
    assert eng.is_playing()
    eng.stop()
    assert not eng.is_playing()
    assert eng.get_position_s() == 0.0


def test_position_tracking(engine):
    eng, streams = engine
    eng.play()
    _call_callback(eng, streams, frames=100)
    assert eng.get_position_s() == pytest.approx(100 / _SAMPLERATE)


def test_pause_keeps_position_and_resume_continues(engine):
    eng, streams = engine
    eng.play()
    _call_callback(eng, streams, frames=200)
    eng.pause()
    assert eng.get_position_s() == pytest.approx(200 / _SAMPLERATE)
    eng.play()
    _call_callback(eng, streams, frames=100)
    assert eng.get_position_s() == pytest.approx(300 / _SAMPLERATE)


def test_seek_clamps_and_tracks(engine):
    eng, _ = engine
    eng.seek(0.5)
    assert eng.get_position_s() == pytest.approx(0.5)
    eng.seek(-5.0)
    assert eng.get_position_s() == 0.0
    eng.seek(99.0)
    assert eng.get_position_s() == pytest.approx(1.0)


def test_seek_while_playing_restarts_stream(engine):
    eng, streams = engine
    eng.play()
    eng.seek(0.25)
    assert eng.is_playing()
    assert eng.get_position_s() == pytest.approx(0.25)
    _call_callback(eng, streams, frames=100)
    assert eng.get_position_s() == pytest.approx(0.25 + 100 / _SAMPLERATE)


def test_volume_scales_output(engine):
    eng, streams = engine
    eng.set_volume(0.5)
    eng.play()
    outdata = _call_callback(eng, streams, frames=100)
    assert np.allclose(outdata, _expected_amplitude(0.5))


def test_volume_clamps_to_range(engine):
    eng, streams = engine
    eng.set_volume(2.0)
    eng.play()
    outdata = _call_callback(eng, streams, frames=50)
    assert np.allclose(outdata, _expected_amplitude(1.0))
    eng.set_volume(-1.0)
    outdata = _call_callback(eng, streams, frames=50)
    assert np.allclose(outdata, 0.0)


def test_callback_outputs_silence_while_paused(engine):
    eng, streams = engine
    eng.play()
    eng.pause()
    outdata = _call_callback(eng, streams, frames=100)
    assert np.allclose(outdata, 0.0)


def test_eof_stops_and_fires_finished_callback(engine):
    eng, streams = engine
    finished = Mock()
    eng.finished_callback = finished
    eng.play()
    for _ in range(8):
        _call_callback(eng, streams, frames=1000)
    with pytest.raises(sd.CallbackStop):
        _call_callback(eng, streams, frames=1000)
    assert not eng.is_playing()
    assert eng.get_position_s() == pytest.approx(1.0)
    finished.assert_called_once()


def test_play_after_eof_restarts_from_beginning(engine):
    eng, streams = engine
    eng.play()
    with pytest.raises(sd.CallbackStop):
        _call_callback(eng, streams, frames=_SAMPLERATE + 1000)
    assert eng.get_position_s() == pytest.approx(1.0)
    assert eng.play() is True
    assert eng.get_position_s() == 0.0
    _call_callback(eng, streams, frames=100)
    assert eng.get_position_s() == pytest.approx(100 / _SAMPLERATE)


def test_stop_rewinds_position(engine):
    eng, streams = engine
    eng.play()
    _call_callback(eng, streams, frames=500)
    eng.stop()
    assert eng.get_position_s() == 0.0
    assert not eng.is_playing()


def test_close_releases_file_and_resets_state(engine):
    eng, _ = engine
    eng.play()
    eng.close()
    assert not eng.is_loaded()
    assert not eng.is_playing()
    assert eng.get_duration_s() == 0.0
    assert eng.play() is False


def test_loading_new_file_replaces_previous(engine, tmp_path):
    eng, _ = engine
    other = _write_wav(tmp_path / "other.wav", seconds=2.0)
    assert eng.load(str(other)) is True
    assert eng.get_duration_s() == pytest.approx(2.0)
    assert eng.get_position_s() == 0.0
