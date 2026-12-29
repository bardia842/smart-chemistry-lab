import sys
from pathlib import Path

from PySide6.QtCore import QStandardPaths, QThreadPool
from PySide6.QtGui import QAction, QGuiApplication
from PySide6.QtWidgets import (
    QApplication, QFileDialog, QMainWindow, QMessageBox, QStatusBar, QTabWidget, QWidget, QVBoxLayout,
)

from app.controllers.app_controller import AppController
from app.controllers.worker import FunctionWorker
from app.panels.ai_panel import AIPanel
from app.panels.lab_panel import LabPanel
from app.panels.materials_panel import MaterialsPanel
from app.panels.molecule_panel import MoleculePanel
from app.panels.pubchem_panel import PubChemPanel
from app.styles.theme import apply_theme


def default_db_path() -> str:
    base = QStandardPaths.writableLocation(QStandardPaths.AppLocalDataLocation)
    if not base:
        base = str(Path.home() / ".smart-chemistry-lab")
    path = Path(base) / "smart_chemistry_lab.db"
    path.parent.mkdir(parents=True, exist_ok=True)
    return str(path)


class MainWindow(QMainWindow):
    def __init__(self, db_path: str = None, controller: AppController = None, provider=None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("آزمایشگاه هوشمند شیمی | Smart Chemistry Lab")
        self.resize(1320, 860)
        self.thread_pool = QThreadPool.globalInstance()
        self._workers = []
        self._theme_dark = True
        self._last_ai_summary = ""
        self.controller = controller or AppController(db_path or default_db_path(), provider=provider)

        central = QWidget(self)
        layout = QVBoxLayout(central)
        layout.setContentsMargins(10, 10, 10, 10)
        self.tabs = QTabWidget()
        self.lab_panel = LabPanel()
        self.pubchem_panel = PubChemPanel()
        self.materials_panel = MaterialsPanel()
        self.molecule_panel = MoleculePanel()
        self.ai_panel = AIPanel()
        self.tabs.addTab(self.lab_panel, "آزمایشگاه مجازی")
        self.tabs.addTab(self.pubchem_panel, "بانک مواد PubChem")
        self.tabs.addTab(self.materials_panel, "مواد ذخیره‌شده")
        self.tabs.addTab(self.molecule_panel, "ساختار سه‌بعدی")
        self.tabs.addTab(self.ai_panel, "دستیار هوشمند")
        layout.addWidget(self.tabs)
        self.setCentralWidget(central)
        self.setStatusBar(QStatusBar(self))
        self._build_toolbar()
        self._connect_signals()
        if QApplication.instance() is not None:
            apply_theme(QApplication.instance(), "dark")
        self.refresh_materials()
        self.reset_from_panel()

    def _build_toolbar(self):
        toolbar = self.addToolBar("ابزارها")
        self.theme_action = QAction("تم روشن", self)
        self.theme_action.setCheckable(True)
        self.theme_action.toggled.connect(self._on_theme_toggled)
        toolbar.addAction(self.theme_action)
        save_action = QAction("ذخیره گزارش آزمایش", self)
        save_action.triggered.connect(self.save_report)
        toolbar.addAction(save_action)
        refresh_action = QAction("بازخوانی مواد", self)
        refresh_action.triggered.connect(self.refresh_materials)
        toolbar.addAction(refresh_action)
        self.statusBar().showMessage("آماده")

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
        self.tabs.setCurrentWidget(self.molecule_panel)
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
        self.tabs.setCurrentWidget(self.molecule_panel)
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
        self.tabs.setCurrentWidget(self.materials_panel)

    def on_material_selected(self, material):
        self.lab_panel.load_material(material)
        self.tabs.setCurrentWidget(self.lab_panel)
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
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
