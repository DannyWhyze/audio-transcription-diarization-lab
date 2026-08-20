"""
CLI Script: Combined Transcription & Diarization using src modules.
Usage: uv run python scripts/transcribe_with_speakers.py <path-to-file>
"""

import os
import sys
import time

import torch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.diarization import DiarizationEngine
from src.transcription import WhisperEngine


def get_speaker(start_time: float, end_time: float, turns: list[dict]) -> str:
    """Finds the speaker with the maximum overlap in the given time range."""
    overlap_durations = {}
    for t in turns:
        overlap_start = max(start_time, t["start"])
        overlap_end = min(end_time, t["end"])
        if overlap_start < overlap_end:
            overlap = overlap_end - overlap_start
            overlap_durations[t["speaker"]] = (
                overlap_durations.get(t["speaker"], 0) + overlap
            )

    if overlap_durations:
        return max(overlap_durations, key=overlap_durations.get)
    return "UNKNOWN"


def main():
    if len(sys.argv) < 2:
        print("Usage: uv run python scripts/transcribe_with_speakers.py <path-to-file>")
        sys.exit(1)

    input_file = sys.argv[1]
    if not os.path.exists(input_file):
        print(f"Error: File not found: {input_file}")
        sys.exit(1)

    print(f"Loading audio with FFmpeg stream: {input_file}")
    t0 = time.time()
    audio_array = WhisperEngine.load_audio_ffmpeg(input_file, sr=16000)
    sr = 16000
    audio_duration = len(audio_array) / sr
    print(
        f"  Audio loaded in {time.time() - t0:.2f}s | Duration: {audio_duration:.1f}s"
    )

    # 1. Diarization
    print("\n[1/2] Speaker Diarization...")
    diarizer = DiarizationEngine()
    speaker_turns = diarizer.diarize(audio_array, sample_rate=sr)

    del diarizer
    torch.cuda.empty_cache()

    # 2. Transcription
    print("\n[2/2] Speech Transcription...")
    transcriber = WhisperEngine()
    result = transcriber.transcribe(audio_array, language="german")

    # 3. Merge Results
    print("\n" + "=" * 50)
    print("FINAL TRANSCRIPT WITH SPEAKERS")
    print("=" * 50 + "\n")

    transcript_lines = []
    chunks = result.get("chunks", [])

    current_speaker = None
    current_text = ""
    current_start = None
    current_end = None

    for chunk in chunks:
        chunk_text = chunk["text"].strip()
        if not chunk_text:
            continue

        chunk_start, chunk_end = chunk["timestamp"]
        if chunk_end is None:
            chunk_end = audio_duration

        speaker = get_speaker(chunk_start, chunk_end, speaker_turns)

        if speaker == current_speaker:
            current_text += " " + chunk_text
            current_end = chunk_end
        else:
            if current_speaker is not None:
                line = f"[{current_start:05.1f}s - {current_end:05.1f}s] {current_speaker}: {current_text}"
                print(line)
                transcript_lines.append(line)

            current_speaker = speaker
            current_start = chunk_start
            current_end = chunk_end
            current_text = chunk_text

    if current_speaker is not None:
        line = f"[{current_start:05.1f}s - {current_end:05.1f}s] {current_speaker}: {current_text}"
        print(line)
        transcript_lines.append(line)

    output_dir = os.path.join("data", "output")
    os.makedirs(output_dir, exist_ok=True)
    audio_filename = os.path.splitext(os.path.basename(input_file))[0]
    output_path = os.path.join(output_dir, f"{audio_filename}_speakers_transkript.txt")

    with open(output_path, "w", encoding="utf-8") as f:
        f.write("\n".join(transcript_lines))

    print(f"\nSaved to: {output_path}")


if __name__ == "__main__":
    main()
