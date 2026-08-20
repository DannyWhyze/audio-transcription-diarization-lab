from src.recording.audio_recorder import get_available_audio_devices


def test_get_available_audio_devices():
    devices = get_available_audio_devices()
    assert isinstance(devices, dict)
    assert "mics" in devices
    assert "loopback" in devices
    assert len(devices["mics"]) > 0
    assert len(devices["loopback"]) > 0
