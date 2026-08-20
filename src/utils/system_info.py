import os
import platform
import subprocess

import psutil
import torch


def open_file_or_folder(path: str) -> None:
    """
    Opens a file or directory using the operating system's default application cross-platform.
    Supports Windows (os.startfile), macOS (open), and Linux (xdg-open).
    """
    sys_name = platform.system()
    if sys_name == "Windows" and hasattr(os, "startfile"):
        os.startfile(path)
    elif sys_name == "Darwin":
        subprocess.run(["open", path], check=True)
    else:
        subprocess.run(["xdg-open", path], check=True)



def get_hardware_status() -> dict:
    ram = psutil.virtual_memory()
    ram_pct = ram.percent / 100.0

    if torch.cuda.is_available():
        gpu_name = torch.cuda.get_device_name(0)
        try:
            free_mem, total_mem = torch.cuda.mem_get_info(0)
            used_mem = total_mem - free_mem
        except Exception:  # noqa: BLE001 - fallback if driver query fails
            total_mem = torch.cuda.get_device_properties(0).total_memory
            used_mem = torch.cuda.memory_allocated(0)

        vram_pct = used_mem / total_mem if total_mem > 0 else 0.0
        vram_text = f"{used_mem / 1024**3:.2f} / {total_mem / 1024**3:.2f} GB ({int(vram_pct * 100)}%)"
    else:
        gpu_name = "CPU Modus (Keine CUDA GPU)"
        vram_pct = 0.0
        vram_text = "N/A (CPU)"

    return {
        "gpu_name": gpu_name,
        "vram_pct": vram_pct,
        "vram_text": vram_text,
        "ram_pct": ram_pct,
        "ram_text": f"{ram.used / 1024**3:.1f} / {ram.total / 1024**3:.1f} GB ({ram.percent}%)",
    }
