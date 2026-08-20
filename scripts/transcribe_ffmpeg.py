"""
CLI Script: Audio & Video Transcription using FFmpeg stream and src.transcription.WhisperEngine.
Usage: uv run python scripts/transcribe_ffmpeg.py <path-to-file>
"""

import os
import sys
import time

# Ensure src module is importable
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.transcription import WhisperEngine


def main():
    if len(sys.argv) < 2:
        print("Usage: uv run python scripts/transcribe_ffmpeg.py <path-to-file>")
        sys.exit(1)

    input_file = sys.argv[1]
    if not os.path.exists(input_file):
        print(f"Error: File not found: {input_file}")
        sys.exit(1)

    print(f"Loading audio with FFmpeg: {input_file}")
    t0 = time.time()
    audio = WhisperEngine.load_audio_ffmpeg(input_file)
    load_time = time.time() - t0
    print(f"  Audio load time: {load_time:.2f}s | Duration: {len(audio) / 16000:.1f}s")

    engine = WhisperEngine()
    print("Transcribing...")
    result = engine.transcribe(audio, language="german")

    print("=" * 60)
    print(result["text"])
    print("=" * 60)
    print(
        f"  Transcription time: {result['transcribe_time_s']:.2f}s | RTF: {result['rtf']:.3f}x"
    )
    if result["vram_gb"] > 0:
        print(f"  Peak VRAM allocated: {result['vram_gb']:.2f} GB")

    # Save output to data/output/
    output_dir = os.path.join("data", "output")
    os.makedirs(output_dir, exist_ok=True)
    audio_filename = os.path.splitext(os.path.basename(input_file))[0]
    output_path = os.path.join(output_dir, f"{audio_filename}_ffmpeg_transkript.txt")

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(result["text"])
    print(f"Transcript saved to: {output_path}")


if __name__ == "__main__":
    main()
