from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFileDialog, QFormLayout,
    QHeaderView, QHBoxLayout, QLabel, QLineEdit, QMessageBox, QPushButton,
    QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

CATEGORIES = ["همه دسته‌ها", "acid", "base", "salt", "solvent", "indicator", "other"]


class _MaterialEditDialog(QDialog):
    def __init__(self, material, parent=None):
        super().__init__(parent)
        self.setWindowTitle("ویرایش ماده")
        self.name_edit = QLineEdit(material.name or "")
        self.formula_edit = QLineEdit(material.formula or "")
        self.smiles_edit = QLineEdit(material.smiles or "")
        self.mass_edit = QLineEdit("" if material.molar_mass is None else f"{material.molar_mass:.6g}")
        self.ka_edit = QLineEdit("" if material.ka is None else f"{material.ka:.6g}")
        self.kb_edit = QLineEdit("" if material.kb is None else f"{material.kb:.6g}")
        self.hazard_edit = QLineEdit(material.hazard or "")
        self.category_combo = QComboBox()
        self.category_combo.addItems(["acid", "base", "salt", "solvent", "indicator", "other"])
        idx = self.category_combo.findText(material.category or "other")
        self.category_combo.setCurrentIndex(max(0, idx))
        self.is_acid_check = QCheckBox("اسید")
        self.is_acid_check.setChecked(bool(material.is_acid))
        self.is_base_check = QCheckBox("باز")
        self.is_base_check.setChecked(bool(material.is_base))

        form = QFormLayout(self)
        form.addRow("نام", self.name_edit)
        form.addRow("فرمول", self.formula_edit)
        form.addRow("SMILES", self.smiles_edit)
        form.addRow("جرم مولی (g/mol)", self.mass_edit)
        form.addRow("Ka", self.ka_edit)
        form.addRow("Kb", self.kb_edit)
        form.addRow("دسته", self.category_combo)
        form.addRow("", self.is_acid_check)
        form.addRow("", self.is_base_check)
        form.addRow("خطر / هشدار", self.hazard_edit)

        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        form.addRow(buttons)

    @staticmethod
    def _parse_float(text):
        text = (text or "").strip()
        return None if not text else float(text)

    def fields(self):
        return {
            "name": self.name_edit.text().strip(),
            "formula": self.formula_edit.text().strip() or None,
            "smiles": self.smiles_edit.text().strip() or None,
            "molar_mass": self._parse_float(self.mass_edit.text()),
            "ka": self._parse_float(self.ka_edit.text()),
            "kb": self._parse_float(self.kb_edit.text()),
            "category": self.category_combo.currentText(),
            "is_acid": self.is_acid_check.isChecked(),
            "is_base": self.is_base_check.isChecked(),
            "hazard": self.hazard_edit.text().strip(),
        }


class MaterialsPanel(QWidget):
    material_selected = Signal(object)
    refresh_requested = Signal()
    edit_requested = Signal(int, dict)
    delete_requested = Signal(int)
    import_requested = Signal(str)
    export_requested = Signal(str, object)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.materials = []
        self._displayed = []
        title = QLabel("مواد ذخیره‌شده در آزمایشگاه")
        title.setObjectName("panelTitle")
        self.count_label = QLabel("۰ ماده")
        self.count_label.setObjectName("hintLabel")

        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("جستجو در نام یا فرمول ماده...")
        self.search_edit.textChanged.connect(lambda _: self._apply_filter())
        self.category_combo = QComboBox()
        self.category_combo.addItems(CATEGORIES)
        self.category_combo.currentIndexChanged.connect(lambda _: self._apply_filter())
        filter_row = QHBoxLayout()
        filter_row.addWidget(self.search_edit, stretch=1)
        filter_row.addWidget(self.category_combo)

        self.table = QTableWidget(0, 7)
        self.table.setHorizontalHeaderLabels(["نام", "فرمول", "جرم مولی", "Ka", "Kb", "نقش", "منبع"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.doubleClicked.connect(self._emit_selected)

        self.load_button = QPushButton("بارگذاری در آزمایشگاه", self)
        self.load_button.setObjectName("primaryButton")
        self.load_button.clicked.connect(self._emit_selected)
        self.edit_button = QPushButton("ویرایش ماده")
        self.edit_button.clicked.connect(self._edit_current)
        self.delete_button = QPushButton("حذف ماده")
        self.delete_button.setObjectName("dangerButton")
        self.delete_button.clicked.connect(self._delete_current)
        self.refresh_button = QPushButton("بازخوانی فهرست", self)
        self.refresh_button.clicked.connect(self.refresh_requested.emit)
        self.import_button = QPushButton("ورود مواد (JSON/CSV)")
        self.import_button.clicked.connect(self._pick_import)
        self.export_button = QPushButton("خروج مواد (JSON/CSV/Excel)")
        self.export_button.clicked.connect(self._pick_export)

        buttons = QHBoxLayout()
        for widget in (self.load_button, self.edit_button, self.delete_button,
                       self.refresh_button, self.import_button, self.export_button):
            buttons.addWidget(widget)
        buttons.addStretch()
        header = QHBoxLayout()
        header.addWidget(title)
        header.addStretch()
        header.addWidget(self.count_label)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)
        layout.addLayout(header)
        layout.addLayout(filter_row)
        layout.addWidget(self.table, stretch=1)
        layout.addLayout(buttons)

    # --- data -----------------------------------------------------------------
    def set_materials(self, materials):
        self.materials = list(materials or [])
        self._apply_filter()

    def _role(self, material):
        if material.is_acid:
            return "اسید"
        if material.is_base:
            return "باز"
        return material.category or ""

    def _matches(self, material):
        query = self.search_edit.text().strip().lower()
        if query:
            haystack = f"{material.name or ''} {material.formula or ''} {material.smiles or ''}".lower()
            if query not in haystack:
                return False
        category = self.category_combo.currentText()
        if category != "همه دسته‌ها":
            if (material.category or "") != category and not (
                category == "acid" and material.is_acid
            ) and not (category == "base" and material.is_base):
                return False
        return True

    def _apply_filter(self):
        self._displayed = [m for m in self.materials if self._matches(m)]
        self.count_label.setText(f"{len(self._displayed)} ماده از {len(self.materials)} ماده ثبت‌شده")
        if not self._displayed:
            self.table.setRowCount(1)
            self.table.setSpan(0, 0, 1, 7)
            message = (
                "ماده‌ای با این جستجو یافت نشد."
                if self.materials
                else "هنوز ماده‌ای ثبت نشده است — از بانک مواد PubChem ماده‌ای بگیرید و آن را به آزمایشگاه بیفزایید."
            )
            empty = QTableWidgetItem(message)
            empty.setTextAlignment(Qt.AlignCenter)
            self.table.setItem(0, 0, empty)
            return
        self.table.setRowCount(len(self._displayed))
        for row, material in enumerate(self._displayed):
            values = [
                material.name or "",
                material.formula or "",
                f"{material.molar_mass:.2f}" if material.molar_mass is not None else "",
                self._fmt_float(material.ka),
                self._fmt_float(material.kb),
                self._role(material),
                material.source or "",
            ]
            for col, value in enumerate(values):
                self.table.setItem(row, col, QTableWidgetItem(str(value)))

    @staticmethod
    def _fmt_float(value):
        if value is None:
            return ""
        return f"{float(value):.6g}"

    def current_material(self):
        row = self.table.currentRow()
        if 0 <= row < len(self._displayed):
            return self._displayed[row]
        return None

    def displayed_materials(self):
        return list(self._displayed)

    # --- actions --------------------------------------------------------------
    def _emit_selected(self):
        material = self.current_material()
        if material is not None:
            self.material_selected.emit(material)

    def _edit_current(self):
        material = self.current_material()
        if material is None:
            QMessageBox.information(self, "ویرایش ماده", "ابتدا یک ماده را از جدول انتخاب کنید.")
            return
        dialog = _MaterialEditDialog(material, self)
        if dialog.exec() != QDialog.Accepted:
            return
        try:
            fields = dialog.fields()
        except ValueError:
            QMessageBox.warning(self, "خطا", "مقادیر عددی (جرم مولی، Ka، Kb) باید عدد معتبر باشند.")
            return
        if material.id is not None:
            self.edit_requested.emit(int(material.id), fields)

    def _delete_current(self):
        material = self.current_material()
        if material is None:
            QMessageBox.information(self, "حذف ماده", "ابتدا یک ماده را از جدول انتخاب کنید.")
            return
        answer = QMessageBox.question(
            self, "حذف ماده",
            f"ماده «{material.name}» حذف شود؟ این کار قابل بازگشت نیست.",
            QMessageBox.Yes | QMessageBox.No,
        )
        if answer == QMessageBox.Yes and material.id is not None:
            self.delete_requested.emit(int(material.id))

    def _pick_import(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "ورود مواد", "", "JSON (*.json);;CSV (*.csv);;همه فایل‌ها (*)"
        )
        if path:
            self.import_requested.emit(path)

    def _pick_export(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "خروج مواد", "", "JSON (*.json);;CSV (*.csv);;Excel (*.xlsx)"
        )
        if path:
            self.export_requested.emit(path, self.displayed_materials())
