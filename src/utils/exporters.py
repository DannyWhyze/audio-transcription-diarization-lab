"""
Transcript Exporters for SRT, VTT, and JSON Formats.
"""

import json
from typing import Any


def _format_timestamp(seconds: float, decimal_marker: str = ",") -> str:
    hrs = int(seconds // 3600)
    mins = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    millis = round((seconds - int(seconds)) * 1000)
    return f"{hrs:02d}:{mins:02d}:{secs:02d}{decimal_marker}{millis:03d}"


def export_to_srt(segments: list[dict[str, Any]]) -> str:
    lines = []
    for i, seg in enumerate(segments, 1):
        start = _format_timestamp(seg.get("start", 0.0), ",")
        end = _format_timestamp(seg.get("end", 0.0), ",")
        speaker = seg.get("speaker", "")
        spk_str = f"[{speaker}]: " if speaker else ""
        text = seg.get("text", "").strip()
        lines.append(f"{i}\n{start} --> {end}\n{spk_str}{text}\n")
    return "\n".join(lines)


def export_to_vtt(segments: list[dict[str, Any]]) -> str:
    lines = ["WEBVTT\n"]
    for seg in segments:
        start = _format_timestamp(seg.get("start", 0.0), ".")
        end = _format_timestamp(seg.get("end", 0.0), ".")
        speaker = seg.get("speaker", "")
        spk_str = f"[{speaker}]: " if speaker else ""
        text = seg.get("text", "").strip()
        lines.append(f"{start} --> {end}\n{spk_str}{text}\n")
    return "\n".join(lines)


def export_to_json(
    segments: list[dict[str, Any]], metadata: dict[str, Any] | None = None
) -> str:
    data = {"metadata": metadata or {}, "segments": segments}
    return json.dumps(data, indent=2, ensure_ascii=False)
