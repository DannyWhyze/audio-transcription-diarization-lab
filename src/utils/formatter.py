"""
Text formatting utilities for transcripts.
"""

import re


def format_transcript(text: str, sentences_per_paragraph: int = 4) -> str:
    """
    Splits transcript text into paragraphs while preserving speaker tags and timestamps.
    """
    if not text.strip():
        return ""

    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if any(
        line.startswith("[") and ("SPEAKER_" in line or "s - " in line)
        for line in lines
    ):
        return "\n\n".join(lines)

    sentence_pattern = r"(?<=[!?:])\s+|(?<=[.\n])\s+"
    sentences = [s.strip() for s in re.split(sentence_pattern, text) if s.strip()]

    paragraphs = []
    current_paragraph = []

    for idx, sentence in enumerate(sentences, 1):
        current_paragraph.append(sentence)
        if idx % sentences_per_paragraph == 0:
            paragraphs.append(" ".join(current_paragraph))
            current_paragraph = []

    if current_paragraph:
        paragraphs.append(" ".join(current_paragraph))

    return "\n\n".join(paragraphs)


SPEAKER_LINE_PATTERN = re.compile(r"^(\[.*?\]\s+)([^\s:]+)(:.*)$")


def extract_speaker_labels(text: str) -> list[str]:
    """
    Returns unique speaker labels found in '[start - end] LABEL: text' lines,
    in order of first appearance.
    """
    labels = []
    seen = set()
    for line in text.splitlines():
        match = SPEAKER_LINE_PATTERN.match(line)
        if match:
            label = match.group(2)
            if label not in seen:
                seen.add(label)
                labels.append(label)
    return labels


def apply_speaker_names(text: str, mapping: dict) -> str:
    """
    Replaces speaker labels in '[start - end] LABEL: text' lines using the
    given label -> name mapping. Only the label token is replaced; the rest
    of the line (timestamp, spoken text) is left untouched.
    """
    if not mapping:
        return text

    lines = []
    for line in text.splitlines():
        match = SPEAKER_LINE_PATTERN.match(line)
        if match and match.group(2) in mapping:
            prefix, label, rest = match.groups()
            line = f"{prefix}{mapping[label]}{rest}"
        lines.append(line)
    return "\n".join(lines)


def rename_segment_speakers(segments: list, mapping: dict) -> list:
    """
    Returns a new list of segment dicts with the 'speaker' field replaced
    according to mapping. Segments whose speaker isn't in mapping pass
    through unchanged. The input list/dicts are not mutated.
    """
    if not mapping:
        return segments

    return [
        {**seg, "speaker": mapping.get(seg.get("speaker"), seg.get("speaker"))}
        for seg in segments
    ]
