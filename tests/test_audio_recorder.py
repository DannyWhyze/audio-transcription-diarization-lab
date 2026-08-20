from src.recording import AudioRecorder


def test_audio_recorder_init():
    recorder = AudioRecorder(samplerate=48000)
    assert recorder.samplerate == 48000
