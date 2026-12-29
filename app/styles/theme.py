"""Central design system for Smart Chemistry Lab.

Every page must use these tokens instead of inventing local colors/sizes:

- ``TOKENS[mode]``: the semantic color palette (dark navy / light).
- ``SPACING`` / ``RADII`` / ``CONTROL_HEIGHT``: layout geometry.
- ``FONT_SIZES``: typography scale (px).
- :func:`stylesheet` renders the full QSS from the palette; the base font
  size is parameterised so the Settings page can scale the whole UI font.
"""

import sys
from pathlib import Path

from PySide6.QtGui import QFont, QFontDatabase

FONT_FAMILY = "Vazirmatn"
FONT_FALLBACKS = ["Vazirmatn", "Noto Sans Arabic", "Segoe UI", "Tahoma", "sans-serif"]

SPACING = {"xs": 4, "sm": 8, "md": 12, "lg": 16, "xl": 24}
RADII = {"control": 9, "card": 13, "panel": 12, "bubble": 14, "chip": 8}
CONTROL_HEIGHT = 34
FONT_SIZES = {
    "caption": 11,
    "hint": 11,
    "body": 13,
    "section": 13,
    "panel_title": 15,
    "header_title": 19,
    "stat_value": 17,
    "ph_value": 30,
    "sidebar_title": 17,
}

_TEMPLATE = """
QWidget {
    background-color: __BG__;
    color: __TEXT__;
    font-family: "Vazirmatn", "Noto Sans Arabic", "Segoe UI", Tahoma, sans-serif;
    font-size: __FONT_PX__;
}
QMainWindow, QDialog { background-color: __BG__; }
QWidget#sidebar {
    background-color: __SIDEBAR__;
    border-left: 1px solid __BORDER__;
    border-right: 1px solid __BORDER__;
}
QWidget#appHeader {
    background-color: __PANEL__;
    border-bottom: 1px solid __BORDER__;
}
QLabel#sidebarTitle { font-size: 17px; font-weight: 800; color: __TEXT__; background: transparent; }
QLabel#sidebarSub { font-size: 11px; color: __MUTED__; background: transparent; }
QLabel#headerTitle { font-size: 19px; font-weight: 800; color: __TEXT__; background: transparent; }
QLabel#headerSub { font-size: 12px; color: __MUTED__; background: transparent; }
QLabel#panelTitle { font-size: 15px; font-weight: 800; color: __TEXT__; background: transparent; }
QLabel#sectionTitle { font-size: 13px; font-weight: 700; color: __ACCENT__; background: transparent; }
QLabel#statLabel { font-size: 11px; color: __MUTED__; background: transparent; }
QLabel#statValue { font-size: 17px; font-weight: 800; color: __TEXT__; background: transparent; }
QLabel#phValue { font-size: 30px; font-weight: 900; color: __ACCENT__; background: transparent; }
QLabel#hintLabel { font-size: 11px; color: __MUTED__; background: transparent; }
QLabel#loadingLabel { font-size: 12px; font-weight: 700; color: __ACCENT__; background: transparent; }
QLabel#statusDot { background-color: #34D399; border-radius: 5px; }
QLabel#statusDotWarn { background-color: #FBBF24; border-radius: 5px; }
QPushButton#navButton {
    background: transparent;
    color: __MUTED__;
    border: none;
    border-right: 3px solid transparent;
    border-radius: 0px;
    padding: 11px 14px;
    font-size: 13.5px;
    font-weight: 600;
    text-align: right;
}
QPushButton#navButton:hover { background: __HOVER__; color: __TEXT__; }
QPushButton#navButton:checked {
    background: __ACTIVE__;
    color: __TEXT__;
    border-right: 3px solid __ACCENT__;
}
QPushButton#navButton:disabled { color: __MUTED__; }
QPushButton {
    background: __INPUT__;
    border: 1px solid __BORDER__;
    border-radius: 9px;
    padding: 7px 13px;
    color: __TEXT__;
    font-weight: 600;
    min-height: 20px;
}
QPushButton:hover { background: __HOVER__; border-color: __ACCENT__; }
QPushButton:pressed { background: __ACTIVE__; }
QPushButton:focus { border: 1px solid __ACCENT__; }
QPushButton:disabled { color: __MUTED__; background: __PANEL2__; border-color: __BORDER__; }
QPushButton#primaryButton {
    background: __PRIMARY__;
    border: 1px solid __PRIMARY__;
    color: #ffffff;
    font-weight: 800;
}
QPushButton#primaryButton:hover { background: __PRIMARY_HOVER__; border-color: __PRIMARY_HOVER__; }
QPushButton#primaryButton:disabled { background: __PANEL2__; border-color: __BORDER__; color: __MUTED__; }
QPushButton#dangerButton {
    background: transparent;
    border: 1px solid __ROSE__;
    color: __ROSE__;
}
QPushButton#dangerButton:hover { background: __ROSE_BG__; }
QPushButton#dangerButton:disabled { color: __MUTED__; border-color: __BORDER__; background: transparent; }
QPushButton#ghostButton {
    background: transparent;
    border: 1px solid transparent;
    color: __MUTED__;
}
QPushButton#ghostButton:hover { background: __HOVER__; color: __TEXT__; border-color: __BORDER__; }
QPushButton#sidebarToggle {
    background: transparent;
    border: 1px solid __BORDER__;
    border-radius: 8px;
    color: __MUTED__;
    font-weight: 800;
    padding: 5px 10px;
}
QPushButton#sidebarToggle:hover { background: __HOVER__; color: __TEXT__; border-color: __ACCENT__; }
QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox, QTextEdit, QListWidget, QTableWidget, QTextBrowser {
    background: __INPUT__;
    border: 1px solid __BORDER__;
    border-radius: 9px;
    padding: 6px 9px;
    color: __TEXT__;
    selection-background-color: __ACTIVE__;
    selection-color: __TEXT__;
}
QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus, QTextEdit:focus, QTextBrowser:focus {
    border: 1px solid __ACCENT__;
}
QLineEdit:disabled, QComboBox:disabled, QSpinBox:disabled, QDoubleSpinBox:disabled {
    color: __MUTED__;
    background: __PANEL2__;
}
QComboBox::drop-down { border: none; width: 22px; }
QComboBox::down-arrow { width: 10px; height: 10px; }
QComboBox QAbstractItemView {
    background: __PANEL__;
    border: 1px solid __BORDER__;
    selection-background-color: __ACTIVE__;
    outline: none;
}
QHeaderView::section {
    background: __PANEL2__;
    border: none;
    border-bottom: 1px solid __BORDER__;
    padding: 8px;
    font-weight: 800;
    color: __TEXT__;
}
QTableWidget { gridline-color: __BORDER__; alternate-background-color: __PANEL2__; }
QTableWidget::item { padding: 6px 8px; }
QTableWidget::item:selected { background: __ACTIVE__; }
QTableWidget::item:hover { background: __HOVER__; }
QListWidget::item:selected { background: __ACTIVE__; }
QListWidget::item:hover { background: __HOVER__; }
QFrame#card, QFrame#statCard {
    background-color: __PANEL__;
    border: 1px solid __BORDER__;
    border-radius: 13px;
}
QFrame#card:hover { border-color: __ACCENT__; }
QFrame#statCard { background-color: __PANEL2__; }
QFrame#phCard {
    background-color: __ACTIVE__;
    border: 1px solid __ACCENT__;
    border-radius: 13px;
}
QFrame#subtleCard {
    background-color: __PANEL2__;
    border: 1px solid __BORDER__;
    border-radius: 11px;
}
QFrame#toolbarCard {
    background-color: __PANEL__;
    border: 1px solid __BORDER__;
    border-radius: 11px;
}
QFrame#chatUserCard {
    background-color: __ACTIVE__;
    border: 1px solid __ACCENT__;
    border-radius: 14px;
}
QFrame#chatAssistantCard {
    background-color: __PANEL__;
    border: 1px solid __BORDER__;
    border-radius: 14px;
}
QFrame#chatErrorCard {
    background-color: __ROSE_BG__;
    border: 1px solid __ROSE__;
    border-radius: 14px;
}
QFrame#techCard {
    background-color: __PANEL2__;
    border: 1px solid __BORDER__;
    border-right: 3px solid __ACCENT__;
    border-radius: 10px;
}
QTextBrowser { background: transparent; border: none; padding: 2px; }
QGroupBox {
    border: 1px solid __BORDER__;
    border-radius: 12px;
    margin-top: 12px;
    padding-top: 12px;
    font-weight: 800;
    color: __TEXT__;
}
QGroupBox::title { subcontrol-origin: margin; right: 12px; padding: 0 6px; color: __ACCENT__; }
QToolBox::tab {
    background: __PANEL2__;
    color: __MUTED__;
    border: 1px solid __BORDER__;
    border-radius: 10px;
    padding: 12px;
    min-height: 22px;
    font-size: 11pt;
    font-weight: 800;
}
QToolBox::tab:selected { background: __ACTIVE__; color: __TEXT__; border-color: __ACCENT__; }
QToolBox { background: transparent; }
QTabWidget::pane { border: 1px solid __BORDER__; background: __PANEL__; border-radius: 12px; top: -1px; }
QTabBar::tab {
    background: __PANEL2__;
    color: __MUTED__;
    padding: 9px 18px;
    border: 1px solid __BORDER__;
    border-bottom: none;
    border-top-left-radius: 10px;
    border-top-right-radius: 10px;
    font-weight: 700;
}
QTabBar::tab:hover { background: __HOVER__; color: __TEXT__; }
QTabBar::tab:selected { background: __PANEL__; color: __ACCENT__; }
QTabBar::tab:disabled { color: __MUTED__; }
QCheckBox { background: transparent; color: __TEXT__; spacing: 8px; }
QCheckBox::indicator {
    width: 17px; height: 17px;
    border: 1px solid __BORDER__;
    border-radius: 5px;
    background: __INPUT__;
}
QCheckBox::indicator:checked { background: __PRIMARY__; border-color: __PRIMARY__; }
QCheckBox::indicator:disabled { background: __PANEL2__; border-color: __BORDER__; }
QToolBar {
    background: __PANEL__;
    border-bottom: 1px solid __BORDER__;
    spacing: 8px;
    padding: 6px;
}
QToolButton {
    background: transparent;
    border: 1px solid transparent;
    border-radius: 8px;
    padding: 6px 10px;
    color: __TEXT__;
}
QToolButton:hover { background: __HOVER__; border-color: __BORDER__; }
QToolButton:disabled { color: __MUTED__; }
QProgressBar {
    background: __INPUT__;
    border: 1px solid __BORDER__;
    border-radius: 7px;
    height: 14px;
    text-align: center;
    color: __TEXT__;
}
QProgressBar::chunk { background: __PRIMARY__; border-radius: 6px; }
QStatusBar { background: __PANEL__; color: __MUTED__; border-top: 1px solid __BORDER__; }
QSplitter::handle { background: transparent; }
QSplitter::handle:horizontal { width: 8px; }
QSplitter::handle:vertical { height: 8px; }
QSplitter::handle:hover { background: __BORDER__; }
QScrollArea { background: transparent; border: none; }
QScrollBar:vertical { background: transparent; width: 10px; margin: 2px; }
QScrollBar:horizontal { background: transparent; height: 10px; margin: 2px; }
QScrollBar::handle:vertical { background: __BORDER__; border-radius: 4px; min-height: 36px; }
QScrollBar::handle:horizontal { background: __BORDER__; border-radius: 4px; min-width: 36px; }
QScrollBar::handle:hover { background: __ACCENT__; }
QScrollBar::add-line, QScrollBar::sub-line { height: 0px; width: 0px; }
QScrollBar::add-page, QScrollBar::sub-page { background: transparent; }
QTextEdit#chatTranscript { background-color: __PANEL2__; border-radius: 12px; padding: 10px; }
QLabel#colorPreview { border-radius: 9px; padding: 6px 10px; font-weight: 700; }
QMessageBox { background-color: __PANEL__; }
QMenu { background: __PANEL__; border: 1px solid __BORDER__; padding: 5px; }
QMenu::item { padding: 7px 22px; border-radius: 6px; }
QMenu::item:selected { background: __ACTIVE__; }
QToolTip { background: __PANEL__; color: __TEXT__; border: 1px solid __BORDER__; padding: 4px 8px; }
"""

_DARK = {
    "__BG__": "#0B1220",
    "__PANEL__": "#101B30",
    "__PANEL2__": "#0D1626",
    "__SIDEBAR__": "#0C1526",
    "__BORDER__": "#213350",
    "__TEXT__": "#E7EFFA",
    "__MUTED__": "#8FA3BE",
    "__INPUT__": "#0A1322",
    "__HOVER__": "#16263F",
    "__ACTIVE__": "#17324E",
    "__ACCENT__": "#38BDF8",
    "__PRIMARY__": "#0284C7",
    "__PRIMARY_HOVER__": "#0EA5E9",
    "__ROSE__": "#FB7185",
    "__ROSE_BG__": "#3A1622",
}

_LIGHT = {
    "__BG__": "#EAF0F8",
    "__PANEL__": "#FFFFFF",
    "__PANEL2__": "#F2F6FC",
    "__SIDEBAR__": "#E3ECF7",
    "__BORDER__": "#C9D7EA",
    "__TEXT__": "#16263F",
    "__MUTED__": "#5C718F",
    "__INPUT__": "#FFFFFF",
    "__HOVER__": "#E7F0FB",
    "__ACTIVE__": "#D6E9FA",
    "__ACCENT__": "#0284C7",
    "__PRIMARY__": "#0284C7",
    "__PRIMARY_HOVER__": "#0369A1",
    "__ROSE__": "#E11D48",
    "__ROSE_BG__": "#FDE7EC",
}

TOKENS = {
    "dark": {key.strip("_").lower(): value for key, value in _DARK.items()},
    "light": {key.strip("_").lower(): value for key, value in _LIGHT.items()},
}


def stylesheet(mode: str = "dark", font_px: int = 13) -> str:
    palette = _LIGHT if str(mode).lower() == "light" else _DARK
    result = _TEMPLATE
    for key, value in palette.items():
        result = result.replace(key, value)
    try:
        size = int(font_px)
    except (TypeError, ValueError):
        size = 13
    size = max(11, min(18, size))
    result = result.replace("__FONT_PX__", f"{size}px")
    return result


def bundled_font_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(getattr(sys, "_MEIPASS", "")) / "assets" / "fonts"
    return Path(__file__).resolve().parents[2] / "assets" / "fonts"


def bundled_font_files() -> list:
    font_dir = bundled_font_dir()
    if not font_dir.exists():
        return []
    return sorted(
        str(path)
        for path in font_dir.iterdir()
        if path.suffix.lower() in (".ttf", ".otf")
    )


def register_fonts(app) -> str:
    families = []
    for font_file in bundled_font_files():
        font_id = QFontDatabase.addApplicationFont(font_file)
        if font_id >= 0:
            families.extend(QFontDatabase.applicationFontFamilies(font_id))
    for fallback in FONT_FALLBACKS:
        if fallback == "sans-serif":
            continue
        if fallback in QFontDatabase.families() and fallback not in families:
            families.append(fallback)
    family = FONT_FAMILY if FONT_FAMILY in families else (families[0] if families else FONT_FAMILY)
    preferred = QFont(family)
    preferred.setPointSize(11)
    app.setFont(preferred)
    return family


def apply_theme(app, mode: str = "dark", font_px: int = 13):
    register_fonts(app)
    app.setStyleSheet(stylesheet(mode, font_px))
