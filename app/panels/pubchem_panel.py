import json

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QFormLayout, QGroupBox, QHBoxLayout, QLabel, QLineEdit,
    QListWidget, QListWidgetItem, QPushButton, QSplitter, QTabWidget, QTextEdit,
    QVBoxLayout, QWidget,
)

from app.services.export_service import chemical_record

MISSING = "داده موجود نیست"

INPUT_TYPES = [
    ("خودکار", "auto"),
    ("نام ماده", "name"),
    ("CID", "cid"),
    ("فرمول مولکولی", "formula"),
    ("شماره CAS", "cas"),
    ("SMILES", "smiles"),
    ("InChI", "inchi"),
    ("InChIKey", "inchikey"),
]

TAB_TITLES = [
    "اطلاعات عمومی",
    "خواص فیزیکی و شیمیایی",
    "ساختار",
    "ایمنی",
    "هم‌معنی‌ها",
    "منابع",
    "JSON خام",
]


def _fmt(value, digits=4):
    if value is None or value == "":
        return MISSING
    if isinstance(value, float):
        return f"{value:.{digits}f}"
    return str(value)


def _text_edit():
    edit = QTextEdit()
    edit.setReadOnly(True)
    edit.setAlignment(Qt.AlignRight)
    return edit


class PubChemPanel(QWidget):
    search_requested = Signal(str, str)
    molecule_requested = Signal(object, str)
    image_requested = Signal(object, str)
    safety_requested = Signal(int)
    add_material_requested = Signal(dict)
    add_to_lab_requested = Signal(dict)

    def __init__(self, parent=None):
        super().__init__(parent)
        title = QLabel("بانک مواد PubChem")
        title.setObjectName("panelTitle")
        subtitle = QLabel("نام، فرمول، CID، شماره CAS یا SMILES بدهید؛ فرمول، جرم مولی، SMILES/InChI، هم‌معنی‌ها و اطلاعات ایمنی مستقیم از PubChem دریافت می‌شود. داده ناموجود با «داده موجود نیست» نشان داده می‌شود.")
        subtitle.setWordWrap(True)
        self.query_edit = QLineEdit()
        self.query_edit.setPlaceholderText("مثلاً نام ماده، فرمول، CAS یا CID را وارد کنید...")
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

        # Categorized details tabs (7): general / properties / structure /
        # safety / synonyms / sources / raw JSON.
        self.detail_tabs = QTabWidget()
        self.tab_edits = {}
        for tab_title in TAB_TITLES:
            edit = _text_edit()
            edit.setPlaceholderText(tab_title)
            edit.setPlainText(MISSING)
            self.detail_tabs.addTab(edit, tab_title)
            self.tab_edits[tab_title] = edit
        # Backwards-compatible aliases used by older code/tests.
        self.details_edit = self.tab_edits["اطلاعات عمومی"]
        self.safety_edit = self.tab_edits["ایمنی"]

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
        self.add_material_button = QPushButton("ذخیره ماده", self)
        self.add_material_button.setObjectName("primaryButton")
        self.add_material_button.clicked.connect(self._emit_add_material)
        self.add_to_lab_button = QPushButton("افزودن به آزمایشگاه", self)
        self.add_to_lab_button.clicked.connect(self._emit_add_to_lab)
        material_buttons = QHBoxLayout()
        material_buttons.addWidget(self.add_material_button)
        material_buttons.addWidget(self.add_to_lab_button)
        material_group = QGroupBox("ثبت ماده در آزمایشگاه")
        material_layout = QFormLayout(material_group)
        material_layout.addRow(self.is_acid_check)
        material_layout.addRow(self.is_base_check)
        material_layout.addRow("Ka", self.ka_edit)
        material_layout.addRow("Kb", self.kb_edit)
        material_layout.addRow("دسته", self.category_combo)
        material_layout.addRow(material_buttons)

        splitter = QSplitter()
        left = QWidget()
        left_layout = QVBoxLayout(left)
        left_layout.addWidget(QLabel("نتیجه جستجو"))
        left_layout.addWidget(self.results_list)
        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.addWidget(QLabel("مشخصات ماده"))
        right_layout.addWidget(self.detail_tabs, stretch=1)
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

    # --- search -------------------------------------------------------------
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
            self._set_all_tabs("ماده‌ای یافت نشد. اتصال اینترنت یا ورودی جستجو را بررسی کنید.")

    def current_chemical(self):
        item = self.results_list.currentItem()
        if item is None:
            return None
        return item.data(32)

    def _on_result_changed(self, current, previous):
        chem = current.data(32) if current is not None else None
        if chem is not None:
            self._fill_tabs(chem)
            if chem.cid:
                self.query_edit.setText(str(chem.cid))
                self.type_combo.setCurrentIndex(self.type_combo.findData("cid"))

    def _set_all_tabs(self, text: str):
        for edit in self.tab_edits.values():
            edit.setPlainText(text)

    def _fill_tabs(self, chem):
        record = chemical_record(chem)
        general = [
            ("عنوان نمایشی", chem.display_title() if hasattr(chem, "display_title") else chem.name),
            ("نام", chem.name),
            ("نام آیوپاک", chem.iupac_name),
            ("شناسه در PubChem (CID)", chem.cid),
            ("فرمول مولکولی", chem.molecular_formula),
            ("جرم مولی (g/mol)", _fmt(chem.molecular_weight, 4)),
            ("شماره CAS", chem.cas_number),
            ("منبع داده", chem.source),
            ("اعتماد داده", getattr(chem, "confidence", None)),
        ]
        self.tab_edits["اطلاعات عمومی"].setPlainText(
            "\n".join(f"{k}: {v if v not in (None, '') else MISSING}" for k, v in general)
        )
        props = [
            ("جرم دقیق", _fmt(chem.exact_mass, 6)),
            ("جرم مونoisotopic", _fmt(chem.monoisotopic_mass, 6)),
            ("مساحت قطبی سطحی (TPSA)", _fmt(chem.tpsa, 3)),
            ("پیچیدگی", _fmt(getattr(chem, "complexity", None), 3)),
            ("بار رسمی", _fmt(chem.formal_charge, 0)),
            ("دهنده پیوند هیدروژنی", _fmt(chem.hbond_donor_count, 0)),
            ("پذیرنده پیوند هیدروژنی", _fmt(chem.hbond_acceptor_count, 0)),
            ("اتم‌های سنگین", _fmt(chem.heavy_atom_count, 0)),
        ]
        self.tab_edits["خواص فیزیکی و شیمیایی"].setPlainText(
            "\n".join(f"{k}: {v}" for k, v in props)
        )
        structure = [
            ("SMILES کانونی", chem.canonical_smiles or chem.isomeric_smiles),
            ("SMILES ایزومری", chem.isomeric_smiles),
            ("InChI", chem.inchi),
            ("InChIKey", chem.inchi_key),
        ]
        self.tab_edits["ساختار"].setPlainText(
            "\n".join(f"{k}: {v or MISSING}" for k, v in structure)
        )
        # Safety tab: filled from chem.safety when present, else placeholder.
        if getattr(chem, "safety", None):
            self.set_safety(chem.safety)
        else:
            self.tab_edits["ایمنی"].setPlainText(MISSING)
        synonyms = getattr(chem, "synonyms", None) or []
        if synonyms:
            self.tab_edits["هم‌معنی‌ها"].setPlainText(
                "\n".join(f"• {item}" for item in synonyms[:50])
            )
        else:
            self.tab_edits["هم‌معنی‌ها"].setPlainText(MISSING)
        sources = [f"منبع: {chem.source or 'PubChem'}"]
        if chem.cid:
            sources.append(f"رکورد PubChem: https://pubchem.ncbi.nlm.nih.gov/compound/{chem.cid}")
            sources.append(
                f"PUG REST: https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/cid/{chem.cid}/JSON"
            )
        self.tab_edits["منابع"].setPlainText("\n".join(sources))
        self.tab_edits["JSON خام"].setPlainText(
            json.dumps(record, ensure_ascii=False, indent=2)
        )

    # --- identifier actions ---------------------------------------------------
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
        edit = self.tab_edits["ایمنی"]
        if not safety or not safety.get("available"):
            edit.setPlainText(MISSING)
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
        edit.setPlainText("\n".join(lines))

    def set_error(self, message: str):
        self._set_all_tabs(f"خطا در ارتباط با PubChem:\n{message}")

    # --- add material ---------------------------------------------------------
    @staticmethod
    def _parse_optional_float(text):
        text = (text or "").strip()
        if not text:
            return None
        return float(text)

    def _material_payload(self):
        chem = self.current_chemical()
        if chem is None:
            return None
        try:
            ka = self._parse_optional_float(self.ka_edit.text())
            kb = self._parse_optional_float(self.kb_edit.text())
        except ValueError:
            self.tab_edits["اطلاعات عمومی"].setPlainText("Ka یا Kb باید عدد باشد.")
            return None
        return {
            "chemical": chem,
            "is_acid": self.is_acid_check.isChecked(),
            "is_base": self.is_base_check.isChecked(),
            "ka": ka,
            "kb": kb,
            "category": self.category_combo.currentText(),
        }

    def _emit_add_material(self):
        payload = self._material_payload()
        if payload is not None:
            self.add_material_requested.emit(payload)

    def _emit_add_to_lab(self):
        payload = self._material_payload()
        if payload is not None:
            self.add_to_lab_requested.emit(payload)

    def _format_chemical(self, chem) -> str:
        return self.tab_edits["اطلاعات عمومی"].toPlainText() or "\n".join([
            f"عنوان نمایشی: {chem.display_title()}",
            f"CID: {chem.cid or MISSING}",
            f"فرمول مولکولی: {chem.molecular_formula or MISSING}",
        ])

    def set_busy(self, busy: bool):
        self.search_button.setEnabled(not busy)
        self.molecule_button.setEnabled(not busy)
        self.image_button.setEnabled(not busy)
        self.safety_button.setEnabled(not busy)
        self.add_material_button.setEnabled(not busy)
        self.add_to_lab_button.setEnabled(not busy)
