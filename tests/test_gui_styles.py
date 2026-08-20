from src.gui.styles import FONTS, PADDINGS, THEME_COLORS


def test_styles_constants_exist():
    assert "primary" in THEME_COLORS
    assert "bg_card" in THEME_COLORS
    assert "title" in FONTS
    assert "body" in FONTS
    assert "default" in PADDINGS
