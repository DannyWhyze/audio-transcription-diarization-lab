"""
CLI Script: Download Hugging Face model repository using src.utils.model_downloader.
Usage: uv run python scripts/download_model.py <model-id>
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.utils import download_hf_model


def main():
    if len(sys.argv) > 1:
        target_model = sys.argv[1]
    else:
        target_model = input(
            "Which model repo to download? (e.g. openai/whisper-large-v3-turbo): "
        )

    if target_model.strip():
        download_hf_model(target_model.strip())
    else:
        print("No model ID specified.")


if __name__ == "__main__":
    main()
