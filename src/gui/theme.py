"""
Qt (PySide6) theme module: dark slate QSS stylesheet and widget styling helpers.

Replaces the CustomTkinter design system in `styles.py` with an equivalent
Qt Stylesheet (QSS) while keeping the same color values and visual hierarchy.
"""

from PySide6.QtWidgets import QApplication, QWidget

# Object names referenced from QSS; tabs assign them for context-specific styling.
OBJ_HEADER = "headerLabel"
OBJ_MUTED = "mutedLabel"
OBJ_PRIMARY = "primaryButton"
OBJ_DANGER = "dangerButton"
OBJ_WARNING = "warningButton"
OBJ_SUCCESS = "successButton"
OBJ_CARD = "cardFrame"
OBJ_VU_OK = "vuOkBar"
OBJ_VU_WARN = "vuWarnBar"
OBJ_VU_DANGER = "vuDangerBar"

COLORS = {
    # Primary Call-To-Action (Indigo Electric Blue)
    "primary": "#4f46e5",
    "primary_hover": "#4338ca",
    # Neutral / Secondary Actions (Dark Slate Gray)
    "btn_neutral": "#2a2a32",
    "btn_neutral_hover": "#3a3a46",
    # Status / Accent Colors
    "accent_success": "#059669",
    "accent_success_hover": "#047857",
    "accent_warning": "#d97706",
    "accent_warning_hover": "#b45309",
    "accent_danger": "#dc2626",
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

QSS = f"""
QWidget {{
    background-color: {COLORS["bg_main"]};
    color: {COLORS["text_body"]};
    font-family: "Segoe UI", "Segoe UI Symbol", "Segoe UI Emoji", sans-serif;
    font-size: 11px;
}}
QMainWindow, QDialog, QMessageBox {{ background-color: {COLORS["bg_main"]}; }}

/* ---- Labels ---- */
QLabel {{ background: transparent; color: {COLORS["text_body"]}; }}
QLabel#{OBJ_HEADER} {{
    color: {COLORS["text_header"]};
    font-size: 16px;
    font-weight: 600;
}}
QLabel#{OBJ_MUTED} {{ color: {COLORS["text_muted"]}; }}

/* ---- Card containers ---- */
QFrame#{OBJ_CARD} {{
    background-color: {COLORS["bg_card"]};
    border: 1px solid {COLORS["border_card"]};
    border-radius: 8px;
}}

/* ---- Buttons ---- */
QPushButton {{
    background-color: {COLORS["btn_neutral"]};
    color: {COLORS["text_button"]};
    border: none;
    border-radius: 6px;
    padding: 6px 14px;
    font-weight: 600;
}}
QPushButton:hover {{ background-color: {COLORS["btn_neutral_hover"]}; }}
QPushButton:pressed {{ background-color: #1d1d23; }}
QPushButton:disabled {{ background-color: #232329; color: #64748b; }}
QPushButton#{OBJ_PRIMARY} {{ background-color: {COLORS["primary"]}; }}
QPushButton#{OBJ_PRIMARY}:hover {{ background-color: {COLORS["primary_hover"]}; }}
QPushButton#{OBJ_DANGER} {{ background-color: {COLORS["accent_danger"]}; }}
QPushButton#{OBJ_DANGER}:hover {{ background-color: {COLORS["accent_danger_hover"]}; }}
QPushButton#{OBJ_WARNING} {{ background-color: {COLORS["accent_warning"]}; }}
QPushButton#{OBJ_WARNING}:hover {{ background-color: {COLORS["accent_warning_hover"]}; }}
QPushButton#{OBJ_SUCCESS} {{ background-color: {COLORS["accent_success"]}; }}
QPushButton#{OBJ_SUCCESS}:hover {{ background-color: {COLORS["accent_success_hover"]}; }}
QPushButton[flat="true"] {{
    background-color: transparent;
    border: 1px solid {COLORS["border_card"]};
}}

/* ---- Inputs ---- */
QLineEdit, QPlainTextEdit, QTextEdit, QComboBox {{
    background-color: {COLORS["bg_input"]};
    border: 1px solid {COLORS["border_card"]};
    border-radius: 6px;
    padding: 5px 8px;
    selection-background-color: {COLORS["primary"]};
    selection-color: {COLORS["text_button"]};
}}
QLineEdit:focus, QPlainTextEdit:focus, QTextEdit:focus, QComboBox:focus {{
    border: 1px solid {COLORS["primary"]};
}}
QPlainTextEdit, QTextEdit {{ font-family: "Consolas"; font-size: 10px; }}
QComboBox::drop-down {{ border: none; width: 22px; }}
QComboBox QAbstractItemView {{
    background-color: {COLORS["bg_input"]};
    border: 1px solid {COLORS["border_card"]};
    selection-background-color: {COLORS["primary"]};
}}

/* ---- Tabs ---- */
QTabWidget::pane {{
    border: 1px solid {COLORS["border_card"]};
    border-radius: 8px;
    top: -1px;
}}
QTabBar::tab {{
    background: {COLORS["bg_input"]};
    color: {COLORS["text_muted"]};
    padding: 8px 18px;
    border-top-left-radius: 6px;
    border-top-right-radius: 6px;
    margin-right: 2px;
}}
QTabBar::tab:selected {{
    background: {COLORS["bg_card"]};
    color: {COLORS["text_header"]};
    border-top: 2px solid {COLORS["primary"]};
}}
QTabBar::tab:hover {{ color: {COLORS["text_header"]}; }}

/* ---- Progress bars ---- */
QProgressBar {{
    background-color: #1e293b;
    border: none;
    border-radius: 4px;
    min-height: 10px;
    text-align: center;
    color: transparent;
}}
QProgressBar::chunk {{ background-color: {COLORS["primary"]}; border-radius: 4px; }}
QProgressBar#vuOkBar::chunk {{ background-color: {COLORS["accent_success"]}; }}
QProgressBar#vuWarnBar::chunk {{ background-color: {COLORS["accent_warning"]}; }}
QProgressBar#vuDangerBar::chunk {{ background-color: {COLORS["accent_danger"]}; }}

/* ---- Sliders ---- */
QSlider::groove:horizontal {{
    height: 5px;
    background: #1e293b;
    border-radius: 2px;
}}
QSlider::handle:horizontal {{
    background: {COLORS["primary"]};
    width: 14px;
    margin: -5px 0;
    border-radius: 7px;
}}
QSlider::sub-page:horizontal {{
    background: {COLORS["primary"]};
    border-radius: 2px;
}}

/* ---- Tables ---- */
QTableWidget, QTableView {{
    background-color: {COLORS["bg_input"]};
    alternate-background-color: #1a1a20;
    border: 1px solid {COLORS["border_card"]};
    border-radius: 6px;
    gridline-color: {COLORS["border_card"]};
    selection-background-color: {COLORS["primary"]};
    selection-color: {COLORS["text_button"]};
}}
QHeaderView::section {{
    background-color: {COLORS["bg_card"]};
    color: {COLORS["text_header"]};
    border: none;
    border-bottom: 1px solid {COLORS["border_card"]};
    padding: 5px 8px;
    font-weight: 600;
}}
QTableWidget QPushButton {{ padding: 3px 8px; }}

/* ---- Scrollbars ---- */
QScrollBar:vertical {{
    background: {COLORS["bg_main"]};
    width: 10px;
}}
QScrollBar::handle:vertical {{
    background: #33333d;
    border-radius: 5px;
    min-height: 30px;
}}
QScrollBar::handle:vertical:hover {{ background: #3a3a46; }}
QScrollBar:horizontal {{
    background: {COLORS["bg_main"]};
    height: 10px;
}}
QScrollBar::handle:horizontal {{
    background: #33333d;
    border-radius: 5px;
    min-width: 30px;
}}
QScrollBar::handle:horizontal:hover {{ background: #3a3a46; }}

/* ---- Radio buttons, switches, checkboxes ---- */
QRadioButton, QCheckBox {{
    background: transparent;
    color: {COLORS["text_body"]};
    spacing: 8px;
    padding: 2px 16px 3px 0px;
    min-height: 24px;
}}
QRadioButton::indicator {{
    width: 14px;
    height: 14px;
    border-radius: 8px;
    border: 2px solid {COLORS["border_card"]};
    background: {COLORS["bg_input"]};
}}
QRadioButton::indicator:checked {{
    background-color: {COLORS["primary"]};
    border: 2px solid {COLORS["bg_input"]};
}}
QCheckBox::indicator {{
    width: 14px;
    height: 14px;
    border-radius: 3px;
    border: 1px solid {COLORS["border_card"]};
    background: {COLORS["bg_input"]};
}}
QCheckBox::indicator:checked {{
    background-color: {COLORS["primary"]};
    border-color: {COLORS["primary"]};
}}

/* ---- Dialogs ---- */
QMessageBox {{ background-color: {COLORS["bg_card"]}; }}
QMessageBox QLabel {{ color: {COLORS["text_body"]}; }}
"""


def apply_theme(app: QApplication) -> None:
    """Applies the Fusion style and dark slate QSS stylesheet to the given QApplication."""
    app.setStyle("Fusion")
    app.setStyleSheet(QSS)


def restyle(widget: QWidget, object_name: str) -> None:
    """Reassigns an object name and re-polishes a widget so QSS takes effect."""
    widget.setObjectName(object_name)
    widget.style().unpolish(widget)
    widget.style().polish(widget)
    widget.update()
