from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QFormLayout, QGroupBox, QHBoxLayout, QLabel, QLineEdit,
    QListWidget, QListWidgetItem, QPushButton, QSplitter, QTextEdit, QVBoxLayout, QWidget,
)

INPUT_TYPES = [
    ("خودکار", "auto"),
    ("نام ماده", "name"),
    ("CID", "cid"),
    ("فرمول مولکولی", "formula"),
    ("SMILES", "smiles"),
    ("InChI", "inchi"),
    ("InChIKey", "inchikey"),
]


def _fmt(value, digits=4):
    if value is None:
        return "—"
    if isinstance(value, float):
        return f"{value:.{digits}f}"
    return str(value)


class PubChemPanel(QWidget):
    search_requested = Signal(str, str)
    molecule_requested = Signal(object, str)
    image_requested = Signal(object, str)
    safety_requested = Signal(int)
    add_material_requested = Signal(dict)

    def __init__(self, parent=None):
        super().__init__(parent)
        title = QLabel("بانک مواد PubChem")
        title.setObjectName("panelTitle")
        subtitle = QLabel("نام، فرمول، CID یا SMILES بدهید؛ فرمول، جرم مولی، SMILES و اطلاعات ایمنی مستقیم از PubChem دریافت می‌شود.")
        subtitle.setWordWrap(True)
        self.query_edit = QLineEdit()
        self.query_edit.setPlaceholderText("مثلاً نام ماده یا CID را وارد کنید...")
        self.query_edit.returnPressed.connect(self._emit_search)
        self.type_combo = QComboBox()
        for label, value in INPUT_TYPES:
            self.type_combo.addItem(label, value)
        self.search_button = QPushButton("جستجو در PubChem", self)
        self.search_button.setObjectName("primaryButton")
        self.search_button.clicked.connect(self._emit_search)
        search_row = QHBoxLayout()
        search_row.addWidget(self.query_edit)
        search_row.addWidget(self.type_combo)
        search_row.addWidget(self.search_button)
        self.results_list = QListWidget()
        self.results_list.currentItemChanged.connect(self._on_result_changed)
        self.details_edit = QTextEdit()
        self.details_edit.setReadOnly(True)
        self.details_edit.setAlignment(Qt.AlignRight)
        self.safety_edit = QTextEdit()
        self.safety_edit.setReadOnly(True)
        self.safety_edit.setPlaceholderText("اطلاعات ایمنی پس از درخواست از PubChem PUG View اینجا نمایش داده می‌شود.")
        self.safety_edit.setMaximumHeight(132)
        self.molecule_button = QPushButton("دریافت ساختار سه‌بعدی SDF")
        self.molecule_button.clicked.connect(lambda: self._emit_identifier(self.molecule_requested))
        self.image_button = QPushButton("دریافت تصویر دوبعدی PNG")
        self.image_button.clicked.connect(lambda: self._emit_identifier(self.image_requested))
        self.safety_button = QPushButton("اطلاعات ایمنی و خطرات")
        self.safety_button.clicked.connect(self._emit_safety)
        action_row = QHBoxLayout()
        action_row.addWidget(self.molecule_button)
        action_row.addWidget(self.image_button)
        action_row.addWidget(self.safety_button)
        self.is_acid_check = QCheckBox("این ماده اسید است")
        self.is_base_check = QCheckBox("این ماده باز است")
        self.ka_edit = QLineEdit()
        self.ka_edit.setPlaceholderText("Ka (اختیاری)")
        self.kb_edit = QLineEdit()
        self.kb_edit.setPlaceholderText("Kb (اختیاری)")
        self.category_combo = QComboBox()
        self.category_combo.addItems(["acid", "base", "salt", "solvent", "indicator", "other"])
        self.add_material_button = QPushButton("افزودن ماده به آزمایشگاه", self)
        self.add_material_button.setObjectName("primaryButton")
        self.add_material_button.clicked.connect(self._emit_add_material)
        material_group = QGroupBox("ثبت ماده در آزمایشگاه")
        material_layout = QFormLayout(material_group)
        material_layout.addRow(self.is_acid_check)
        material_layout.addRow(self.is_base_check)
        material_layout.addRow("Ka", self.ka_edit)
        material_layout.addRow("Kb", self.kb_edit)
        material_layout.addRow("دسته", self.category_combo)
        material_layout.addRow(self.add_material_button)
        splitter = QSplitter()
        left = QWidget()
        left_layout = QVBoxLayout(left)
        left_layout.addWidget(QLabel("نتیجه جستجو"))
        left_layout.addWidget(self.results_list)
        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.addWidget(QLabel("مشخصات ماده"))
        right_layout.addWidget(self.details_edit)
        right_layout.addWidget(QLabel("ایمنی و خطرات (GHS)"))
        right_layout.addWidget(self.safety_edit)
        right_layout.addLayout(action_row)
        right_layout.addWidget(material_group)
        splitter.addWidget(left)
        splitter.addWidget(right)
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 2)
        splitter.setSizes([340, 640])
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)
        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addLayout(search_row)
        layout.addWidget(splitter)

    def _input_type(self):
        return str(self.type_combo.currentData() or "auto")

    def _emit_search(self):
        query = self.query_edit.text().strip()
        if query:
            self.search_requested.emit(query, self._input_type())

    def set_results(self, chemicals):
        self.results_list.clear()
        for chem in chemicals or []:
            title = chem.display_title() if hasattr(chem, "display_title") else str(chem)
            formula = getattr(chem, "molecular_formula", "") or ""
            cid = getattr(chem, "cid", None)
            suffix = " · ".join([part for part in [formula, f"CID {cid}" if cid else ""] if part])
            item = QListWidgetItem(f"{title}  ({suffix})" if suffix else title)
            item.setData(32, chem)
            self.results_list.addItem(item)
        if self.results_list.count() > 0:
            self.results_list.setCurrentRow(0)
        else:
            self.details_edit.setPlainText("ماده‌ای یافت نشد. اتصال اینترنت یا ورودی جستجو را بررسی کنید.")

    def current_chemical(self):
        item = self.results_list.currentItem()
        if item is None:
            return None
        return item.data(32)

    def _on_result_changed(self, current, previous):
        chem = current.data(32) if current is not None else None
        if chem is not None:
            self.details_edit.setPlainText(self._format_chemical(chem))
            self.query_edit.setText(str(chem.cid or chem.name or ""))
            if chem.cid:
                self.type_combo.setCurrentIndex(self.type_combo.findData("cid"))

    def _identifier_for_request(self):
        chem = self.current_chemical()
        if chem is not None:
            if chem.cid:
                return chem.cid, "cid"
            if chem.canonical_smiles:
                return chem.canonical_smiles, "smiles"
            if chem.name:
                return chem.name, "name"
        query = self.query_edit.text().strip()
        return query, self._input_type()

    def _emit_identifier(self, signal):
        identifier, input_type = self._identifier_for_request()
        if identifier:
            signal.emit(identifier, input_type)

    def _emit_safety(self):
        chem = self.current_chemical()
        if chem is not None and chem.cid:
            self.safety_requested.emit(int(chem.cid))

    def set_safety(self, safety: dict):
        if not safety or not safety.get("available"):
            self.safety_edit.setPlainText("اطلاعات ایمنی برای این ماده در PubChem یافت نشد.")
            return
        lines = []
        hazards = safety.get("hazards") or []
        ghs = safety.get("ghs") or []
        if hazards:
            lines.append("هشدارهای خطر:")
            lines.extend([f"• {item}" for item in hazards[:12]])
        if ghs:
            lines.append("")
            lines.append("طبقه‌بندی GHS:")
            lines.extend([f"• {item}" for item in ghs[:12]])
        if not lines:
            lines.append("بخش ایمنی PubChem موجود است اما متن خطر مشخصی استخراج نشد.")
        self.safety_edit.setPlainText("\n".join(lines))

    def set_error(self, message: str):
        self.details_edit.setPlainText(f"خطا در ارتباط با PubChem:\n{message}")

    @staticmethod
    def _parse_optional_float(text):
        text = (text or "").strip()
        if not text:
            return None
        return float(text)

    def _emit_add_material(self):
        chem = self.current_chemical()
        if chem is None:
            return
        try:
            ka = self._parse_optional_float(self.ka_edit.text())
            kb = self._parse_optional_float(self.kb_edit.text())
        except ValueError:
            self.details_edit.setPlainText("Ka یا Kb باید عدد باشد.")
            return
        self.add_material_requested.emit({
            "chemical": chem,
            "is_acid": self.is_acid_check.isChecked(),
            "is_base": self.is_base_check.isChecked(),
            "ka": ka,
            "kb": kb,
            "category": self.category_combo.currentText(),
        })

    def _format_chemical(self, chem) -> str:
        rows = [
            ("عنوان نمایشی", chem.display_title()),
            ("نام", chem.name),
            ("نام آیوپاک", chem.iupac_name),
            ("CID", chem.cid),
            ("فرمول مولکولی", chem.molecular_formula),
            ("جرم مولی (g/mol)", _fmt(chem.molecular_weight, 4)),
            ("جرم دقیق", _fmt(chem.exact_mass, 6)),
            ("جرم مونoisotopic", _fmt(chem.monoisotopic_mass, 6)),
            ("CAS", chem.cas_number),
            ("SMILES", chem.canonical_smiles or chem.isomeric_smiles),
            ("InChIKey", chem.inchi_key),
            ("TPSA", _fmt(chem.tpsa, 3)),
            ("پیوند هیدروژنی دهنده", chem.hbond_donor_count),
            ("پیوند هیدروژنی پذیرنده", chem.hbond_acceptor_count),
            ("بار رسمی", chem.formal_charge),
            ("اتم‌های سنگین", chem.heavy_atom_count),
            ("منبع داده", chem.source),
        ]
        lines = [f"{key}: {value}" for key, value in rows if value not in (None, "", "—")]
        if chem.synonyms:
            lines.append("")
            lines.append("هم‌معنی‌ها:")
            lines.extend([f"• {item}" for item in chem.synonyms[:15]])
        if getattr(chem, "safety", None):
            hazards = chem.safety.get("hazards") or []
            if hazards:
                lines.append("")
                lines.append("هشدارهای ایمنی:")
                lines.extend([f"• {item}" for item in hazards[:8]])
        return "\n".join(lines)

    def set_busy(self, busy: bool):
        self.search_button.setEnabled(not busy)
        self.molecule_button.setEnabled(not busy)
        self.image_button.setEnabled(not busy)
        self.safety_button.setEnabled(not busy)
