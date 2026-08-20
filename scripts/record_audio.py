"""
CLI Script: Record System Audio and/or Microphone into data/input/ directory.
Usage: uv run python scripts/record_audio.py [optional-output-filename.wav] [both|system_only|mic_only]
"""

import os
import sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.recording import AudioRecorder


def main():
    output_dir = os.path.join("data", "input")
    os.makedirs(output_dir, exist_ok=True)

    mode = "both"
    output_path = None

    for arg in sys.argv[1:]:
        if arg.lower() in ("both", "system_only", "mic_only"):
            mode = arg.lower()
        else:
            filename = arg
            if not filename.lower().endswith(".wav"):
                filename += ".wav"
            output_path = os.path.join(output_dir, os.path.basename(filename))

    if not output_path:
        timestamp = datetime.now().astimezone().strftime("%Y%m%d_%H%M%S")
        output_path = os.path.join(output_dir, f"aufnahme_{timestamp}.wav")

    recorder = AudioRecorder()
    recorder.record_system_and_mic(output_path, mode=mode)


if __name__ == "__main__":
    main()
