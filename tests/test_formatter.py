from src.utils.formatter import (
    apply_speaker_names,
    extract_speaker_labels,
    format_transcript,
    rename_segment_speakers,
)


def test_format_transcript_empty():
    assert format_transcript("") == ""
    assert format_transcript("   ") == ""


def test_format_transcript_basic():
    raw = "Sentence one. Sentence two! Sentence three? Sentence four. Sentence five."
    result = format_transcript(raw, sentences_per_paragraph=4)
    assert "\n\n" in result
    assert "Sentence one." in result


def test_format_transcript_with_speaker_timestamps():
    raw = "[00.0s - 05.0s] SPEAKER_00: Hello world.\n[05.0s - 10.0s] SPEAKER_01: Hi there."
    result = format_transcript(raw)
    assert "[00.0s - 05.0s] SPEAKER_00: Hello world." in result
    assert "[05.0s - 10.0s] SPEAKER_01: Hi there." in result
    assert "\n\n" in result


def test_extract_speaker_labels_empty():
    assert extract_speaker_labels("") == []


def test_extract_speaker_labels_two_labels_in_order():
    raw = "[00.0s - 05.0s] SPEAKER_00: Hello world.\n[05.0s - 10.0s] SPEAKER_01: Hi there."
    assert extract_speaker_labels(raw) == ["SPEAKER_00", "SPEAKER_01"]


def test_extract_speaker_labels_dedup_repeated_speaker():
    raw = (
        "[00.0s - 05.0s] SPEAKER_00: Hello world.\n"
        "[05.0s - 10.0s] SPEAKER_01: Hi there.\n"
        "[10.0s - 12.0s] SPEAKER_00: Again."
    )
    assert extract_speaker_labels(raw) == ["SPEAKER_00", "SPEAKER_01"]


def test_extract_speaker_labels_no_speaker_lines():
    raw = "Just plain prose. No timestamps or speakers here."
    assert extract_speaker_labels(raw) == []


def test_apply_speaker_names_empty_mapping_returns_unchanged():
    raw = "[00.0s - 05.0s] SPEAKER_00: Hello world."
    assert apply_speaker_names(raw, {}) == raw


def test_apply_speaker_names_partial_mapping():
    raw = "[00.0s - 05.0s] SPEAKER_00: Hello world.\n[05.0s - 10.0s] SPEAKER_01: Hi there."
    result = apply_speaker_names(raw, {"SPEAKER_00": "Anna"})
    assert "[00.0s - 05.0s] Anna: Hello world." in result
    assert "[05.0s - 10.0s] SPEAKER_01: Hi there." in result


def test_apply_speaker_names_mapping_key_not_present_is_noop():
    raw = "[00.0s - 05.0s] SPEAKER_00: Hello world."
    result = apply_speaker_names(raw, {"SPEAKER_99": "Ghost"})
    assert result == raw


def test_apply_speaker_names_does_not_touch_spoken_text():
    raw = "[00.0s - 05.0s] SPEAKER_01: I said SPEAKER_00 in the room."
    result = apply_speaker_names(raw, {"SPEAKER_00": "Anna"})
    assert result == raw


def test_rename_segment_speakers_empty_mapping_returns_unchanged():
    segments = [{"start": 0.0, "end": 1.0, "speaker": "SPEAKER_00", "text": "hi"}]
    assert rename_segment_speakers(segments, {}) == segments


def test_rename_segment_speakers_renames_matching():
    segments = [
        {"start": 0.0, "end": 1.0, "speaker": "SPEAKER_00", "text": "hi"},
        {"start": 1.0, "end": 2.0, "speaker": "SPEAKER_01", "text": "yo"},
    ]
    result = rename_segment_speakers(segments, {"SPEAKER_00": "Anna"})
    assert result[0]["speaker"] == "Anna"
    assert result[1]["speaker"] == "SPEAKER_01"


def test_rename_segment_speakers_does_not_mutate_original():
    segments = [{"start": 0.0, "end": 1.0, "speaker": "SPEAKER_00", "text": "hi"}]
    rename_segment_speakers(segments, {"SPEAKER_00": "Anna"})
    assert segments[0]["speaker"] == "SPEAKER_00"
