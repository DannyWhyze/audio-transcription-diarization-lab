"""
CLI Script: Format continuous transcript text using src.utils.format_transcript.
Usage: uv run python scripts/format_transcript.py <path-to-transcript.txt>
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.utils import format_transcript


def main():
    if len(sys.argv) < 2:
        print(
            "Usage: uv run python scripts/format_transcript.py <path-to-transcript.txt>"
        )
        sys.exit(1)

    input_file = sys.argv[1]
    if not os.path.exists(input_file):
        print(f"Error: File not found: {input_file}")
        sys.exit(1)

    print(f"Reading transcript file: {input_file}")
    with open(input_file, "r", encoding="utf-8") as f:
        raw_text = f.read()

    formatted_text = format_transcript(raw_text)

    output_dir = os.path.join("data", "output")
    os.makedirs(output_dir, exist_ok=True)
    base_name = os.path.splitext(os.path.basename(input_file))[0]
    output_path = os.path.join(output_dir, f"{base_name}_formatiert.txt")

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(formatted_text)

    print(f"Formatted transcript saved to: {output_path}")


if __name__ == "__main__":
    main()
