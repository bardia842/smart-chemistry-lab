import json
import tempfile
from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFileDialog, QHBoxLayout, QLabel, QListWidget, QMessageBox, QPushButton,
    QVBoxLayout, QWidget,
)

from app.services.export_service import (
    experiment_record, read_project_file, render_chart_png, write_csv,
    write_excel, write_json, write_project_file,
)
from modules.reporting.report_generator import ReportGenerator


class ReportsPanel(QWidget):
    project_loaded = Signal(dict)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._controller = None
        self._ai_summary = ""
        title = QLabel("گزارش‌ها و خروجی‌ها")
        title.setObjectName("panelTitle")
        subtitle = QLabel(
            "خروجی واقعی از داده‌های موتور شیمی و پایگاه داده: PDF، JSON، CSV، Excel، نمودار PNG و فایل پروژه آزمایش. "
            "همه مسیرها با پنجره انتخاب فایل تعیین می‌شوند."
        )
        subtitle.setObjectName("hintLabel")
        subtitle.setWordWrap(True)
        self.status_label = QLabel("آماده خروجی‌گیری از آزمایش جاری")
        self.status_label.setObjectName("hintLabel")

        def button(text, handler, primary=False):
            widget = QPushButton(text)
            if primary:
                widget.setObjectName("primaryButton")
            widget.clicked.connect(handler)
            return widget

        row1 = QHBoxLayout()
        row1.addWidget(button("گزارش PDF آزمایش جاری", self._export_pdf, primary=True))
        row1.addWidget(button("خروجی JSON آزمایش", self._export_json))
        row1.addWidget(button("خروجی CSV نتایج عددی", self._export_csv))
        row1.addWidget(button("خروجی Excel", self._export_excel))
        row2 = QHBoxLayout()
        row2.addWidget(button("نمودار تیتراسیون (PNG)", self._export_chart_png))
        row2.addWidget(button("ذخیره فایل پروژه آزمایش", self._save_project))
        row2.addWidget(button("بازکردن فایل پروژه آزمایش", self._open_project))
        row2.addWidget(button("ثبت آزمایش جاری در تاریخچه", self._save_to_history, primary=True))

        self.history_list = QListWidget()
        self.history_list.setMinimumHeight(120)
        history_buttons = QHBoxLayout()
        history_buttons.addWidget(button("بازخوانی فهرست گزارش‌های ذخیره‌شده", lambda: self.refresh(self._controller)))
        history_buttons.addWidget(button("خروجی JSON از آزمایش انتخاب‌شده", lambda: self._export_history("json")))
        history_buttons.addWidget(button("خروجی CSV از آزمایش انتخاب‌شده", lambda: self._export_history("csv")))
        history_buttons.addStretch()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)
        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addLayout(row1)
        layout.addLayout(row2)
        layout.addWidget(self.status_label)
        layout.addWidget(QLabel("آزمایش‌های ثبت‌شده (مدیریت گزارش‌های گذشته)"))
        layout.addWidget(self.history_list, stretch=1)
        layout.addLayout(history_buttons)

    # --- plumbing -------------------------------------------------------------
    def set_controller(self, controller):
        self._controller = controller

    def set_ai_summary(self, text: str):
        self._ai_summary = text or ""

    def _ok(self, message: str):
        self.status_label.setText(message)
        QMessageBox.information(self, "خروجی", message)

    def _fail(self, message: str):
        self.status_label.setText(message)
        QMessageBox.warning(self, "خطا", message)

    def _need_controller(self):
        if self._controller is None:
            self._fail("کنترلر برنامه در دسترس نیست.")
            return False
        return True

    def refresh(self, controller=None):
        if controller is not None:
            self._controller = controller
        self.history_list.clear()
        if self._controller is None:
            return
        try:
            projects = self._controller.list_experiments()
        except Exception:
            projects = []
        for project in projects:
            item_text = project.get("name") or "آزمایش"
            if project.get("created_at"):
                item_text += f" ({project['created_at'][:10]})"
            self.history_list.addItem(item_text)
        self._history_projects = projects

    # --- current experiment exports ---------------------------------------------
    def _export_pdf(self):
        if not self._need_controller():
            return
        path, _ = QFileDialog.getSaveFileName(self, "ذخیره گزارش PDF", "", "PDF (*.pdf)")
        if not path:
            return
        try:
            context = self._controller.experiment_context()
            state = self._controller.simulation_state()
            points = self._controller.titration_points()
            chart_path = None
            if points:
                handle = tempfile.NamedTemporaryFile(
                    suffix=".png", delete=False
                )
                handle.close()
                chart_path = render_chart_png(
                    handle.name, points,
                    equivalence_ml=context.get("equivalence_volume_ml"),
                )
            sections = [
                ("مشخصات آزمایش", [
                    ("اسید", context.get("acid_name")),
                    ("غلظت اسید (mol/L)", context.get("acid_concentration")),
                    ("حجم اسید (mL)", context.get("acid_volume_ml")),
                    ("باز", context.get("base_name")),
                    ("غلظت باز (mol/L)", context.get("base_concentration")),
                    ("حجم افزوده (mL)", context.get("base_volume_ml")),
                    ("شناساگر", context.get("indicator")),
                    ("دما (°C)", context.get("temperature_c")),
                ]),
                ("نتایج محاسبه‌شده توسط موتور شیمی", [
                    ("pH فعلی", f"{state.get('ph', 0):.3f}"),
                    ("نقطه هم‌ارزی (mL)", context.get("equivalence_volume_ml")),
                    ("pH هم‌ارزی", state.get("equivalence_ph")),
                    ("حجم باقی‌مانده بورت (mL)", state.get("burette_remaining_ml")),
                    ("حجم محلول در بشر (mL)", state.get("beaker_volume_ml")),
                    ("تعداد نقاط اندازه‌گیری", len(self._controller.measured_points())),
                ]),
            ]
            if self._ai_summary:
                sections.append(("تحلیل دستیار هوشمند", self._ai_summary))
            ReportGenerator().write_pdf(
                path, "گزارش آزمایش تیتراسیون — Smart Chemistry Lab",
                sections, chart_png=chart_path,
            )
        except Exception as exc:  # noqa: BLE001
            self._fail(f"ساخت گزارش PDF ناموفق بود:\n{exc}")
            return
        self._ok(f"گزارش PDF ذخیره شد:\n{path}")

    def _save_file_dialog(self, title, filter_text):
        path, _ = QFileDialog.getSaveFileName(self, title, "", filter_text)
        return path or None

    def _export_json(self):
        if not self._need_controller():
            return
        path = self._save_file_dialog("خروجی JSON آزمایش", "JSON (*.json)")
        if not path:
            return
        try:
            write_json(path, self._controller.experiment_record())
        except Exception as exc:  # noqa: BLE001
            self._fail(f"خروجی JSON ناموفق بود:\n{exc}")
            return
        self._ok(f"خروجی JSON ذخیره شد:\n{path}")

    def _export_csv(self):
        if not self._need_controller():
            return
        path = self._save_file_dialog("خروجی CSV نتایج", "CSV (*.csv)")
        if not path:
            return
        try:
            write_csv(path, self._controller.titration_points())
        except Exception as exc:  # noqa: BLE001
            self._fail(f"خروجی CSV ناموفق بود:\n{exc}")
            return
        self._ok(f"خروجی CSV ذخیره شد:\n{path}")

    def _export_excel(self):
        if not self._need_controller():
            return
        path = self._save_file_dialog("خروجی Excel نتایج", "Excel (*.xlsx)")
        if not path:
            return
        try:
            write_excel(
                path, self._controller.experiment_context(),
                self._controller.titration_points(),
            )
        except Exception as exc:  # noqa: BLE001
            self._fail(f"خروجی Excel ناموفق بود:\n{exc}")
            return
        self._ok(f"خروجی Excel ذخیره شد:\n{path}")

    def _export_chart_png(self):
        if not self._need_controller():
            return
        path = self._save_file_dialog("ذخیره نمودار تیتراسیون", "PNG (*.png)")
        if not path:
            return
        try:
            context = self._controller.experiment_context()
            render_chart_png(
                path, self._controller.titration_points(),
                equivalence_ml=context.get("equivalence_volume_ml"),
            )
        except Exception as exc:  # noqa: BLE001
            self._fail(f"ذخیره نمودار ناموفق بود:\n{exc}")
            return
        self._ok(f"نمودار ذخیره شد:\n{path}")

    def _save_project(self):
        if not self._need_controller():
            return
        path = self._save_file_dialog("ذخیره پروژه آزمایش", "پروژه آزمایش (*.json)")
        if not path:
            return
        try:
            project = {
                "context": self._controller.experiment_context(),
                "measured_points": self._controller.measured_points(),
                "titration_points": self._controller.titration_points(),
                "state": self._controller.simulation_state(),
            }
            write_project_file(path, project)
        except Exception as exc:  # noqa: BLE001
            self._fail(f"ذخیره پروژه ناموفق بود:\n{exc}")
            return
        self._ok(f"پرونده پروژه ذخیره شد:\n{path}")

    def _open_project(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "بازکردن پروژه آزمایش", "", "پروژه آزمایش (*.json);;همه فایل‌ها (*)"
        )
        if not path:
            return
        try:
            data = read_project_file(path)
        except Exception as exc:  # noqa: BLE001
            self._fail(f"بازکردن پروژه ناموفق بود:\n{exc}")
            return
        self.project_loaded.emit(data)
        self._ok(f"پروژه بارگذاری شد:\n{path}")

    def _save_to_history(self):
        if not self._need_controller():
            return
        try:
            self._controller.save_experiment()
        except Exception as exc:  # noqa: BLE001
            self._fail(f"ثبت آزمایش در تاریخچه ناموفق بود:\n{exc}")
            return
        self.refresh(self._controller)
        self._ok("آزمایش جاری در تاریخچه ثبت شد.")

    # --- history exports ---------------------------------------------------------
    def _export_history(self, kind: str):
        row = self.history_list.currentRow()
        projects = getattr(self, "_history_projects", [])
        if row < 0 or row >= len(projects):
            self._fail("ابتدا یک آزمایش را از فهرست انتخاب کنید.")
            return
        try:
            meta = json.loads(projects[row].get("meta") or "{}")
        except (TypeError, ValueError):
            meta = {}
        context = meta.get("context") or {}
        points = [(p[0], p[1]) for p in (meta.get("points") or []) if len(p) == 2]
        record = experiment_record(context, points)
        if kind == "json":
            path = self._save_file_dialog("خروجی JSON آزمایش", "JSON (*.json)")
            if not path:
                return
            try:
                write_json(path, record)
            except Exception as exc:  # noqa: BLE001
                self._fail(f"خروجی JSON ناموفق بود:\n{exc}")
                return
        else:
            path = self._save_file_dialog("خروجی CSV آزمایش", "CSV (*.csv)")
            if not path:
                return
            try:
                write_csv(path, points)
            except Exception as exc:  # noqa: BLE001
                self._fail(f"خروجی CSV ناموفق بود:\n{exc}")
                return
        self._ok(f"خروجی ذخیره شد:\n{path}")
