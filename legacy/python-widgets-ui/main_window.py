import csv
import json
import os
import sys
from pathlib import Path

from PySide6.QtCore import QSize, QStandardPaths, QThreadPool, Qt
from PySide6.QtGui import QAction, QBrush, QColor, QIcon, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (
    QButtonGroup, QApplication, QFileDialog, QFrame, QHBoxLayout, QLabel, QMainWindow,
    QMessageBox, QPushButton, QStackedWidget, QStatusBar, QVBoxLayout, QWidget,
)

from app.controllers.app_controller import AppController
from app.controllers.worker import FunctionWorker
from app.panels.ai_panel import AIPanel
from app.panels.dashboard_panel import DashboardPanel
from app.panels.history_panel import HistoryPanel
from app.panels.lab_panel import LabPanel
from app.panels.materials_panel import MaterialsPanel
from app.panels.molecule_panel import MoleculePanel
from app.panels.pubchem_panel import PubChemPanel
from app.panels.reports_panel import ReportsPanel
from app.panels.settings_panel import SettingsPanel
from app.settings import AppSettings
from app.styles.theme import apply_theme
from app.widgets import animations as animations_module
from modules.chemical_database.models import Material

PAGE_DASHBOARD = 0
PAGE_LAB = 1
PAGE_PUBCHEM = 2
PAGE_MATERIALS = 3
PAGE_MOLECULE = 4
PAGE_AI = 5
PAGE_HISTORY = 6
PAGE_REPORTS = 7
PAGE_SETTINGS = 8

PAGES = [
    ("dashboard", "داشبورد", "نمای کلی آزمایشگاه، میان‌برها و آخرین نتایج", "home"),
    ("lab", "آزمایشگاه مجازی", "شبیه‌سازی تیتراسیون، تجهیزات سه‌بعدی و منحنی pH", "flask"),
    ("pubchem", "بانک مواد PubChem", "فرمول، جرم مولی، SMILES و ایمنی — مستقیم از PubChem", "database"),
    ("materials", "مواد ذخیره‌شده", "مواد ثبت‌شده در پایگاه داده محلی آزمایشگاه", "layers"),
    ("molecule", "نمایشگر مولکول سه‌بعدی", "مولکول تعاملی با چرخش، زوم، پن و حالت‌های نمایشی", "cube"),
    ("ai", "دستیار هوشمند", "گفت‌وگوی چندمرحله‌ای با حافظه جلسه و زمینه آزمایش", "chat"),
    ("history", "تاریخچه آزمایش‌ها", "آزمایش‌های گذشته — بازگشایی، مقایسه و خروجی", "history"),
    ("reports", "گزارش‌ها و خروجی", "PDF، JSON، CSV، Excel، نمودار PNG و فایل پروژه", "report"),
    ("settings", "تنظیمات", "ظاهر، فونت، اتصال‌ها، پایگاه داده و نسخه", "gear"),
]


def default_db_path() -> str:
    base = QStandardPaths.writableLocation(QStandardPaths.AppLocalDataLocation)
    if not base:
        base = str(Path.home() / ".smart-chemistry-lab")
    path = Path(base) / "smart_chemistry_lab.db"
    path.parent.mkdir(parents=True, exist_ok=True)
    return str(path)


def _nav_icon(kind: str, active: bool) -> QIcon:
    pixmap = QPixmap(52, 52)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing, True)
    color = QColor("#38BDF8" if active else "#8FA3BE")
    pen = QPen(color, 3.2)
    pen.setCapStyle(Qt.RoundCap)
    pen.setJoinStyle(Qt.RoundJoin)
    painter.setPen(pen)
    painter.setBrush(Qt.NoBrush)
    if kind == "home":
        painter.drawRoundedRect(9, 9, 14, 14, 3, 3)
        painter.drawRoundedRect(29, 9, 14, 14, 3, 3)
        painter.drawRoundedRect(9, 29, 14, 14, 3, 3)
        painter.drawRoundedRect(29, 29, 14, 14, 3, 3)
    elif kind == "flask":
        painter.drawLine(20, 6, 32, 6)
        painter.drawLine(22, 6, 22, 18)
        painter.drawLine(30, 6, 30, 18)
        painter.drawLine(22, 18, 10, 42)
        painter.drawLine(30, 18, 42, 42)
        painter.drawLine(10, 42, 42, 42)
        painter.setPen(QPen(QColor("#2DD4BF"), 3.0))
        painter.drawLine(17, 32, 35, 32)
        painter.drawArc(21, 35, 5, 5, 0, 360)
        painter.drawArc(28, 37, 4, 4, 0, 360)
    elif kind == "database":
        painter.drawEllipse(11, 7, 30, 10)
        painter.drawLine(11, 12, 11, 40)
        painter.drawLine(41, 12, 41, 40)
        painter.drawArc(11, 35, 30, 10, 180 * 16, 180 * 16)
        painter.drawArc(11, 20, 30, 10, 180 * 16, 180 * 16)
    elif kind == "layers":
        for offset in (0, 9, 18):
            y = 10 + offset
            painter.drawPoint(0, 0)
            painter.drawLine(26, y, 42, y + 8)
            painter.drawLine(42, y + 8, 26, y + 16)
            painter.drawLine(26, y + 16, 10, y + 8)
            painter.drawLine(10, y + 8, 26, y)
    elif kind == "cube":
        painter.drawLine(26, 6, 43, 15)
        painter.drawLine(43, 15, 43, 34)
        painter.drawLine(43, 34, 26, 44)
        painter.drawLine(26, 44, 9, 34)
        painter.drawLine(9, 34, 9, 15)
        painter.drawLine(9, 15, 26, 6)
        painter.drawLine(26, 24, 43, 15)
        painter.drawLine(26, 24, 9, 15)
        painter.drawLine(26, 24, 26, 44)
    elif kind == "chat":
        painter.drawRoundedRect(8, 9, 36, 26, 7, 7)
        painter.drawLine(16, 35, 13, 45)
        painter.drawLine(13, 45, 24, 35)
        painter.setBrush(QBrush(color))
        painter.setPen(Qt.NoPen)
        for cx in (17, 26, 35):
            painter.drawEllipse(cx - 2, 20, 5, 5)
    elif kind == "history":
        painter.drawArc(10, 10, 32, 32, 40 * 16, 300 * 16)
        painter.drawLine(26, 26, 26, 16)
        painter.drawLine(26, 26, 35, 30)
        painter.drawLine(11, 13, 11, 21)
        painter.drawLine(11, 13, 19, 13)
    elif kind == "report":
        painter.drawRoundedRect(13, 6, 26, 40, 3, 3)
        painter.drawLine(20, 17, 32, 17)
        painter.drawLine(20, 24, 32, 24)
        painter.drawLine(20, 31, 28, 31)
        painter.drawLine(20, 38, 28, 38)
    elif kind == "gear":
        painter.drawEllipse(19, 19, 14, 14)
        for angle in (0, 60, 120, 180, 240, 300):
            import math

            rad = math.radians(angle)
            cx, cy = 26, 26
            painter.drawLine(
                int(cx + 10 * math.cos(rad)), int(cy + 10 * math.sin(rad)),
                int(cx + 16 * math.cos(rad)), int(cy + 16 * math.sin(rad)),
            )
    painter.end()
    return QIcon(pixmap)


class MainWindow(QMainWindow):
    def __init__(self, db_path: str = None, controller: AppController = None, provider=None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("آزمایشگاه هوشمند شیمی | Smart Chemistry Lab")
        self.resize(1440, 880)
        self.setMinimumSize(1140, 680)
        self.thread_pool = QThreadPool.globalInstance()
        self._workers = []
        self.settings = AppSettings()
        self._theme_dark = self.settings.theme != "light"
        self._last_ai_summary = ""
        self._ai_generation = 0
        self._sidebar_collapsed = False
        animations_module.set_enabled(self.settings.animations)
        if QApplication.instance() is not None:
            apply_theme(QApplication.instance(), self.settings.theme, self.settings.font_px)
        if controller is None:
            effective_db = db_path or self.settings.database_path() or default_db_path()
            self._apply_ai_env(self.settings.ai_values())
            controller = AppController(effective_db, provider=provider)
            self._db_path = effective_db
        else:
            self._db_path = db_path or ""
        self.controller = controller
        self._apply_pubchem_base(self.settings.pubchem_base_url())

        self.dashboard_panel = DashboardPanel()
        self.lab_panel = LabPanel()
        self.pubchem_panel = PubChemPanel()
        self.materials_panel = MaterialsPanel()
        self.molecule_panel = MoleculePanel()
        self.ai_panel = AIPanel()
        self.history_panel = HistoryPanel()
        self.reports_panel = ReportsPanel()
        self.settings_panel = SettingsPanel()
        self.reports_panel.set_controller(self.controller)

        self.page_stack = QStackedWidget(self)
        self.page_stack.setObjectName("pageStack")
        for panel in (
            self.dashboard_panel, self.lab_panel, self.pubchem_panel,
            self.materials_panel, self.molecule_panel, self.ai_panel,
            self.history_panel, self.reports_panel, self.settings_panel,
        ):
            self.page_stack.addWidget(panel)
        self.tabs = self.page_stack

        central = QWidget(self)
        central.setLayoutDirection(Qt.RightToLeft)
        root_layout = QHBoxLayout(central)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)
        self.sidebar = self._build_sidebar()
        root_layout.addWidget(self.sidebar)
        content = QWidget(central)
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(0)
        content_layout.addWidget(self._build_header())
        content_layout.addWidget(self.page_stack, stretch=1)
        root_layout.addWidget(content, stretch=1)
        self.setCentralWidget(central)
        self.statusBar().setLayoutDirection(Qt.RightToLeft)
        self.setStatusBar(QStatusBar(self))
        self._connect_signals()
        self._sync_settings_panel()
        self.show_page(PAGE_DASHBOARD, announce=False)
        self.refresh_materials()
        self.reset_from_panel()
        self.dashboard_panel.refresh(self.controller)
        saved_title = self.settings.get_str(f"chat/title/{self.controller.session_id}")
        self.ai_panel.set_chat_title(saved_title or "گفت‌وگوی جاری")
        self.lab_panel.set_theme_mode(self._theme_dark)

    # --- settings helpers --------------------------------------------------------
    def _apply_ai_env(self, values: dict):
        mode = (values or {}).get("ai_mode") or ""
        if mode:
            os.environ["AI_MODE"] = "openai" if mode == "direct" else mode
        if values.get("ai_url"):
            os.environ["AI_API_URL"] = values["ai_url"]
        if values.get("ai_key"):
            os.environ["AI_API_KEY"] = values["ai_key"]
        if values.get("ai_model"):
            os.environ["AI_MODEL"] = values["ai_model"]

    def _apply_pubchem_base(self, base_url: str):
        base = (base_url or "").strip().rstrip("/")
        if not base or not base.startswith(("http://", "https://")):
            return
        import modules.chemical_database.pubchem_api as pubchem_api

        pubchem_api.PUG_REST_BASE = base
        if "/rest/pug" in base:
            pubchem_api.PUG_VIEW_BASE = base.replace("/rest/pug", "/rest/pug_view")

    def _sync_settings_panel(self):
        self.settings_panel.set_values(
            theme=self.settings.theme,
            font_px=self.settings.font_px,
            animations=self.settings.animations,
            ai=self.settings.ai_values(),
            pubchem_base=self.settings.pubchem_base_url(),
            db_path=self._db_path,
        )

    # --- shell -------------------------------------------------------------------
    def _build_sidebar(self) -> QWidget:
        sidebar = QFrame(self)
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(238)
        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(16, 18, 16, 16)
        layout.setSpacing(8)
        header_row = QHBoxLayout()
        title_box = QVBoxLayout()
        title_box.setSpacing(1)
        self.sidebar_title = QLabel("آزمایشگاه هوشمند شیمی")
        self.sidebar_title.setObjectName("sidebarTitle")
        self.sidebar_subtitle = QLabel("Smart Chemistry Lab")
        self.sidebar_subtitle.setObjectName("sidebarSub")
        title_box.addWidget(self.sidebar_title)
        title_box.addWidget(self.sidebar_subtitle)
        header_row.addLayout(title_box, stretch=1)
        self.sidebar_toggle = QPushButton("‹", sidebar)
        self.sidebar_toggle.setObjectName("sidebarToggle")
        self.sidebar_toggle.setToolTip("جمع‌کردن / بازکردن منوی کناری")
        self.sidebar_toggle.setCursor(Qt.PointingHandCursor)
        self.sidebar_toggle.clicked.connect(self._toggle_sidebar)
        header_row.addWidget(self.sidebar_toggle)
        layout.addLayout(header_row)
        layout.addSpacing(14)
        self.nav_label = QLabel("منوی اصلی")
        self.nav_label.setObjectName("hintLabel")
        layout.addWidget(self.nav_label)
        layout.addSpacing(4)
        self.nav_group = QButtonGroup(self)
        self.nav_group.setExclusive(True)
        self.nav_buttons = []
        for index, (_key, page_title, _sub, icon_kind) in enumerate(PAGES):
            button = QPushButton(page_title, sidebar)
            button.setObjectName("navButton")
            button.setCheckable(True)
            button.setCursor(Qt.PointingHandCursor)
            button.setIcon(_nav_icon(icon_kind, False))
            button.setIconSize(QSize(24, 24))
            button.setToolTip(page_title)
            button.clicked.connect(lambda _checked=False, i=index: self.show_page(i))
            self.nav_group.addButton(button, index)
            self.nav_buttons.append(button)
            layout.addWidget(button)
        layout.addStretch()
        self.ai_card = QFrame(sidebar)
        self.ai_card.setObjectName("subtleCard")
        ai_layout = QVBoxLayout(self.ai_card)
        ai_layout.setContentsMargins(12, 10, 12, 10)
        ai_layout.setSpacing(4)
        ai_title = QLabel("دستیار هوشمند")
        ai_title.setObjectName("sectionTitle")
        status_row = QHBoxLayout()
        dot = QLabel("")
        dot.setFixedSize(10, 10)
        dot.setStyleSheet("background-color: #34D399; border-radius: 5px;")
        self.ai_status_label = QLabel("حافظه جلسه فعال")
        self.ai_status_label.setObjectName("hintLabel")
        status_row.addWidget(dot)
        status_row.addWidget(self.ai_status_label)
        status_row.addStretch()
        ai_layout.addWidget(ai_title)
        ai_layout.addLayout(status_row)
        layout.addWidget(self.ai_card)
        layout.addSpacing(8)
        self.theme_action = QPushButton("تم روشن", sidebar)
        self.theme_action.setCheckable(True)
        self.theme_action.setCursor(Qt.PointingHandCursor)
        if not self._theme_dark:
            self.theme_action.setChecked(True)
            self.theme_action.setText("تم تیره")
        self.theme_action.toggled.connect(self._on_theme_toggled)
        layout.addWidget(self.theme_action)
        self.version_label = QLabel("نسخه ۱٫۰٫۰ — دسکتاپ")
        self.version_label.setObjectName("hintLabel")
        layout.addWidget(self.version_label)
        return sidebar

    def _toggle_sidebar(self):
        self._sidebar_collapsed = not self._sidebar_collapsed
        collapsed = self._sidebar_collapsed
        target = 72 if collapsed else 238

        def _apply_texts():
            for button, (_key, page_title, _sub, _icon) in zip(self.nav_buttons, PAGES):
                button.setText("" if collapsed else page_title)
            self.sidebar_title.setVisible(not collapsed)
            self.sidebar_subtitle.setVisible(not collapsed)
            self.nav_label.setVisible(not collapsed)
            self.ai_card.setVisible(not collapsed)
            self.version_label.setVisible(not collapsed)
            self.theme_action.setText(
                "" if collapsed else ("تم تیره" if not self._theme_dark else "تم روشن")
            )
            self.sidebar_toggle.setText("›" if collapsed else "‹")

        animations_module.animate_fixed_width(self.sidebar, target, on_done=_apply_texts)
        if not animations_module.is_enabled():
            _apply_texts()

    def _build_header(self) -> QWidget:
        header = QFrame(self)
        header.setObjectName("appHeader")
        header.setFixedHeight(70)
        layout = QHBoxLayout(header)
        layout.setContentsMargins(18, 8, 18, 8)
        layout.setSpacing(12)
        text_layout = QVBoxLayout()
        text_layout.setSpacing(1)
        self.header_title = QLabel(PAGES[0][1])
        self.header_title.setObjectName("headerTitle")
        self.header_subtitle = QLabel(PAGES[0][2])
        self.header_subtitle.setObjectName("headerSub")
        text_layout.addWidget(self.header_title)
        text_layout.addWidget(self.header_subtitle)
        layout.addLayout(text_layout, stretch=1)
        self.refresh_button = QPushButton("بازخوانی مواد", header)
        self.refresh_button.clicked.connect(self.refresh_materials)
        self.save_button = QPushButton("گزارش‌ها و خروجی", header)
        self.save_button.setObjectName("primaryButton")
        self.save_button.setCursor(Qt.PointingHandCursor)
        self.save_button.clicked.connect(lambda: self.show_page(PAGE_REPORTS))
        layout.addWidget(self.refresh_button)
        layout.addWidget(self.save_button)
        return header

    def show_page(self, index: int, announce: bool = True):
        if index < 0 or index >= len(PAGES):
            return
        self.page_stack.setCurrentIndex(index)
        _key, title, subtitle, icon_kind = PAGES[index]
        self.header_title.setText(title)
        self.header_subtitle.setText(subtitle)
        for i, button in enumerate(self.nav_buttons):
            button.setChecked(i == index)
            button.setIcon(_nav_icon(PAGES[i][3], i == index))
        current = self.page_stack.currentWidget()
        if current is not None:
            animations_module.fade_in(current)
        if index == PAGE_DASHBOARD:
            self.dashboard_panel.refresh(self.controller)
        elif index == PAGE_HISTORY:
            self.history_panel.refresh(self.controller)
        elif index == PAGE_REPORTS:
            self.reports_panel.refresh(self.controller)
        elif index == PAGE_AI:
            self.update_ai_context()
        if announce:
            self.statusBar().showMessage(title)

    def _connect_signals(self):
        self.dashboard_panel.navigate_requested.connect(self.show_page)
        self.lab_panel.reset_requested.connect(self.reset_from_panel)
        self.lab_panel.add_base_requested.connect(self.on_add_base)
        self.lab_panel.drop_requested.connect(self.on_add_drops)
        self.lab_panel.equivalence_requested.connect(self.on_add_to_equivalence)
        self.lab_panel.fill_burette_requested.connect(self.on_fill_burette)
        self.lab_panel.curve_requested.connect(self.on_curve_requested)
        self.lab_panel.equipment_changed.connect(self.on_equipment_changed)
        self.pubchem_panel.search_requested.connect(self.on_pubchem_search)
        self.pubchem_panel.molecule_requested.connect(self.on_molecule_requested)
        self.pubchem_panel.image_requested.connect(self.on_image_requested)
        self.pubchem_panel.safety_requested.connect(self.on_safety_requested)
        self.pubchem_panel.add_material_requested.connect(
            lambda payload: self.on_add_material(payload, goto_lab=False)
        )
        self.pubchem_panel.add_to_lab_requested.connect(
            lambda payload: self.on_add_material(payload, goto_lab=True)
        )
        self.materials_panel.material_selected.connect(self.on_material_selected)
        self.materials_panel.refresh_requested.connect(self.refresh_materials)
        self.materials_panel.edit_requested.connect(self.on_edit_material)
        self.materials_panel.delete_requested.connect(self.on_delete_material)
        self.materials_panel.import_requested.connect(self.on_import_materials)
        self.materials_panel.export_requested.connect(self.on_export_materials)
        self.ai_panel.ask_requested.connect(self.on_ai_ask)
        self.ai_panel.new_chat_requested.connect(self.on_new_chat)
        self.ai_panel.delete_chat_requested.connect(self.on_delete_chat)
        self.ai_panel.clear_history_requested.connect(self.on_clear_chat_history)
        self.ai_panel.rename_requested.connect(self.on_rename_chat)
        self.ai_panel.stop_requested.connect(self.on_stop_generation)
        self.history_panel.reopen_requested.connect(self.on_reopen_experiment)
        self.reports_panel.project_loaded.connect(self.on_project_loaded)
        self.settings_panel.theme_changed.connect(self.on_theme_setting)
        self.settings_panel.font_changed.connect(self.on_font_setting)
        self.settings_panel.animations_changed.connect(self.on_animations_setting)
        self.settings_panel.ai_settings_changed.connect(self.on_ai_settings)
        self.settings_panel.pubchem_settings_changed.connect(self.on_pubchem_setting)
        self.settings_panel.database_path_changed.connect(self.on_database_setting)

    def _show_error(self, message: str):
        self.statusBar().showMessage(message)
        QMessageBox.warning(self, "خطا", message)

    def _start_worker(self, fn, on_finished, on_error=None, busy_setter=None):
        worker = FunctionWorker(fn)
        self._workers.append(worker)

        def cleanup(*_args):
            if worker in self._workers:
                self._workers.remove(worker)
            if busy_setter is not None:
                busy_setter(False)

        def handle_error(message):
            cleanup()
            if on_error is not None:
                on_error(message)
            else:
                self._show_error(message)

        def handle_finished(result):
            cleanup()
            on_finished(result)

        worker.signals.finished.connect(handle_finished)
        worker.signals.error.connect(handle_error)
        if busy_setter is not None:
            busy_setter(True)
        self.thread_pool.start(worker)
        return worker

    # --- materials -----------------------------------------------------------------
    def refresh_materials(self):
        try:
            materials = self.controller.list_materials()
        except Exception as exc:
            self._show_error(str(exc))
            return
        self.materials_panel.set_materials(materials)
        self.lab_panel.set_materials(materials)

    def on_edit_material(self, material_id: int, fields: dict):
        try:
            self.controller.update_material(material_id, **fields)
        except Exception as exc:
            self._show_error(str(exc))
            return
        self.refresh_materials()
        self.statusBar().showMessage("ماده ویرایش شد")

    def on_delete_material(self, material_id: int):
        try:
            self.controller.delete_material(material_id)
        except Exception as exc:
            self._show_error(str(exc))
            return
        self.refresh_materials()
        self.statusBar().showMessage("ماده حذف شد")

    def on_import_materials(self, path: str):
        imported = 0
        errors = []
        try:
            suffix = Path(path).suffix.lower()
            rows = []
            if suffix == ".csv":
                with open(path, newline="", encoding="utf-8") as fh:
                    rows = list(csv.DictReader(fh))
            else:
                data = json.loads(Path(path).read_text(encoding="utf-8"))
                rows = data if isinstance(data, list) else [data]
            for row in rows:
                if not isinstance(row, dict) or not (row.get("name") or "").strip():
                    errors.append("ردیف بدون نام نادیده گرفته شد")
                    continue

                def _float(key):
                    value = row.get(key)
                    return None if value in (None, "") else float(value)

                material = Material(
                    name=str(row["name"]).strip(),
                    formula=row.get("formula") or row.get("molecular_formula"),
                    smiles=row.get("smiles") or row.get("canonical_smiles"),
                    molar_mass=_float("molar_mass") if row.get("molar_mass") is not None else _float("molecular_weight"),
                    category=row.get("category") or "other",
                    is_acid=bool(row.get("is_acid")),
                    is_base=bool(row.get("is_base")),
                    ka=_float("ka"),
                    kb=_float("kb"),
                    color=row.get("color") or "#4aa3ff",
                    hazard=row.get("hazard") or row.get("safety") or "",
                    source=row.get("source") or "import",
                    confidence=row.get("confidence") or "user",
                    active=True,
                )
                self.controller.db.upsert_material(material)
                imported += 1
        except Exception as exc:  # noqa: BLE001
            self._show_error(f"ورود مواد ناموفق بود:\n{exc}")
            return
        self.refresh_materials()
        message = f"{imported} ماده وارد شد."
        if errors:
            message += "\n" + "\n".join(errors[:5])
        QMessageBox.information(self, "ورود مواد", message)

    def on_export_materials(self, path: str, materials):
        records = []
        for material in materials or []:
            records.append({
                "id": getattr(material, "id", None),
                "name": material.name,
                "formula": material.formula,
                "smiles": material.smiles,
                "molar_mass": material.molar_mass,
                "category": material.category,
                "is_acid": bool(material.is_acid),
                "is_base": bool(material.is_base),
                "ka": material.ka,
                "kb": material.kb,
                "hazard": material.hazard,
                "source": material.source,
            })
        try:
            suffix = Path(path).suffix.lower()
            if suffix == ".csv":
                with open(path, "w", newline="", encoding="utf-8") as fh:
                    writer = csv.DictWriter(fh, fieldnames=list(records[0].keys()) if records else ["name"])
                    writer.writeheader()
                    writer.writerows(records)
            elif suffix == ".xlsx":
                from openpyxl import Workbook

                workbook = Workbook()
                sheet = workbook.active
                sheet.title = "Materials"
                headers = list(records[0].keys()) if records else ["name"]
                sheet.append(headers)
                for record in records:
                    sheet.append([record.get(key) for key in headers])
                workbook.save(path)
            else:
                Path(path).parent.mkdir(parents=True, exist_ok=True)
                Path(path).write_text(
                    json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8"
                )
        except Exception as exc:  # noqa: BLE001
            self._show_error(f"خروج مواد ناموفق بود:\n{exc}")
            return
        QMessageBox.information(self, "خروج مواد", f"مواد ذخیره شدند:\n{path}")

    # --- lab -----------------------------------------------------------------------
    def reset_from_panel(self):
        try:
            acid, base, indicator = self.lab_panel.build_specs()
            state = self.controller.reset_simulation(acid, base, indicator)
        except Exception as exc:
            self._show_error(str(exc))
            return
        self.apply_state_and_curve(state)
        self.statusBar().showMessage("آزمایش جدید شروع شد")

    def apply_state_and_curve(self, state):
        self.lab_panel.apply_state(state)
        try:
            curve = self.controller.simulation_curve()
            self.lab_panel.set_curve(curve, state)
        except Exception as exc:
            self.statusBar().showMessage(f"خطا در رسم منحنی: {exc}")
        self.update_ai_context()

    def update_ai_context(self):
        try:
            context = self.controller.experiment_context()
        except Exception:
            return
        text = (
            f"اسید: {context.get('acid_name') or '—'} | {context.get('acid_concentration')} mol/L در "
            f"{context.get('acid_volume_ml')} mL | باز: {context.get('base_name') or '—'} | "
            f"{context.get('base_concentration')} mol/L | حجم افزوده: {context.get('base_volume_ml')} mL | "
            f"pH فعلی موتور: {float(context.get('measured_ph') or 0):.3f}"
        )
        self.ai_panel.set_context_summary(text)

    def on_add_base(self, volume_ml: float):
        try:
            state = self.controller.add_base(volume_ml)
        except Exception as exc:
            self._show_error(str(exc))
            return
        self.apply_state_and_curve(state)

    def on_add_drops(self, drops: int, drop_ml: float):
        try:
            state = self.controller.add_drops(drops, drop_ml)
        except Exception as exc:
            self._show_error(str(exc))
            return
        self.apply_state_and_curve(state)

    def on_add_to_equivalence(self):
        try:
            state = self.controller.add_to_equivalence()
        except Exception as exc:
            self._show_error(str(exc))
            return
        self.apply_state_and_curve(state)
        self.statusBar().showMessage("محلول تا نقطه هم‌ارزی افزوده شد")

    def on_fill_burette(self):
        state = self.controller.fill_burette()
        self.apply_state_and_curve(state)
        self.statusBar().showMessage("بورت پر شد")

    def on_curve_requested(self):
        self.apply_state_and_curve(self.controller.simulation_state())

    def on_equipment_changed(self, payload: dict):
        try:
            state = self.controller.apply_equipment(**payload)
        except Exception as exc:
            self.statusBar().showMessage(str(exc))
            return
        self.apply_state_and_curve(state)

    # --- PubChem ---------------------------------------------------------------------
    def on_pubchem_search(self, query: str, input_type: str):
        self.statusBar().showMessage("در حال جستجو در PubChem...")
        self.dashboard_panel.set_status(pubchem_text="PubChem: در حال دریافت داده...")
        self._start_worker(
            lambda: self.controller.search_chemicals(query, input_type),
            self._on_search_finished,
            on_error=lambda message: self.pubchem_panel.set_error(message),
            busy_setter=self.pubchem_panel.set_busy,
        )

    def _on_search_finished(self, results):
        self.pubchem_panel.set_results(results)
        if results:
            chem = results[0]
            name = chem.display_title() if hasattr(chem, "display_title") else str(chem)
            self.statusBar().showMessage(f"یافت شد: {name}")
            self.dashboard_panel.set_status(pubchem_text=f"PubChem: آخرین جستجو — {name}")
            if getattr(chem, "safety", None):
                self.pubchem_panel.set_safety(chem.safety)
        else:
            self.statusBar().showMessage("ماده‌ای در PubChem یافت نشد")

    def on_molecule_requested(self, identifier, input_type: str):
        self.statusBar().showMessage("در حال دریافت ساختار سه‌بعدی از PubChem...")
        self._start_worker(
            lambda: self.controller.fetch_molecule(identifier, input_type),
            lambda molecule: self._on_molecule_finished(molecule, identifier),
            on_error=lambda message: self._show_error(f"دریافت ساختار سه‌بعدی ناموفق: {message}"),
            busy_setter=self.pubchem_panel.set_busy,
        )

    def _on_molecule_finished(self, molecule, identifier):
        title = ""
        formula = ""
        cid = None
        chem = self.controller.current_chemical
        if chem is not None and hasattr(chem, "display_title"):
            title = chem.display_title()
            formula = getattr(chem, "molecular_formula", "") or ""
            cid = getattr(chem, "cid", None)
        else:
            title = str(identifier)
        if molecule is not None:
            self.molecule_panel.set_molecule(molecule, title, formula=formula, cid=cid)
        else:
            self.molecule_panel.set_molecule(None, title)
        self.show_page(PAGE_MOLECULE)
        if molecule is None:
            self.statusBar().showMessage("ساختار سه‌بعدی برای این ماده یافت نشد")
        else:
            self.statusBar().showMessage("ساختار سه‌بعدی بارگذاری شد")

    def on_image_requested(self, identifier, input_type: str):
        self.statusBar().showMessage("در حال دریافت تصویر دوبعدی از PubChem...")
        self._start_worker(
            lambda: self.controller.fetch_2d_png(identifier, input_type),
            self._on_image_finished,
            on_error=lambda message: self._show_error(f"دریافت تصویر ناموفق: {message}"),
            busy_setter=self.pubchem_panel.set_busy,
        )

    def _on_image_finished(self, data):
        self.molecule_panel.set_2d_image(data or b"")
        self.show_page(PAGE_MOLECULE)
        self.statusBar().showMessage("تصویر دوبعدی بارگذاری شد" if data else "تصویر دوبعدی یافت نشد")

    def on_safety_requested(self, cid: int):
        self.statusBar().showMessage("در حال دریافت اطلاعات ایمنی از PubChem...")
        self._start_worker(
            lambda: self.controller.fetch_safety(cid),
            lambda safety: self.pubchem_panel.set_safety(safety),
            on_error=lambda message: self._show_error(message),
            busy_setter=self.pubchem_panel.set_busy,
        )

    def on_add_material(self, payload: dict, goto_lab: bool = False):
        try:
            material = self.controller.add_material_from_chemical(
                payload.get("chemical"),
                is_acid=bool(payload.get("is_acid")),
                is_base=bool(payload.get("is_base")),
                ka=payload.get("ka"),
                kb=payload.get("kb"),
                category=str(payload.get("category") or "other"),
            )
        except Exception as exc:
            self._show_error(str(exc))
            return
        self.refresh_materials()
        self.statusBar().showMessage(f"ماده «{material.name}» به آزمایشگاه افزوده شد")
        if goto_lab:
            self.lab_panel.load_material(material)
            self.show_page(PAGE_LAB)
            self.reset_from_panel()
        else:
            self.show_page(PAGE_MATERIALS)

    def on_material_selected(self, material):
        self.lab_panel.load_material(material)
        self.show_page(PAGE_LAB)
        self.reset_from_panel()
        self.statusBar().showMessage(f"ماده {material.name} در آزمایشگاه بارگذاری شد")

    # --- AI chat ----------------------------------------------------------------------
    def on_ai_ask(self, question: str):
        self._ai_generation += 1
        generation = self._ai_generation
        self.ai_panel.append_user(question)
        self.dashboard_panel.set_status(ai_text="دستیار هوشمند: در حال پردازش...")
        self.statusBar().showMessage("در حال ارسال پرسش به دستیار هوشمند...")

        def finished(result):
            if generation != self._ai_generation:
                return
            self.ai_panel.append_result(result, user_question=question)
            if isinstance(result, dict):
                parsed = result.get("parsed")
                if isinstance(parsed, dict) and parsed.get("explanation_fa"):
                    self._last_ai_summary = str(parsed.get("explanation_fa"))
                else:
                    self._last_ai_summary = str(result.get("raw_text") or "")
            self.reports_panel.set_ai_summary(self._last_ai_summary)
            self.dashboard_panel.set_status(ai_text="دستیار هوشمند: پاسخ دریافت شد")
            self.statusBar().showMessage("پاسخ دستیار دریافت شد")

        def failed(message):
            if generation != self._ai_generation:
                return
            self.ai_panel.append_error(message, user_question=question)
            self.dashboard_panel.set_status(ai_text="دستیار هوشمند: خطا در دریافت پاسخ")
            self.statusBar().showMessage(f"خطای دستیار: {message}")

        self._start_worker(
            lambda: self.controller.ask_ai(question),
            finished,
            on_error=failed,
            busy_setter=self.ai_panel.set_busy,
        )

    def on_stop_generation(self):
        self._ai_generation += 1
        self.ai_panel.set_busy(False)
        self.ai_panel.append_system("تولید پاسخ توسط کاربر متوقف شد.")
        self.statusBar().showMessage("تولید پاسخ متوقف شد")

    def on_new_chat(self):
        self.controller.new_chat_session()
        self.ai_panel.clear_messages()
        self.ai_panel.append_system("گفت‌وگوی جدید شروع شد.")
        self.ai_panel.set_chat_title("گفت‌وگوی جدید")
        self.statusBar().showMessage("گفت‌وگوی جدید شروع شد")

    def on_delete_chat(self):
        try:
            self.controller.delete_chat_session(self.controller.session_id)
        except Exception as exc:
            self._show_error(str(exc))
            return
        self.controller.new_chat_session()
        self.ai_panel.clear_messages()
        self.ai_panel.append_system("گفت‌وگو حذف شد و گفت‌وگوی جدیدی شروع می‌شود.")
        self.ai_panel.set_chat_title("گفت‌وگوی جدید")

    def on_clear_chat_history(self):
        try:
            self.controller.delete_chat_session(self.controller.session_id)
        except Exception as exc:
            self._show_error(str(exc))
            return
        self.controller.new_chat_session()
        self.ai_panel.clear_messages()
        self.ai_panel.append_system("تاریخچه این گفت‌وگو پاک شد.")
        self.ai_panel.set_chat_title("گفت‌وگوی جدید")

    def on_rename_chat(self, title: str):
        self.settings.set(f"chat/title/{self.controller.session_id}", title)
        self.statusBar().showMessage("عنوان گفت‌وگو ثبت شد")

    # --- history / project --------------------------------------------------------------
    def on_reopen_experiment(self, project_id: int):
        try:
            context = self.controller.restore_experiment(project_id)
        except Exception as exc:
            self._show_error(str(exc))
            return
        if not context:
            self._show_error("این آزمایش زمینه ذخیره‌شده قابل بازگشایی ندارد.")
            return
        self._apply_restored_context(context)
        self.statusBar().showMessage("آزمایش از تاریخچه بازگشایی شد")

    def on_project_loaded(self, data: dict):
        context = (data or {}).get("context") or {}
        if not context:
            self._show_error("پرونده پروژه شرایط آزمایش ندارد.")
            return
        self._apply_restored_context(context)
        self.statusBar().showMessage("پروژه آزمایش بارگذاری شد")

    def _apply_restored_context(self, context: dict):
        self.lab_panel.apply_context(context)
        self.show_page(PAGE_LAB)
        self.reset_from_panel()
        added = context.get("base_volume_ml")
        if isinstance(added, (int, float)) and float(added) > 0:
            try:
                state = self.controller.add_base(float(added))
                self.apply_state_and_curve(state)
            except Exception as exc:  # noqa: BLE001
                self.statusBar().showMessage(f"بازگردانی حجم افزوده ناموفق: {exc}")

    # --- settings --------------------------------------------------------------------------
    def _apply_theme(self, mode: str):
        self._theme_dark = mode != "light"
        self.settings.theme = mode
        if QApplication.instance() is not None:
            apply_theme(QApplication.instance(), mode, self.settings.font_px)
        self.lab_panel.set_theme_mode(self._theme_dark)
        self.theme_action.blockSignals(True)
        self.theme_action.setChecked(not self._theme_dark)
        self.theme_action.setText("تم تیره" if not self._theme_dark else "تم روشن")
        self.theme_action.blockSignals(False)

    def on_theme_setting(self, mode: str):
        self._apply_theme(mode)

    def _on_theme_toggled(self, checked: bool):
        self._theme_dark = not checked
        self.theme_action.setText("تم تیره" if checked else "تم روشن")
        self.on_theme_setting("light" if checked else "dark")

    def on_font_setting(self, font_px: int):
        self.settings.font_px = int(font_px)
        if QApplication.instance() is not None:
            apply_theme(QApplication.instance(), self.settings.theme, int(font_px))

    def on_animations_setting(self, enabled: bool):
        self.settings.animations = bool(enabled)
        animations_module.set_enabled(bool(enabled))

    def on_ai_settings(self, values: dict):
        key_map = {
            "ai_mode": "ai/mode",
            "ai_url": "ai/api_url",
            "ai_key": "ai/api_key",
            "ai_model": "ai/model",
        }
        for key, value in (values or {}).items():
            self.settings.set(key_map.get(key, key), value or "")
        self._apply_ai_env(values)
        try:
            from modules.ai_assistant.providers import get_provider

            mode = (values or {}).get("ai_mode") or "auto"
            self.controller.assistant.provider = get_provider(
                "openai" if mode == "direct" else mode
            )
        except Exception as exc:  # noqa: BLE001
            self.statusBar().showMessage(f"اعمال تنظیمات دستیار ناموفق: {exc}")
            return
        self.statusBar().showMessage("تنظیمات دستیار اعمال شد")
        self.dashboard_panel.set_status(ai_text="دستیار هوشمند: تنظیمات جدید اعمال شد")

    def on_pubchem_setting(self, base_url: str):
        self.settings.set("pubchem/base_url", base_url or "")
        self._apply_pubchem_base(base_url)
        self.statusBar().showMessage("نشانی PubChem اعمال شد")

    def on_database_setting(self, path: str):
        self.settings.set("database/path", path or "")
        self._db_path = path

    # --- legacy report save (header compatibility) --------------------------------------------
    def save_report(self):
        directory = QFileDialog.getExistingDirectory(self, "انتخاب پوشه ذخیره گزارش")
        if not directory:
            return
        try:
            paths = self.controller.write_report_files(directory, ai_summary=self._last_ai_summary or None)
        except Exception as exc:
            self._show_error(str(exc))
            return
        self.statusBar().showMessage(f"گزارش ذخیره شد: {paths.get('markdown')}")
        QMessageBox.information(self, "ذخیره گزارش", f"گزارش در مسیر زیر ذخیره شد:\n{paths.get('markdown')}")

    def closeEvent(self, event):
        try:
            self.controller.close()
        finally:
            super().closeEvent(event)


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Smart Chemistry Lab")
    app.setOrganizationName("Smart Chemistry Lab")
    settings = AppSettings()
    animations_module.set_enabled(settings.animations)
    apply_theme(app, settings.theme, settings.font_px)
    window = MainWindow()
    window.setLayoutDirection(Qt.RightToLeft)
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
