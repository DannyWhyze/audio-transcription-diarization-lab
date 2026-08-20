from unittest.mock import patch

from src.utils.system_info import get_hardware_status, open_file_or_folder


def test_get_hardware_status():
    status = get_hardware_status()
    assert isinstance(status, dict)
    assert "gpu_name" in status
    assert "vram_pct" in status
    assert "vram_text" in status
    assert "ram_pct" in status
    assert "ram_text" in status
    assert 0.0 <= status["ram_pct"] <= 1.0


def test_open_file_or_folder_cross_platform():
    with (
        patch("platform.system", return_value="Windows"),
        patch("os.startfile", create=True) as mock_startfile,
    ):
        open_file_or_folder("dummy_path")
        mock_startfile.assert_called_once_with("dummy_path")

    with (
        patch("platform.system", return_value="Darwin"),
        patch("subprocess.run") as mock_subproc,
    ):
        open_file_or_folder("dummy_path")
        mock_subproc.assert_called_once_with(["open", "dummy_path"], check=True)

    with (
        patch("platform.system", return_value="Linux"),
        patch("subprocess.run") as mock_subproc,
    ):
        open_file_or_folder("dummy_path")
        mock_subproc.assert_called_once_with(["xdg-open", "dummy_path"], check=True)

