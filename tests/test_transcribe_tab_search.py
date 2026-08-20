"""
Search highlight and navigation tests for TranscribeTab (PySide6).

Runs headlessly against real Qt widgets on the offscreen platform; the
QSyntaxHighlighter is inspected through its stored char formats.
"""

from types import SimpleNamespace

import pytest

from src.gui.tabs.transcribe_tab import TranscribeTab
from src.utils import config as config_module


@pytest.fixture(autouse=True)
def _force_german(monkeypatch, tmp_path):
    """Pins the UI language to German so translated labels are deterministic."""
    cfg_path = tmp_path / "config.json"
    cfg_path.write_text('{"language": "de"}', encoding="utf-8")
    monkeypatch.setattr(config_module, "CONFIG_PATH", str(cfg_path))


@pytest.fixture
def tab(qapp):
    app_stub = SimpleNamespace(selected_file_path=None)
    return TranscribeTab(app_stub)


def test_search_text_highlights_all_and_activates_first(tab):
    tab.txt_output.setPlainText("Hello world, hello again")
    tab.ent_search.setText("hello")
    assert tab._active_match == 0
    assert len(tab._match_ranges) == 2
    assert tab.lbl_search_count.text() == "1 / 2"
    fmt_all = tab._highlighter._fmt_all
    fmt_active = tab._highlighter._fmt_active
    assert fmt_all.background().color().name() == "#b45309"
    assert fmt_active.background().color().name() == "#4f46e5"


def test_search_text_empty_query_clears_counter(tab):
    tab.txt_output.setPlainText("hello")
    tab.ent_search.setText("hello")
    tab.ent_search.setText("")
    assert tab._match_ranges == []
    assert tab._active_match == -1
    assert tab.lbl_search_count.text() == ""


def test_search_text_no_match_shows_hint(tab):
    tab.txt_output.setPlainText("hello world")
    tab.ent_search.setText("xyz")
    assert tab.lbl_search_count.text() == "Keine Treffer"
    assert tab._match_ranges == []


def test_jump_next_wraps_to_first_match(tab):
    tab.txt_output.setPlainText("a b a b a")
    tab.ent_search.setText("a")
    assert tab._active_match == 0
    tab._jump_search_match(1)
    assert tab._active_match == 1
    tab._jump_search_match(1)
    assert tab._active_match == 2
    tab._jump_search_match(1)
    assert tab._active_match == 0


def test_jump_prev_wraps_to_last_match(tab):
    tab.txt_output.setPlainText("a b a b a")
    tab.ent_search.setText("a")
    tab._jump_search_match(-1)
    assert tab._active_match == 2
    tab._jump_search_match(-1)
    assert tab._active_match == 1
    tab._jump_search_match(-1)
    assert tab._active_match == 0


def test_jump_updates_counter_and_cursor(tab):
    tab.txt_output.setPlainText("a b a b a")
    tab.ent_search.setText("a")
    tab._jump_search_match(1)
    assert tab.lbl_search_count.text() == "2 / 3"
    assert tab.txt_output.textCursor().position() == tab._match_ranges[1][0]


def test_jump_without_matches_is_noop(tab):
    tab.txt_output.setPlainText("hello")
    tab.ent_search.setText("")
    tab._jump_search_match(1)
    assert tab._active_match == -1
