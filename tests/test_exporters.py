from src.utils.exporters import export_to_json, export_to_srt, export_to_vtt


def test_export_to_srt():
    segments = [
        {"start": 0.0, "end": 2.5, "speaker": "SPEAKER_00", "text": "Hallo Welt."},
        {
            "start": 2.5,
            "end": 5.0,
            "speaker": "SPEAKER_01",
            "text": "Willkommen im Lab.",
        },
    ]
    srt = export_to_srt(segments)
    assert "1\n00:00:00,000 --> 00:00:02,500\n[SPEAKER_00]: Hallo Welt." in srt
    assert "2\n00:00:02,500 --> 00:00:05,000\n[SPEAKER_01]: Willkommen im Lab." in srt


def test_export_to_vtt():
    segments = [
        {"start": 0.0, "end": 2.5, "speaker": "SPEAKER_00", "text": "Hallo Welt."}
    ]
    vtt = export_to_vtt(segments)
    assert vtt.startswith("WEBVTT\n\n")
    assert "00:00:00.000 --> 00:00:02.500" in vtt


def test_export_to_json():
    segments = [{"start": 0.0, "end": 1.0, "text": "Test"}]
    res = export_to_json(segments, {"file": "sample.mp3"})
    assert '"file": "sample.mp3"' in res
    assert '"text": "Test"' in res
