import json

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFileDialog, QHBoxLayout, QHeaderView, QLabel, QMessageBox, QPushButton,
    QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from app.services.export_service import experiment_record, write_csv, write_json


def _project_context(project):
    try:
        meta = json.loads((project or {}).get("meta") or "{}")
    except (TypeError, ValueError):
        meta = {}
    return meta.get("context") or {}, meta.get("points") or []


class HistoryPanel(QWidget):
    reopen_requested = Signal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._controller = None
        self._projects = []
        title = QLabel("تاریخچه آزمایش‌ها")
        title.setObjectName("panelTitle")
        subtitle = QLabel("آزمایش‌های ثبت‌شده در پایگاه داده محلی — بازگشایی، مقایسه و خروجی از هر آزمایش")
        subtitle.setObjectName("hintLabel")
        subtitle.setWordWrap(True)

        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(
            ["نام آزمایش", "تاریخ ثبت", "اسید ← باز", "نقطه هم‌ارزی (mL)", "pH ثبت‌شده"]
        )
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setSelectionMode(QTableWidget.ExtendedSelection)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.doubleClicked.connect(lambda _: self._emit_reopen())

        self.refresh_button = QPushButton("بازخوانی تاریخچه")
        self.refresh_button.clicked.connect(lambda: self.refresh(self._controller))
        self.reopen_button = QPushButton("بازگشایی در آزمایشگاه", self)
        self.reopen_button.setObjectName("primaryButton")
        self.reopen_button.clicked.connect(self._emit_reopen)
        self.compare_button = QPushButton("مقایسه دو آزمایش انتخاب‌شده")
        self.compare_button.clicked.connect(self._compare_selected)
        self.export_json_button = QPushButton("خروجی JSON آزمایش انتخاب‌شده")
        self.export_json_button.clicked.connect(lambda: self._export_selected("json"))
        self.export_csv_button = QPushButton("خروجی CSV آزمایش انتخاب‌شده")
        self.export_csv_button.clicked.connect(lambda: self._export_selected("csv"))
        self.delete_button = QPushButton("حذف آزمایش انتخاب‌شده")
        self.delete_button.setObjectName("dangerButton")
        self.delete_button.clicked.connect(self._delete_selected)

        buttons = QHBoxLayout()
        for widget in (self.refresh_button, self.reopen_button, self.compare_button,
                       self.export_json_button, self.export_csv_button, self.delete_button):
            buttons.addWidget(widget)
        buttons.addStretch()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)
        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addWidget(self.table, stretch=1)
        layout.addLayout(buttons)

    def refresh(self, controller=None):
        if controller is not None:
            self._controller = controller
        if self._controller is None:
            return
        try:
            self._projects = self._controller.list_experiments()
        except Exception:
            self._projects = []
        self.table.setRowCount(len(self._projects))
        for row, project in enumerate(self._projects):
            context, points = _project_context(project)
            eq = context.get("equivalence_volume_ml")
            measured = context.get("measured_ph")
            values = [
                project.get("name") or "آزمایش",
                (project.get("created_at") or "")[:19],
                f"{context.get('acid_name') or '—'} ← {context.get('base_name') or '—'}",
                f"{float(eq):.2f}" if isinstance(eq, (int, float)) else "—",
                f"{float(measured):.3f}" if isinstance(measured, (int, float)) else (
                    f"{float(points[-1][1]):.3f}" if points else "—"
                ),
            ]
            for col, value in enumerate(values):
                self.table.setItem(row, col, QTableWidgetItem(str(value)))

    def _selected_rows(self):
        return sorted({index.row() for index in self.table.selectedIndexes()})

    def _selected_project(self):
        rows = self._selected_rows()
        if rows and 0 <= rows[0] < len(self._projects):
            return self._projects[rows[0]]
        return None

    def _emit_reopen(self):
        project = self._selected_project()
        if project is not None and project.get("id") is not None:
            self.reopen_requested.emit(int(project["id"]))

    def _compare_selected(self):
        rows = self._selected_rows()
        if len(rows) != 2:
            QMessageBox.information(
                self, "مقایسه آزمایش‌ها",
                "برای مقایسه، دقیقاً دو آزمایش را انتخاب کنید (Ctrl+کلیک).",
            )
            return
        lines = ["مقایسه دو آزمایش ثبت‌شده:", ""]
        fields = [
            ("اسید", "acid_name"), ("غلظت اسید (mol/L)", "acid_concentration"),
            ("حجم اسید (mL)", "acid_volume_ml"), ("باز", "base_name"),
            ("غلظت باز (mol/L)", "base_concentration"),
            ("نقطه هم‌ارزی (mL)", "equivalence_volume_ml"),
            ("pH ثبت‌شده", "measured_ph"), ("شناساگر", "indicator"),
            ("دما (°C)", "temperature_c"),
        ]
        contexts = []
        for row in rows:
            context, points = _project_context(self._projects[row])
            contexts.append((self._projects[row].get("name") or "آزمایش", context, points))
        for label, key in fields:
            lines.append(
                f"{label}: «{contexts[0][1].get(key)}» در برابر «{contexts[1][1].get(key)}»"
            )
        lines.append(f"نقاط اندازه‌گیری: آزمایش اول {len(contexts[0][2])} نقطه، آزمایش دوم {len(contexts[1][2])} نقطه")
        QMessageBox.information(self, "مقایسه آزمایش‌ها", "\n".join(lines))

    def _export_selected(self, kind: str):
        project = self._selected_project()
        if project is None:
            QMessageBox.information(self, "خروجی", "ابتدا یک آزمایش را از جدول انتخاب کنید.")
            return
        context, points = _project_context(project)
        record = experiment_record(context, [(p[0], p[1]) for p in points if len(p) == 2])
        if kind == "json":
            path, _ = QFileDialog.getSaveFileName(self, "خروجی JSON آزمایش", "", "JSON (*.json)")
            if not path:
                return
            try:
                write_json(path, record)
            except Exception as exc:  # noqa: BLE001
                QMessageBox.warning(self, "خطا", f"خروجی JSON ناموفق بود:\n{exc}")
                return
        else:
            path, _ = QFileDialog.getSaveFileName(self, "خروجی CSV آزمایش", "", "CSV (*.csv)")
            if not path:
                return
            try:
                write_csv(path, record["titration_points"] and [
                    (p["volume_ml"], p["ph"]) for p in record["titration_points"]
                ] or [])
            except Exception as exc:  # noqa: BLE001
                QMessageBox.warning(self, "خطا", f"خروجی CSV ناموفق بود:\n{exc}")
                return
        QMessageBox.information(self, "خروجی", f"فایل ذخیره شد:\n{path}")

    def _delete_selected(self):
        project = self._selected_project()
        if project is None or self._controller is None:
            QMessageBox.information(self, "حذف آزمایش", "ابتدا یک آزمایش را انتخاب کنید.")
            return
        answer = QMessageBox.question(
            self, "حذف آزمایش",
            f"آزمایش «{project.get('name')}» و اندازه‌گیری‌هایش حذف شود؟",
            QMessageBox.Yes | QMessageBox.No,
        )
        if answer != QMessageBox.Yes:
            return
        try:
            self._controller.delete_experiment(int(project["id"]))
        except Exception as exc:  # noqa: BLE001
            QMessageBox.warning(self, "خطا", f"حذف آزمایش ناموفق بود:\n{exc}")
            return
        self.refresh(self._controller)
