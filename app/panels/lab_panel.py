from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDoubleSpinBox, QFormLayout, QGroupBox, QHBoxLayout, QLabel,
    QLineEdit, QPushButton, QScrollArea, QSpinBox, QSplitter, QVBoxLayout, QWidget,
)

from app.widgets.chart_widget import ChartWidget
from app.widgets.lab_scene_widget import LabSceneWidget
from modules.virtual_lab.simulation import AcidSpec, BaseSpec


def _spin(parent, minimum, maximum, value, decimals=2, step=0.5, suffix=""):
    box = QDoubleSpinBox(parent)
    box.setRange(minimum, maximum)
    box.setDecimals(decimals)
    box.setSingleStep(step)
    box.setValue(value)
    if suffix:
        box.setSuffix(suffix)
    return box


def _int_spin(parent, minimum, maximum, value, suffix=""):
    box = QSpinBox(parent)
    box.setRange(minimum, maximum)
    box.setValue(value)
    if suffix:
        box.setSuffix(suffix)
    return box


def _parse_float(text, field_name):
    value = (text or "").strip()
    if not value:
        raise ValueError(f"{field_name} وارد نشده است")
    try:
        return float(value)
    except ValueError as exc:
        raise ValueError(f"{field_name} باید عدد باشد") from exc


class LabPanel(QWidget):
    reset_requested = Signal()
    add_base_requested = Signal(float)
    drop_requested = Signal(int, float)
    equivalence_requested = Signal()
    fill_burette_requested = Signal()
    curve_requested = Signal()
    equipment_changed = Signal(dict)
    scene_drop_requested = Signal(int, float)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._acid_materials = []
        self._base_materials = []
        self._building = False
        title = QLabel("آزمایشگاه مجازی تیتراسیون")
        title.setObjectName("panelTitle")

        acid_group = QGroupBox("محلول اسید داخل بشر")
        acid_layout = QFormLayout(acid_group)
        self.acid_material_combo = QComboBox()
        self.acid_material_combo.addItem("ورود دستی", None)
        self.acid_material_combo.currentIndexChanged.connect(lambda _: self._load_combo_material("acid"))
        self.acid_name_edit = QLineEdit()
        self.acid_name_edit.setPlaceholderText("نام اسید؛ از PubChem هم می‌توانید بگیرید")
        self.acid_kind_combo = QComboBox()
        self.acid_kind_combo.addItem("اسید قوی", "strong")
        self.acid_kind_combo.addItem("اسید ضعیف", "weak")
        self.acid_kind_combo.addItem("اسید چندپروتونه", "polyprotic")
        self.acid_conc_spin = _spin(self, 0.0, 10.0, 0.1, decimals=6, step=0.01)
        self.acid_volume_spin = _spin(self, 0.0, 1000.0, 25.0, decimals=2, step=1.0, suffix=" mL")
        self.protons_spin = _int_spin(self, 1, 4, 1)
        self.ka1_edit = QLineEdit()
        self.ka1_edit.setPlaceholderText("Ka1 مثل 1.8e-5")
        self.ka2_edit = QLineEdit()
        self.ka2_edit.setPlaceholderText("Ka2 برای اسید چندپروتونه (اختیاری)")
        acid_layout.addRow("ماده ذخیره‌شده", self.acid_material_combo)
        acid_layout.addRow("نام اسید", self.acid_name_edit)
        acid_layout.addRow("نوع اسید", self.acid_kind_combo)
        acid_layout.addRow("غلظت (mol/L)", self.acid_conc_spin)
        acid_layout.addRow("حجم اولیه (mL)", self.acid_volume_spin)
        acid_layout.addRow("تعداد پروتون", self.protons_spin)
        acid_layout.addRow("Ka1", self.ka1_edit)
        acid_layout.addRow("Ka2", self.ka2_edit)

        base_group = QGroupBox("محلول داخل بورت")
        base_layout = QFormLayout(base_group)
        self.base_material_combo = QComboBox()
        self.base_material_combo.addItem("ورود دستی", None)
        self.base_material_combo.currentIndexChanged.connect(lambda _: self._load_combo_material("base"))
        self.base_name_edit = QLineEdit()
        self.base_name_edit.setPlaceholderText("نام باز؛ از PubChem هم می‌توانید بگیرید")
        self.base_kind_combo = QComboBox()
        self.base_kind_combo.addItem("باز قوی", "strong")
        self.base_kind_combo.addItem("باز ضعیف", "weak")
        self.base_conc_spin = _spin(self, 0.0, 10.0, 0.1, decimals=6, step=0.01)
        self.hydroxide_spin = _int_spin(self, 1, 3, 1)
        self.kb_edit = QLineEdit()
        self.kb_edit.setPlaceholderText("Kb مثل 1.8e-5")
        base_layout.addRow("ماده ذخیره‌شده", self.base_material_combo)
        base_layout.addRow("نام باز", self.base_name_edit)
        base_layout.addRow("نوع باز", self.base_kind_combo)
        base_layout.addRow("غلظت (mol/L)", self.base_conc_spin)
        base_layout.addRow("OH⁻ در هر واحد", self.hydroxide_spin)
        base_layout.addRow("Kb", self.kb_edit)

        add_group = QGroupBox("افزودن محلول از بورت")
        add_layout = QFormLayout(add_group)
        self.drop_spin = _spin(self, 0.01, 5.0, 0.05, decimals=2, step=0.05, suffix=" mL")
        self.step_spin = _spin(self, 0.1, 100.0, 1.0, decimals=2, step=0.5, suffix=" mL")
        self.reset_button = QPushButton("شروع آزمایش جدید", self)
        self.reset_button.setObjectName("primaryButton")
        self.reset_button.clicked.connect(self.reset_requested.emit)
        self.drop_button = QPushButton("افزودن یک قطره")
        self.drop_button.clicked.connect(lambda: self.drop_requested.emit(1, float(self.drop_spin.value())))
        self.step_button = QPushButton("افزودن حجمی")
        self.step_button.clicked.connect(lambda: self.add_base_requested.emit(float(self.step_spin.value())))
        self.equivalence_button = QPushButton("افزودن تا نقطه هم‌ارزی")
        self.equivalence_button.clicked.connect(self.equivalence_requested.emit)
        self.fill_button = QPushButton("پر کردن بورت")
        self.fill_button.clicked.connect(self.fill_burette_requested.emit)
        self.curve_button = QPushButton("بازترسیم منحنی کامل")
        self.curve_button.clicked.connect(self.curve_requested.emit)
        add_layout.addRow("حجم هر قطره", self.drop_spin)
        add_layout.addRow("حجم افزودن سریع", self.step_spin)
        add_layout.addRow(self.reset_button)
        add_layout.addRow(self.drop_button)
        add_layout.addRow(self.step_button)
        add_layout.addRow(self.equivalence_button)
        add_layout.addRow(self.fill_button)
        add_layout.addRow(self.curve_button)

        equip_group = QGroupBox("شناساگر و تجهیزات")
        equip_layout = QFormLayout(equip_group)
        self.indicator_combo = QComboBox()
        self.indicator_combo.addItem("شناساگر جهانی", "universal")
        self.indicator_combo.addItem("فنل‌فتالئین", "phenolphthalein")
        self.indicator_combo.addItem("متیل اورانژ", "methyl_orange")
        self.indicator_combo.addItem("برموتیمول آبی", "bromothymol_blue")
        self.indicator_combo.addItem("تورنسل", "litmus")
        self.indicator_combo.addItem("بدون شناساگر", "none")
        self.indicator_combo.currentIndexChanged.connect(lambda _: self._emit_equipment())
        self.temperature_spin = _spin(self, 0.0, 100.0, 25.0, decimals=1, step=1.0, suffix=" °C")
        self.temperature_spin.valueChanged.connect(lambda _: self._emit_equipment())
        self.stirrer_check = QCheckBox("همزن مغناطیسی روشن")
        self.stirrer_check.toggled.connect(lambda _: self._emit_equipment())
        self.rpm_spin = _int_spin(self, 0, 2000, 350, suffix=" rpm")
        self.rpm_spin.valueChanged.connect(lambda _: self._emit_equipment())
        self.hotplate_check = QCheckBox("هیتر روشن")
        self.hotplate_check.toggled.connect(lambda _: self._emit_equipment())
        self.hotplate_temp_spin = _spin(self, 0.0, 100.0, 25.0, decimals=1, step=1.0, suffix=" °C")
        self.hotplate_temp_spin.valueChanged.connect(lambda _: self._emit_equipment())
        equip_layout.addRow("شناساگر", self.indicator_combo)
        equip_layout.addRow("دمای محلول (°C)", self.temperature_spin)
        equip_layout.addRow(self.stirrer_check)
        equip_layout.addRow("سرعت همزن", self.rpm_spin)
        equip_layout.addRow(self.hotplate_check)
        equip_layout.addRow("دمای هیتر (°C)", self.hotplate_temp_spin)

        controls = QWidget()
        controls_layout = QVBoxLayout(controls)
        controls_layout.addWidget(acid_group)
        controls_layout.addWidget(base_group)
        controls_layout.addWidget(add_group)
        controls_layout.addWidget(equip_group)
        controls_layout.addStretch()
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(controls)
        scroll.setMinimumWidth(340)

        self.ph_label = QLabel("pH 7.00")
        self.ph_label.setObjectName("phValue")
        self.added_label = QLabel("حجم افزوده‌شده: 0.00 mL")
        self.equivalence_label = QLabel("نقطه هم‌ارزی: —")
        self.equivalence_ph_label = QLabel("pH هم‌ارزی: —")
        self.burette_label = QLabel("بورت باقی‌مانده: 50.0 mL")
        self.beaker_label = QLabel("حجم داخل بشر: 25.0 mL")
        self.status_label = QLabel("آماده شروع آزمایش")
        self.color_preview = QLabel("رنگ محلول")
        self.color_preview.setMinimumHeight(28)
        self.color_preview.setAlignment(Qt.AlignCenter)
        stats_layout = QVBoxLayout()
        stats_layout.addWidget(self.ph_label)
        stats_layout.addWidget(self.added_label)
        stats_layout.addWidget(self.equivalence_label)
        stats_layout.addWidget(self.equivalence_ph_label)
        stats_layout.addWidget(self.burette_label)
        stats_layout.addWidget(self.beaker_label)
        stats_layout.addWidget(self.status_label)
        stats_layout.addWidget(self.color_preview)
        self.scene = LabSceneWidget()
        self.scene.drop_requested.connect(lambda: self.drop_requested.emit(1, float(self.drop_spin.value())))
        self.chart = ChartWidget()
        display = QWidget()
        display_layout = QVBoxLayout(display)
        display_layout.addWidget(title)
        display_layout.addLayout(stats_layout)
        display_layout.addWidget(self.scene, stretch=2)
        display_layout.addWidget(self.chart, stretch=2)
        splitter = QSplitter()
        splitter.addWidget(scroll)
        splitter.addWidget(display)
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 3)
        layout = QVBoxLayout(self)
        layout.addWidget(splitter)

    def _emit_equipment(self):
        if not self._building:
            self.equipment_changed.emit(self.equipment_payload())

    def equipment_payload(self):
        return {
            "indicator": str(self.indicator_combo.currentData() or "universal"),
            "temperature_c": float(self.temperature_spin.value()),
            "stirrer_on": bool(self.stirrer_check.isChecked()),
            "stirrer_rpm": int(self.rpm_spin.value()),
            "hotplate_on": bool(self.hotplate_check.isChecked()),
            "hotplate_temperature_c": float(self.hotplate_temp_spin.value()),
        }

    def set_materials(self, materials):
        self._acid_materials = [m for m in materials or [] if getattr(m, "is_acid", False) or getattr(m, "category", "") == "acid"]
        self._base_materials = [m for m in materials or [] if getattr(m, "is_base", False) or getattr(m, "category", "") == "base"]
        self._building = True
        self.acid_material_combo.clear()
        self.acid_material_combo.addItem("ورود دستی", None)
        for material in self._acid_materials:
            self.acid_material_combo.addItem(material.name or str(material.id), material)
        self.base_material_combo.clear()
        self.base_material_combo.addItem("ورود دستی", None)
        for material in self._base_materials:
            self.base_material_combo.addItem(material.name or str(material.id), material)
        self._building = False

    def _load_combo_material(self, target: str):
        if self._building:
            return
        combo = self.acid_material_combo if target == "acid" else self.base_material_combo
        material = combo.currentData()
        if material is not None:
            self.load_material(material)

    def load_material(self, material):
        self._building = True
        try:
            if getattr(material, "is_base", False):
                self.base_name_edit.setText(material.name or "")
                if material.formula and not self.base_name_edit.text():
                    self.base_name_edit.setText(material.formula)
                self.base_kind_combo.setCurrentIndex(1 if material.kb is not None else 0)
                if material.kb is not None:
                    self.kb_edit.setText(f"{float(material.kb):.6g}")
                if material.molar_mass:
                    pass
                idx = self.base_material_combo.findData(material)
                if idx >= 0:
                    self.base_material_combo.setCurrentIndex(idx)
            else:
                self.acid_name_edit.setText(material.name or "")
                kind = "strong"
                if material.ka is not None:
                    kind = "weak"
                    self.ka1_edit.setText(f"{float(material.ka):.6g}")
                self.acid_kind_combo.setCurrentIndex(self.acid_kind_combo.findData(kind))
                idx = self.acid_material_combo.findData(material)
                if idx >= 0:
                    self.acid_material_combo.setCurrentIndex(idx)
        finally:
            self._building = False

    def build_specs(self):
        acid_name = self.acid_name_edit.text().strip() or self.acid_material_combo.currentText()
        base_name = self.base_name_edit.text().strip() or self.base_material_combo.currentText()
        acid_kind = str(self.acid_kind_combo.currentData())
        base_kind = str(self.base_kind_combo.currentData())
        protons = int(self.protons_spin.value())
        kas = []
        if acid_kind in ("weak", "polyprotic"):
            kas.append(_parse_float(self.ka1_edit.text(), "Ka1"))
        if acid_kind == "polyprotic":
            kas.append(_parse_float(self.ka2_edit.text(), "Ka2"))
            if protons > len(kas):
                protons = len(kas)
        kb = None
        if base_kind == "weak":
            kb = _parse_float(self.kb_edit.text(), "Kb")
        acid = AcidSpec(
            name=acid_name,
            concentration_mol_l=float(self.acid_conc_spin.value()),
            volume_ml=float(self.acid_volume_spin.value()),
            kind=acid_kind,
            kas=kas,
            protons=protons,
        )
        base = BaseSpec(
            name=base_name,
            concentration_mol_l=float(self.base_conc_spin.value()),
            kind=base_kind,
            kb=kb,
            hydroxides=int(self.hydroxide_spin.value()),
        )
        if acid.concentration_mol_l <= 0 or acid.volume_ml <= 0:
            raise ValueError("غلظت و حجم اسید باید بزرگ‌تر از صفر باشند")
        if base.concentration_mol_l <= 0:
            raise ValueError("غلظت باز باید بزرگ‌تر از صفر باشد")
        return acid, base, str(self.indicator_combo.currentData() or "universal")

    def apply_state(self, state: dict):
        if not state:
            return
        ph = float(state.get("ph") or 0.0)
        added = float(state.get("added_ml") or 0.0)
        eq_ml = float(state.get("equivalence_ml") or 0.0)
        eq_ph = float(state.get("equivalence_ph") or 0.0)
        self.ph_label.setText(f"pH {ph:.2f}")
        self.added_label.setText(f"حجم افزوده‌شده: {added:.2f} mL")
        self.equivalence_label.setText(f"نقطه هم‌ارزی نظری: {eq_ml:.2f} mL")
        self.equivalence_ph_label.setText(f"pH در هم‌ارزی: {eq_ph:.2f}")
        self.burette_label.setText(f"بورت باقی‌مانده: {float(state.get('burette_remaining_ml') or 0):.2f} mL")
        self.beaker_label.setText(f"حجم داخل بشر: {float(state.get('beaker_volume_ml') or 0):.2f} mL")
        if abs(added - eq_ml) < 1e-9:
            self.status_label.setText("دقیقاً در نقطه هم‌ارزی هستید")
        elif added < eq_ml:
            self.status_label.setText("اسید اضافی وجود دارد؛ pH در حال افزایش است")
        else:
            self.status_label.setText("باز اضافی افزوده شده است؛ pH بالاتر از هم‌ارزی است")
        color = str(state.get("liquid_color") or "#38bdf8")
        self.color_preview.setStyleSheet(f"background-color: {color}; border-radius: 8px; padding: 6px;")
        self.color_preview.setText(f"رنگ محلول با شناساگر: {color}")
        self.scene.set_state(state)

    def set_curve(self, curve: dict, state: dict = None):
        state = state or {}
        self.chart.set_curve(
            curve.get("volume_added_ml") or [],
            curve.get("ph") or [],
            equivalence_ml=curve.get("equivalence_ml"),
            current_volume=state.get("added_ml"),
            current_ph=state.get("ph"),
        )
