"""Color theme system for ZeroHub — dark palettes applied app-wide via QSS."""

from typing import Dict


THEMES: Dict[str, dict] = {
    "midnight": {
        "name": "Midnight Blue",
        "window_bg": "#0f121e",
        "surface_bg": "#181d2f",
        "input_bg": "#141927",
        "border": "#2a3350",
        "accent": "#5b8def",
        "accent_hover": "#4a7de0",
        "text": "#e6ebff",
        "muted_text": "#8b9dc3",
    },
    "oled": {
        "name": "OLED Pitch Black",
        "window_bg": "#000000",
        "surface_bg": "#111111",
        "input_bg": "#0a0a0a",
        "border": "#262626",
        "accent": "#3b82f6",
        "accent_hover": "#2563eb",
        "text": "#f5f5f5",
        "muted_text": "#9ca3af",
    },
    "cyberpunk": {
        "name": "Cyberpunk Neon",
        "window_bg": "#120d1d",
        "surface_bg": "#1d1530",
        "input_bg": "#170f28",
        "border": "#3a2b5c",
        "accent": "#f43f5e",
        "accent_hover": "#e11d48",
        "secondary_accent": "#06b6d4",
        "text": "#f3ecff",
        "muted_text": "#a78bdb",
    },
    "emerald": {
        "name": "Emerald Dark",
        "window_bg": "#0d1714",
        "surface_bg": "#14241f",
        "input_bg": "#101c18",
        "border": "#254a3d",
        "accent": "#10b981",
        "accent_hover": "#059669",
        "text": "#eafff5",
        "muted_text": "#7fbfa5",
    },
}

DEFAULT_THEME = "midnight"


def get_theme(theme_key: str) -> dict:
    """Return palette dict for a theme key, falling back to the default."""
    return THEMES.get(theme_key, THEMES[DEFAULT_THEME])


def get_stylesheet(theme_key: str) -> str:
    """Generate full QSS stylesheet for the whole app under the chosen theme."""
    p = get_theme(theme_key)
    accent2 = p.get("secondary_accent", p["accent"])

    return f"""
        QMainWindow, QDialog {{
            background-color: {p['window_bg']};
        }}
        QScrollArea {{
            border: none;
            background-color: transparent;
        }}
        QWidget#contentContainer {{
            background-color: transparent;
        }}
        QLabel {{
            color: {p['text']};
            background-color: transparent;
        }}
        QGroupBox {{
            color: {p['accent']};
            border: 1px solid {p['border']};
            border-radius: 6px;
            margin-top: 10px;
            padding-top: 8px;
            font-weight: bold;
        }}
        QGroupBox::title {{
            subcontrol-origin: margin;
            left: 10px;
            padding: 0 4px;
        }}
        QPushButton {{
            background-color: {p['accent']};
            color: white;
            border: none;
            padding: 8px 16px;
            border-radius: 4px;
            font-weight: bold;
        }}
        QPushButton:hover {{
            background-color: {p['accent_hover']};
        }}
        QPushButton:pressed {{
            background-color: {p['accent_hover']};
            padding-top: 9px;
            padding-bottom: 7px;
        }}
        QPushButton:disabled {{
            background-color: {p['border']};
            color: {p['muted_text']};
        }}
        QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox, QTextEdit, QPlainTextEdit {{
            background-color: {p['input_bg']};
            color: {p['text']};
            border: 1px solid {p['border']};
            padding: 6px 10px;
            border-radius: 4px;
            font-size: 13px;
        }}
        QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus {{
            border-color: {accent2 if p.get('secondary_accent') else p['accent']};
        }}
        QComboBox QAbstractItemView {{
            background-color: {p['surface_bg']};
            color: {p['text']};
            selection-background-color: {p['accent']};
            border: 1px solid {p['border']};
        }}
        QCheckBox {{
            color: {p['text']};
            spacing: 8px;
        }}
        QCheckBox:hover {{
            color: {p['accent']};
        }}
        QWidget#gameCard, QFrame#gameCard {{
            background-color: {p['surface_bg']};
            border: 1px solid {p['border']};
            border-radius: 8px;
        }}
        QMessageBox {{
            background-color: {p['window_bg']};
        }}
        QTabWidget::pane {{
            border: 1px solid {p['border']};
            border-radius: 4px;
            top: -1px;
        }}
        QTabBar::tab {{
            background-color: {p['surface_bg']};
            color: {p['muted_text']};
            padding: 8px 16px;
            border-top-left-radius: 4px;
            border-top-right-radius: 4px;
        }}
        QTabBar::tab:selected {{
            background-color: {p['accent']};
            color: white;
        }}
        QTableWidget, QTableView {{
            background-color: {p['surface_bg']};
            alternate-background-color: {p['input_bg']};
            color: {p['text']};
            gridline-color: {p['border']};
            border: 1px solid {p['border']};
        }}
        QHeaderView::section {{
            background-color: {p['input_bg']};
            color: {p['accent']};
            padding: 6px;
            border: none;
            font-weight: bold;
        }}
        QScrollBar:vertical {{
            background-color: {p['window_bg']};
            width: 10px;
            margin: 0;
        }}
        QScrollBar::handle:vertical {{
            background-color: {p['border']};
            border-radius: 5px;
            min-height: 30px;
        }}
        QScrollBar::handle:vertical:hover {{
            background-color: {p['accent']};
        }}
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
            height: 0;
        }}
        QScrollBar:horizontal {{
            background-color: {p['window_bg']};
            height: 10px;
            margin: 0;
        }}
        QScrollBar::handle:horizontal {{
            background-color: {p['border']};
            border-radius: 5px;
            min-width: 30px;
        }}
        QMenu {{
            background-color: {p['surface_bg']};
            color: {p['text']};
            border: 1px solid {p['border']};
        }}
        QMenu::item:selected {{
            background-color: {p['accent']};
            color: white;
        }}
    """