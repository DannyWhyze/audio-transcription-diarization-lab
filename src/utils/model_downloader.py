"""
Hugging Face model downloader with license sidecar tracking.
"""

import json
import os
from datetime import UTC, datetime

from dotenv import load_dotenv
from huggingface_hub import HfApi, snapshot_download

DEFAULT_CACHE_DIR = r"F:\KI_Model\Huggingface"


def write_download_info(
    target_dir: str, model_id: str, token: str | None = None
) -> None:
    """
    Records exact revision SHA and license metadata into download_info.json.
    """
    info = {
        "repo_id": model_id,
        "downloaded_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "revision": None,
        "license": None,
        "last_modified": None,
    }

    try:
        meta = HfApi().model_info(repo_id=model_id, token=token)
        info["revision"] = meta.sha
        info["last_modified"] = str(getattr(meta, "last_modified", None))
        card = getattr(meta, "card_data", None)
        if card is not None:
            info["license"] = getattr(card, "license", None) or (
                card.get("license") if hasattr(card, "get") else None
            )
    except Exception as e:  # noqa: BLE001 - bookkeeping must never break the download
        print(f"Notice: Could not determine revision info ({e})")

    path = os.path.join(target_dir, "download_info.json")
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(info, handle, indent=2, ensure_ascii=False)

    print(f"Revision:  {info['revision']}")
    print(f"License:   {info['license']}")
    print(f"Log file:  {path}")


def download_hf_model(model_id: str, cache_dir: str = DEFAULT_CACHE_DIR) -> str:
    """
    Downloads a Hugging Face model repository to the target directory.
    """
    print("\n--- Hugging Face Model Downloader ---")
    load_dotenv()
    token = os.getenv("HF_TOKEN")

    target_dir = os.path.join(cache_dir, model_id.replace("/", "--"))
    os.makedirs(target_dir, exist_ok=True)

    local_path = snapshot_download(
        repo_id=model_id,
        local_dir=target_dir,
        token=token,
        max_workers=8,
    )

    print(f"\nSuccess! Model saved to:\n{local_path}")
    write_download_info(target_dir, model_id, token)
    return local_path
