LIGHT_QSS = """
QWidget {
    background-color: #f4f6fb;
    color: #17233b;
    font-family: "Noto Naskh Arabic", "Segoe UI", Tahoma, sans-serif;
    font-size: 13px;
}
QMainWindow::separator { background: #d7deeb; width: 2px; height: 2px; }
QTabWidget::pane {
    border: 1px solid #cfd8e6;
    background: #ffffff;
    border-radius: 10px;
}
QTabBar::tab {
    background: #e6ebf5;
    color: #24344f;
    padding: 9px 18px;
    border: 1px solid #cfd8e6;
    border-bottom: none;
    border-top-left-radius: 9px;
    border-top-right-radius: 9px;
}
QTabBar::tab:selected { background: #ffffff; color: #0b5cad; font-weight: 700; }
QPushButton {
    background: #ffffff;
    border: 1px solid #b9c6dc;
    border-radius: 8px;
    padding: 7px 12px;
}
QPushButton:hover { background: #e8f1ff; border-color: #6aa6ff; }
QPushButton:pressed { background: #cfe3ff; }
QPushButton#primaryButton {
    background: #0b66c3;
    color: white;
    border-color: #0b66c3;
    font-weight: 700;
}
QPushButton#primaryButton:hover { background: #1380e8; }
QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox, QTextEdit, QListWidget, QTableWidget {
    background: #ffffff;
    border: 1px solid #b9c6dc;
    border-radius: 8px;
    padding: 5px;
    selection-background-color: #bcd8ff;
}
QHeaderView::section {
    background: #e6ebf5;
    border: 1px solid #cfd8e6;
    padding: 6px;
    font-weight: 700;
}
QToolBar {
    background: #ffffff;
    border-bottom: 1px solid #cfd8e6;
    spacing: 8px;
    padding: 6px;
}
QToolButton {
    background: transparent;
    border: 1px solid transparent;
    border-radius: 8px;
    padding: 6px 10px;
}
QToolButton:hover { background: #e8f1ff; border-color: #b9c6dc; }
QStatusBar { background: #ffffff; color: #43536e; border-top: 1px solid #cfd8e6; }
QLabel#phValue {
    font-size: 34px;
    font-weight: 800;
    color: #0b5cad;
}
QLabel#panelTitle {
    font-size: 16px;
    font-weight: 800;
    color: #17233b;
}
QGroupBox {
    border: 1px solid #cfd8e6;
    border-radius: 10px;
    margin-top: 10px;
    padding-top: 10px;
    font-weight: 700;
}
QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 5px; }
"""

DARK_QSS = """
QWidget {
    background-color: #0f172a;
    color: #e2e8f0;
    font-family: "Noto Naskh Arabic", "Segoe UI", Tahoma, sans-serif;
    font-size: 13px;
}
QMainWindow::separator { background: #263449; width: 2px; height: 2px; }
QTabWidget::pane {
    border: 1px solid #263449;
    background: #111c31;
    border-radius: 10px;
}
QTabBar::tab {
    background: #16233c;
    color: #cbd5e1;
    padding: 9px 18px;
    border: 1px solid #263449;
    border-bottom: none;
    border-top-left-radius: 9px;
    border-top-right-radius: 9px;
}
QTabBar::tab:selected { background: #111c31; color: #7dd3fc; font-weight: 700; }
QPushButton {
    background: #1e293b;
    border: 1px solid #334155;
    border-radius: 8px;
    padding: 7px 12px;
    color: #e2e8f0;
}
QPushButton:hover { background: #273750; border-color: #38bdf8; }
QPushButton:pressed { background: #365476; }
QPushButton#primaryButton {
    background: #0284c7;
    color: white;
    border-color: #0284c7;
    font-weight: 700;
}
QPushButton#primaryButton:hover { background: #0ea5e9; }
QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox, QTextEdit, QListWidget, QTableWidget {
    background: #0b1220;
    border: 1px solid #334155;
    border-radius: 8px;
    padding: 5px;
    selection-background-color: #075985;
    color: #e2e8f0;
}
QHeaderView::section {
    background: #16233c;
    border: 1px solid #263449;
    padding: 6px;
    font-weight: 700;
    color: #e2e8f0;
}
QToolBar {
    background: #111c31;
    border-bottom: 1px solid #263449;
    spacing: 8px;
    padding: 6px;
}
QToolButton {
    background: transparent;
    border: 1px solid transparent;
    border-radius: 8px;
    padding: 6px 10px;
    color: #e2e8f0;
}
QToolButton:hover { background: #1e293b; border-color: #334155; }
QStatusBar { background: #111c31; color: #94a3b8; border-top: 1px solid #263449; }
QLabel#phValue {
    font-size: 34px;
    font-weight: 800;
    color: #7dd3fc;
}
QLabel#panelTitle {
    font-size: 16px;
    font-weight: 800;
    color: #f1f5f9;
}
QGroupBox {
    border: 1px solid #263449;
    border-radius: 10px;
    margin-top: 10px;
    padding-top: 10px;
    font-weight: 700;
}
QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 5px; }
"""


def apply_theme(app, mode: str = "dark"):
    app.setStyleSheet(DARK_QSS if mode == "dark" else LIGHT_QSS)
