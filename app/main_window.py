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
from app.panels.lab_panel import LabPanel
from app.panels.materials_panel import MaterialsPanel
from app.panels.molecule_panel import MoleculePanel
from app.panels.pubchem_panel import PubChemPanel
from app.styles.theme import apply_theme

PAGES = [
    ("lab", "آزمایشگاه مجازی", "شبیه‌سازی تیتراسیون، تجهیزات سه‌بعدی و منحنی pH", "flask"),
    ("pubchem", "بانک مواد PubChem", "فرمول، جرم مولی، SMILES و ایمنی — مستقیم از PubChem", "database"),
    ("materials", "مواد ذخیره‌شده", "مواد ثبت‌شده در پایگاه داده محلی آزمایشگاه", "layers"),
    ("molecule", "ساختار سه‌بعدی", "مولکول تعاملی با چرخش، زوم و حالت‌های نمایشی", "cube"),
    ("ai", "دستیار هوشمند", "گفت‌وگوی چندمرحله‌ای با حافظه جلسه و زمینه آزمایش", "chat"),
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
    if kind == "flask":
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
        self._theme_dark = True
        self._last_ai_summary = ""
        if QApplication.instance() is not None:
            apply_theme(QApplication.instance(), "dark")
        self.controller = controller or AppController(db_path or default_db_path(), provider=provider)

        self.lab_panel = LabPanel()
        self.pubchem_panel = PubChemPanel()
        self.materials_panel = MaterialsPanel()
        self.molecule_panel = MoleculePanel()
        self.ai_panel = AIPanel()

        self.page_stack = QStackedWidget(self)
        self.page_stack.setObjectName("pageStack")
        for panel in (self.lab_panel, self.pubchem_panel, self.materials_panel, self.molecule_panel, self.ai_panel):
            self.page_stack.addWidget(panel)
        self.tabs = self.page_stack

        central = QWidget(self)
        central.setLayoutDirection(Qt.RightToLeft)
        root_layout = QHBoxLayout(central)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)
        root_layout.addWidget(self._build_sidebar())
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
        self.show_page(0, announce=False)
        self.refresh_materials()
        self.reset_from_panel()

    def _build_sidebar(self) -> QWidget:
        sidebar = QFrame(self)
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(238)
        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(16, 18, 16, 16)
        layout.setSpacing(8)
        title = QLabel("آزمایشگاه هوشمند شیمی")
        title.setObjectName("sidebarTitle")
        subtitle = QLabel("Smart Chemistry Lab")
        subtitle.setObjectName("sidebarSub")
        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addSpacing(14)
        nav_label = QLabel("منوی اصلی")
        nav_label.setObjectName("hintLabel")
        layout.addWidget(nav_label)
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
            button.clicked.connect(lambda _checked=False, i=index: self.show_page(i))
            self.nav_group.addButton(button, index)
            self.nav_buttons.append(button)
            layout.addWidget(button)
        layout.addStretch()
        ai_card = QFrame(sidebar)
        ai_card.setObjectName("subtleCard")
        ai_layout = QVBoxLayout(ai_card)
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
        layout.addWidget(ai_card)
        layout.addSpacing(8)
        self.theme_action = QPushButton("تم روشن", sidebar)
        self.theme_action.setCheckable(True)
        self.theme_action.setCursor(Qt.PointingHandCursor)
        self.theme_action.toggled.connect(self._on_theme_toggled)
        layout.addWidget(self.theme_action)
        version = QLabel("نسخه ۱٫۰٫۰ — دسکتاپ")
        version.setObjectName("hintLabel")
        layout.addWidget(version)
        return sidebar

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
        refresh_action = QAction("بازخوانی مواد", self)
        refresh_action.triggered.connect(self.refresh_materials)
        self.refresh_button = QPushButton("بازخوانی مواد", header)
        self.refresh_button.clicked.connect(self.refresh_materials)
        self.save_button = QPushButton("ذخیره گزارش آزمایش", header)
        self.save_button.setObjectName("primaryButton")
        self.save_button.setCursor(Qt.PointingHandCursor)
        self.save_button.clicked.connect(self.save_report)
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
        if announce:
            self.statusBar().showMessage(title)

    def _connect_signals(self):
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
        self.pubchem_panel.add_material_requested.connect(self.on_add_material)
        self.materials_panel.material_selected.connect(self.on_material_selected)
        self.materials_panel.refresh_requested.connect(self.refresh_materials)
        self.ai_panel.ask_requested.connect(self.on_ai_ask)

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

    def refresh_materials(self):
        try:
            materials = self.controller.list_materials()
        except Exception as exc:
            self._show_error(str(exc))
            return
        self.materials_panel.set_materials(materials)
        self.lab_panel.set_materials(materials)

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

    def on_pubchem_search(self, query: str, input_type: str):
        self.statusBar().showMessage("در حال جستجو در PubChem...")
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
        chem = self.controller.current_chemical
        if chem is not None and hasattr(chem, "display_title"):
            title = chem.display_title()
        else:
            title = str(identifier)
        self.molecule_panel.set_molecule(molecule, title)
        self.show_page(3)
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
        self.show_page(3)
        self.statusBar().showMessage("تصویر دوبعدی بارگذاری شد" if data else "تصویر دوبعدی یافت نشد")

    def on_safety_requested(self, cid: int):
        self.statusBar().showMessage("در حال دریافت اطلاعات ایمنی از PubChem...")
        self._start_worker(
            lambda: self.controller.fetch_safety(cid),
            lambda safety: self.pubchem_panel.set_safety(safety),
            on_error=lambda message: self._show_error(message),
            busy_setter=self.pubchem_panel.set_busy,
        )

    def on_add_material(self, payload: dict):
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
        self.show_page(2)

    def on_material_selected(self, material):
        self.lab_panel.load_material(material)
        self.show_page(0)
        self.reset_from_panel()
        self.statusBar().showMessage(f"ماده {material.name} در آزمایشگاه بارگذاری شد")

    def on_ai_ask(self, question: str):
        self.ai_panel.append_user(question)
        self.statusBar().showMessage("در حال ارسال پرسش به دستیار هوشمند...")

        def finished(result):
            self.ai_panel.append_result(result)
            if isinstance(result, dict):
                parsed = result.get("parsed")
                if isinstance(parsed, dict) and parsed.get("explanation_fa"):
                    self._last_ai_summary = str(parsed.get("explanation_fa"))
                else:
                    self._last_ai_summary = str(result.get("raw_text") or "")
            self.statusBar().showMessage("پاسخ دستیار دریافت شد")

        self._start_worker(
            lambda: self.controller.ask_ai(question),
            finished,
            on_error=lambda message: self.ai_panel.append_error(message),
            busy_setter=self.ai_panel.set_busy,
        )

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

    def _on_theme_toggled(self, checked: bool):
        self._theme_dark = not checked
        mode = "light" if checked else "dark"
        self.theme_action.setText("تم تیره" if checked else "تم روشن")
        if QApplication.instance() is not None:
            apply_theme(QApplication.instance(), mode)
        self.lab_panel.set_theme_mode(self._theme_dark)

    def closeEvent(self, event):
        try:
            self.controller.close()
        finally:
            super().closeEvent(event)


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Smart Chemistry Lab")
    app.setOrganizationName("Smart Chemistry Lab")
    apply_theme(app, "dark")
    window = MainWindow()
    window.setLayoutDirection(Qt.RightToLeft)
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
