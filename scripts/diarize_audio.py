"""
CLI Script: Speaker Diarization using src.diarization.DiarizationEngine.
Usage: uv run python scripts/diarize_audio.py <path-to-file>
"""

import os
import sys

import librosa

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.diarization import DiarizationEngine


def main():
    if len(sys.argv) < 2:
        print("Usage: uv run python scripts/diarize_audio.py <path-to-file>")
        sys.exit(1)

    input_file = sys.argv[1]
    if not os.path.exists(input_file):
        print(f"Error: File not found: {input_file}")
        sys.exit(1)

    print(f"Loading audio with Librosa: {input_file}")
    audio_array, sr = librosa.load(input_file, sr=16000, mono=True)

    engine = DiarizationEngine()
    turns = engine.diarize(audio_array, sample_rate=sr)

    print("=" * 50)
    print("SPEAKER TIMELINE:")
    print("=" * 50)
    for turn in turns:
        print(f"[{turn['start']:05.1f}s --> {turn['end']:05.1f}s] {turn['speaker']}")
    print("=" * 50)


if __name__ == "__main__":
    main()
