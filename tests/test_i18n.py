from src.gui.i18n import STRINGS, get_language, t
from src.utils import config as config_module


def test_t_returns_correct_string_for_known_key_de(monkeypatch, tmp_path):
    cfg_path = tmp_path / "config.json"
    cfg_path.write_text('{"language": "de"}', encoding="utf-8")
    monkeypatch.setattr(config_module, "CONFIG_PATH", str(cfg_path))
    assert t("common_cancel") == "Abbrechen"


def test_t_returns_correct_string_for_known_key_en(monkeypatch, tmp_path):
    cfg_path = tmp_path / "config.json"
    cfg_path.write_text('{"language": "en"}', encoding="utf-8")
    monkeypatch.setattr(config_module, "CONFIG_PATH", str(cfg_path))
    assert t("common_cancel") == "Cancel"


def test_t_falls_back_to_raw_key_when_missing_everywhere(monkeypatch, tmp_path):
    cfg_path = tmp_path / "config.json"
    cfg_path.write_text('{"language": "de"}', encoding="utf-8")
    monkeypatch.setattr(config_module, "CONFIG_PATH", str(cfg_path))
    assert t("nonexistent_key_xyz") == "nonexistent_key_xyz"


def test_t_falls_back_to_de_when_key_missing_in_active_language(monkeypatch, tmp_path):
    cfg_path = tmp_path / "config.json"
    cfg_path.write_text('{"language": "en"}', encoding="utf-8")
    monkeypatch.setattr(config_module, "CONFIG_PATH", str(cfg_path))
    monkeypatch.setitem(STRINGS["de"], "test_only_de_key", "Nur Deutsch")
    assert t("test_only_de_key") == "Nur Deutsch"


def test_get_language_defaults_to_de_when_config_missing(monkeypatch, tmp_path):
    cfg_path = tmp_path / "nonexistent_config.json"
    monkeypatch.setattr(config_module, "CONFIG_PATH", str(cfg_path))
    assert get_language() == "de"


def test_de_and_en_have_identical_key_sets():
    assert set(STRINGS["de"].keys()) == set(STRINGS["en"].keys())


def test_search_navigation_keys_present_in_de_and_en():
    search_keys = [
        "common_search_match_fmt",
        "common_search_no_match",
        "common_btn_search_next",
        "common_btn_search_prev",
    ]
    for key in search_keys:
        assert key in STRINGS["de"]
        assert key in STRINGS["en"]


def test_search_navigation_values_translated(monkeypatch, tmp_path):
    cfg_path = tmp_path / "config.json"
    cfg_path.write_text('{"language": "de"}', encoding="utf-8")
    monkeypatch.setattr(config_module, "CONFIG_PATH", str(cfg_path))
    assert t("common_btn_search_next") == "Nächster"
    assert t("common_btn_search_prev") == "Vorheriger"
    assert t("common_search_no_match") == "Keine Treffer"
    assert t("common_search_match_fmt").format(current=1, total=3) == "1 / 3"
