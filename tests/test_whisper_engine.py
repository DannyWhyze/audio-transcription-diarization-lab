from src.transcription.whisper_engine import DEFAULT_SAMPLE_RATE, DEFAULT_WHISPER_PATH


def test_whisper_engine_defaults():
    assert DEFAULT_SAMPLE_RATE == 16000
    assert "openai--whisper-large-v3-turbo" in DEFAULT_WHISPER_PATH
