from PySide6.QtCore import Signal
from PySide6.QtWidgets import QHBoxLayout, QHeaderView, QLabel, QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget


class MaterialsPanel(QWidget):
    material_selected = Signal(object)
    refresh_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.materials = []
        title = QLabel("مواد ذخیره‌شده در آزمایشگاه")
        title.setObjectName("panelTitle")
        self.table = QTableWidget(0, 7)
        self.table.setHorizontalHeaderLabels(["نام", "فرمول", "جرم مولی", "Ka", "Kb", "نقش", "منبع"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.doubleClicked.connect(self._emit_selected)
        self.load_button = QPushButton("بارگذاری در آزمایشگاه", self)
        self.load_button.setObjectName("primaryButton")
        self.load_button.clicked.connect(self._emit_selected)
        self.refresh_button = QPushButton("بازخوانی فهرست", self)
        self.refresh_button.clicked.connect(self.refresh_requested.emit)
        buttons = QHBoxLayout()
        buttons.addWidget(self.load_button)
        buttons.addWidget(self.refresh_button)
        buttons.addStretch()
        layout = QVBoxLayout(self)
        layout.addWidget(title)
        layout.addWidget(self.table)
        layout.addLayout(buttons)

    def set_materials(self, materials):
        self.materials = list(materials or [])
        self.table.setRowCount(len(self.materials))
        for row, material in enumerate(self.materials):
            role = "اسید" if material.is_acid else ("باز" if material.is_base else material.category)
            values = [
                material.name or "",
                material.formula or "",
                f"{material.molar_mass:.2f}" if material.molar_mass is not None else "",
                self._fmt_float(material.ka),
                self._fmt_float(material.kb),
                role,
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
        if 0 <= row < len(self.materials):
            return self.materials[row]
        return None

    def _emit_selected(self):
        material = self.current_material()
        if material is not None:
            self.material_selected.emit(material)
