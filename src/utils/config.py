"""
Application Configuration and User Preference Manager.
"""

import json
import os

CONFIG_DIR = os.path.join("data")
CONFIG_PATH = os.path.join(CONFIG_DIR, "config.json")


def load_config() -> dict:
    """Loads JSON config file or returns empty dict if missing/corrupt."""
    if not os.path.exists(CONFIG_PATH):
        return {}
    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:  # noqa: BLE001 - a corrupt config must never crash the app
        print(f"Config load error: {e}")
        return {}


def save_config(updates: dict) -> None:
    """Saves updated key-value pairs into config.json."""
    os.makedirs(CONFIG_DIR, exist_ok=True)
    cfg = load_config()
    cfg.update(updates)
    try:
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=2, ensure_ascii=False)
    except Exception as e:  # noqa: BLE001 - a failing config save must not crash the app
        print(f"Config save error: {e}")
