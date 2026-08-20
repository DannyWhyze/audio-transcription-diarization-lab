"""
Centralized UI Theme, Colors, Fonts, and Style Constants for CustomTkinter GUI.
Refined modern dark slate theme with clear visual hierarchy.
"""

try:
    import customtkinter as ctk
except ImportError:
    ctk = None

THEME_COLORS = {
    # Primary Call-To-Action (Indigo Electric Blue)
    "primary": "#4f46e5",
    "primary_hover": "#4338ca",
    # Neutral / Secondary Actions (Dark Slate Gray)
    "btn_neutral": "#2a2a32",
    "btn_neutral_hover": "#3a3a46",
    # Status / Accent Colors
    "accent_success": "#059669",  # Emerald Green
    "accent_success_hover": "#047857",
    "accent_warning": "#d97706",  # Amber
    "accent_warning_hover": "#b45309",
    "accent_danger": "#dc2626",  # Crimson Red
    "accent_danger_hover": "#b91c1c",
    # Backgrounds & Cards
    "bg_main": "#121215",
    "bg_card": "#1c1c22",
    "bg_input": "#16161a",
    "border_card": "#2e2e38",
    # Text Colors
    "text_header": "#f8fafc",
    "text_body": "#e2e8f0",
    "text_muted": "#94a3b8",
    "text_button": "#ffffff",
}

FONTS = {
    "header": ("Segoe UI", 16, "bold"),
    "title": ("Segoe UI", 13, "bold"),
    "body": ("Segoe UI", 11),
    "body_bold": ("Segoe UI", 11, "bold"),
    "small": ("Segoe UI", 10),
    "mono": ("Consolas", 10),
    "mono_large": ("Consolas", 32, "bold"),
}

PADDINGS = {
    "default": 10,
    "compact": 5,
    "spacious": 15,
    "card_internal": (12, 10),
}

CORNER_RADIUS = {
    "card": 8,
    "button": 6,
    "input": 6,
}


def create_card_frame(parent, **kwargs) -> ctk.CTkFrame:
    """Helper to create a styled card container frame."""
    border_width = kwargs.pop("border_width", 1)
    border_color = kwargs.pop("border_color", THEME_COLORS["border_card"])
    return ctk.CTkFrame(
        parent,
        fg_color=THEME_COLORS["bg_card"],
        corner_radius=CORNER_RADIUS["card"],
        border_width=border_width,
        border_color=border_color,
        **kwargs,
    )


def create_styled_button(
    parent, text, command, fg_color=None, hover_color=None, font=None, **kwargs
) -> ctk.CTkButton:
    """Helper to create buttons with clear typography and default neutral styling."""
    color = fg_color or THEME_COLORS["btn_neutral"]
    h_color = hover_color or (
        THEME_COLORS["btn_neutral_hover"]
        if color == THEME_COLORS["btn_neutral"]
        else None
    )
    btn_kwargs = {
        "fg_color": color,
        "text_color": THEME_COLORS["text_button"],
        "font": font or FONTS["body_bold"],
        "corner_radius": CORNER_RADIUS["button"],
    }
    if h_color:
        btn_kwargs["hover_color"] = h_color
    btn_kwargs.update(kwargs)
    return ctk.CTkButton(parent, text=text, command=command, **btn_kwargs)
