import importlib.metadata
import sys

# Disable torchcodec so HuggingFace never attempts to load uncompiled C++ libraries
sys.modules["torchcodec"] = None

# Safely override importlib.metadata.version for torchcodec
_orig_version = importlib.metadata.version


def _safe_version(distribution_name):
    if distribution_name == "torchcodec":
        raise importlib.metadata.PackageNotFoundError(distribution_name)
    return _orig_version(distribution_name)


importlib.metadata.version = _safe_version

# Patch transformers.utils.import_utils.is_torchcodec_available
try:
    import transformers.utils.import_utils as _import_utils

    _import_utils.is_torchcodec_available = lambda: False
except Exception:  # noqa: BLE001, S110 - the runtime hook patch is best-effort
    pass
