from src.gui.tabs.files_tab import (
    filter_and_sort_files,
    format_time,
    truncate_filename,
)


def test_format_time():
    assert format_time(0) == "00:00"
    assert format_time(59) == "00:59"
    assert format_time(60) == "01:00"
    assert format_time(225) == "03:45"
    assert format_time(3661) == "1:01:01"
    assert format_time(-5) == "00:00"


def test_filter_and_sort_files():
    items = [
        {"name": "audio_1.wav", "size": 100, "mtime": 10},
        {"name": "meeting_notes.mp3", "size": 500, "mtime": 20},
        {"name": "audio_2.wav", "size": 50, "mtime": 15},
    ]
    res_filtered = filter_and_sort_files(items, query="audio", sort_by="Name")
    assert len(res_filtered) == 2
    assert res_filtered[0]["name"] == "audio_1.wav"

    res_sorted_size = filter_and_sort_files(items, query="", sort_by="Size (desc)")
    assert res_sorted_size[0]["name"] == "meeting_notes.mp3"


def test_truncate_filename():
    assert truncate_filename("short.wav", max_chars=20) == "short.wav"
    long_name = "a_very_long_audio_recording_filename_test_2026.wav"
    truncated = truncate_filename(long_name, max_chars=30)
    assert len(truncated) <= 30
    assert truncated.endswith("...wav")
