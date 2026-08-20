from src.utils.config import load_config, save_config


def test_save_and_load_config(tmp_path):
    # Test saving and loading configuration
    test_data = {
        "mic_device": "Mic Test 1",
        "sys_device": "Loopback Test 1",
        "custom_input_dir": r"C:\Custom\Input",
        "custom_output_dir": r"C:\Custom\Output",
    }
    save_config(test_data)
    loaded = load_config()
    assert loaded.get("mic_device") == "Mic Test 1"
    assert loaded.get("sys_device") == "Loopback Test 1"
    assert loaded.get("custom_input_dir") == r"C:\Custom\Input"
    assert loaded.get("custom_output_dir") == r"C:\Custom\Output"
