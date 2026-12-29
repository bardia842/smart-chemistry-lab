from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDoubleSpinBox, QFormLayout, QFrame, QGridLayout, QHBoxLayout, QLabel,
    QLineEdit, QPushButton, QScrollArea, QSpinBox, QSplitter, QToolBox, QVBoxLayout, QWidget,
)

def _scrollable(page):
    """Wrap a ToolBox page in a scroll area so tall content is never clipped."""
    area = QScrollArea()
    area.setWidgetResizable(True)
    area.setFrameShape(QFrame.NoFrame)
    area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
    area.setWidget(page)
    return area


from app.widgets.chart_widget import ChartWidget
from app.widgets.lab_scene_gl import LabSceneGLWidget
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


def _stat_card(parent, caption, object_name="statCard", value_object_name="statValue"):
    frame = QFrame(parent)
    frame.setObjectName(object_name)
    layout = QVBoxLayout(frame)
    layout.setContentsMargins(12, 8, 12, 8)
    layout.setSpacing(2)
    caption_label = QLabel(caption)
    caption_label.setObjectName("statLabel")
    value_label = QLabel("—")
    value_label.setObjectName(value_object_name)
    layout.addWidget(caption_label)
    layout.addWidget(value_label)
    return frame, value_label


def _section_title(parent, text):
    label = QLabel(text, parent)
    label.setObjectName("sectionTitle")
    return label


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
        self._tab_heights_fixed = False

        self.toolbox = QToolBox(self)
        self.toolbox.setObjectName("controlToolbox")

        experiment_page = QWidget()
        experiment_layout = QVBoxLayout(experiment_page)
        experiment_layout.setContentsMargins(8, 6, 8, 6)
        experiment_layout.setSpacing(6)
        experiment_layout.addWidget(_section_title(experiment_page, "محلول اسید در بشر"))
        acid_layout = QFormLayout()
        acid_layout.setHorizontalSpacing(10)
        acid_layout.setVerticalSpacing(7)
        self.acid_material_combo = QComboBox()
        self.acid_material_combo.addItem("ورود دستی", None)
        self.acid_material_combo.currentIndexChanged.connect(lambda _: self._load_combo_material("acid"))
        self.acid_name_edit = QLineEdit()
        self.acid_name_edit.setPlaceholderText("نام اسید — یا از PubChem بگیرید")
        self.acid_kind_combo = QComboBox()
        self.acid_kind_combo.addItem("اسید قوی", "strong")
        self.acid_kind_combo.addItem("اسید ضعیف", "weak")
        self.acid_kind_combo.addItem("اسید چندپروتونه", "polyprotic")
        self.acid_conc_spin = _spin(self, 0.0, 10.0, 0.1, decimals=6, step=0.01)
        self.acid_volume_spin = _spin(self, 0.0, 1000.0, 25.0, decimals=2, step=1.0, suffix=" mL")
        self.protons_spin = _int_spin(self, 1, 4, 1)
        self.ka1_edit = QLineEdit()
        self.ka1_edit.setPlaceholderText("1.8e-5")
        self.ka2_edit = QLineEdit()
        self.ka2_edit.setPlaceholderText("تنها برای اسید چندپروتونه")
        acid_layout.addRow("ماده ذخیره‌شده", self.acid_material_combo)
        acid_layout.addRow("نام اسید", self.acid_name_edit)
        acid_layout.addRow("نوع اسید", self.acid_kind_combo)
        acid_layout.addRow("غلظت (mol/L)", self.acid_conc_spin)
        acid_layout.addRow("حجم اولیه (mL)", self.acid_volume_spin)
        acid_layout.addRow("تعداد پروتون", self.protons_spin)
        acid_layout.addRow("Ka1", self.ka1_edit)
        acid_layout.addRow("Ka2", self.ka2_edit)
        experiment_layout.addLayout(acid_layout)
        experiment_layout.addWidget(_section_title(experiment_page, "محلول باز در بورت"))
        base_layout = QFormLayout()
        base_layout.setHorizontalSpacing(10)
        base_layout.setVerticalSpacing(7)
        self.base_material_combo = QComboBox()
        self.base_material_combo.addItem("ورود دستی", None)
        self.base_material_combo.currentIndexChanged.connect(lambda _: self._load_combo_material("base"))
        self.base_name_edit = QLineEdit()
        self.base_name_edit.setPlaceholderText("نام باز — یا از PubChem بگیرید")
        self.base_kind_combo = QComboBox()
        self.base_kind_combo.addItem("باز قوی", "strong")
        self.base_kind_combo.addItem("باز ضعیف", "weak")
        self.base_conc_spin = _spin(self, 0.0, 10.0, 0.1, decimals=6, step=0.01)
        self.hydroxide_spin = _int_spin(self, 1, 3, 1)
        self.kb_edit = QLineEdit()
        self.kb_edit.setPlaceholderText("1.8e-5")
        base_layout.addRow("ماده ذخیره‌شده", self.base_material_combo)
        base_layout.addRow("نام باز", self.base_name_edit)
        base_layout.addRow("نوع باز", self.base_kind_combo)
        base_layout.addRow("غلظت (mol/L)", self.base_conc_spin)
        base_layout.addRow("OH⁻ در هر واحد", self.hydroxide_spin)
        base_layout.addRow("Kb", self.kb_edit)
        experiment_layout.addLayout(base_layout)
        experiment_layout.addStretch()
        self.toolbox.addItem(_scrollable(experiment_page), "تنظیم آزمایش")

        add_page = QWidget()
        add_layout = QVBoxLayout(add_page)
        add_layout.setContentsMargins(8, 6, 8, 6)
        add_layout.setSpacing(6)
        add_layout.addWidget(_section_title(add_page, "افزودن محلول از بورت"))
        add_form = QFormLayout()
        add_form.setHorizontalSpacing(10)
        add_form.setVerticalSpacing(7)
        self.drop_spin = _spin(self, 0.01, 5.0, 0.05, decimals=2, step=0.05, suffix=" mL")
        self.step_spin = _spin(self, 0.1, 100.0, 1.0, decimals=2, step=0.5, suffix=" mL")
        add_form.addRow("حجم هر قطره", self.drop_spin)
        add_form.addRow("افزودن سریع", self.step_spin)
        add_layout.addLayout(add_form)
        buttons_grid = QGridLayout()
        buttons_grid.setSpacing(8)
        self.reset_button = QPushButton("شروع آزمایش جدید", self)
        self.reset_button.setObjectName("primaryButton")
        self.reset_button.clicked.connect(self.reset_requested.emit)
        buttons_grid.addWidget(self.reset_button, 0, 0, 1, 2)
        self.drop_button = QPushButton("افزودن یک قطره", self)
        self.drop_button.clicked.connect(lambda: self.drop_requested.emit(1, float(self.drop_spin.value())))
        buttons_grid.addWidget(self.drop_button, 1, 0)
        self.step_button = QPushButton("افزودن حجمی", self)
        self.step_button.clicked.connect(lambda: self.add_base_requested.emit(float(self.step_spin.value())))
        buttons_grid.addWidget(self.step_button, 1, 1)
        self.equivalence_button = QPushButton("تا نقطه هم‌ارزی", self)
        self.equivalence_button.clicked.connect(self.equivalence_requested.emit)
        buttons_grid.addWidget(self.equivalence_button, 2, 0)
        self.fill_button = QPushButton("پر کردن بورت", self)
        self.fill_button.clicked.connect(self.fill_burette_requested.emit)
        buttons_grid.addWidget(self.fill_button, 2, 1)
        self.curve_button = QPushButton("بازترسیم منحنی کامل", self)
        self.curve_button.clicked.connect(self.curve_requested.emit)
        buttons_grid.addWidget(self.curve_button, 3, 0, 1, 2)
        add_layout.addLayout(buttons_grid)
        add_layout.addStretch()
        self.toolbox.addItem(_scrollable(add_page), "افزودن محلول")

        equip_page = QWidget()
        equip_layout = QVBoxLayout(equip_page)
        equip_layout.setContentsMargins(8, 6, 8, 6)
        equip_layout.setSpacing(6)
        equip_layout.addWidget(_section_title(equip_page, "شناساگر و تجهیزات"))
        equip_form = QFormLayout()
        equip_form.setHorizontalSpacing(10)
        equip_form.setVerticalSpacing(7)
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
        equip_form.addRow("شناساگر", self.indicator_combo)
        equip_form.addRow("دمای محلول (°C)", self.temperature_spin)
        equip_form.addRow("", self.stirrer_check)
        equip_form.addRow("سرعت همزن", self.rpm_spin)
        equip_form.addRow("", self.hotplate_check)
        equip_form.addRow("دمای هیتر (°C)", self.hotplate_temp_spin)
        equip_layout.addLayout(equip_form)
        equip_layout.addStretch()
        self.toolbox.addItem(_scrollable(equip_page), "شناساگر و تجهیزات")

        controls = QWidget(self)
        controls.setMinimumWidth(330)
        controls.setMaximumWidth(398)
        controls_layout = QVBoxLayout(controls)
        controls_layout.setContentsMargins(0, 0, 0, 0)
        controls_layout.addWidget(self.toolbox)

        stats_row = QHBoxLayout()
        stats_row.setSpacing(10)
        ph_card, self.ph_label = _stat_card(self, "pH فعلی", object_name="phCard", value_object_name="phValue")
        stats_row.addWidget(ph_card, stretch=2)
        added_card, self.added_label = _stat_card(self, "حجم افزوده‌شده")
        stats_row.addWidget(added_card, stretch=2)
        eq_card, self.equivalence_label = _stat_card(self, "نقطه هم‌ارزی")
        stats_row.addWidget(eq_card, stretch=2)
        eq_ph_card, self.equivalence_ph_label = _stat_card(self, "pH هم‌ارزی")
        stats_row.addWidget(eq_ph_card, stretch=1)
        burette_card, self.burette_label = _stat_card(self, "باقی‌مانده بورت")
        stats_row.addWidget(burette_card, stretch=2)
        beaker_card, self.beaker_label = _stat_card(self, "حجم در بشر")
        stats_row.addWidget(beaker_card, stretch=2)

        self.status_label = QLabel("آماده شروع آزمایش")
        self.status_label.setStyleSheet("font-weight: 700;")
        self.color_preview = QLabel("رنگ محلول")
        self.color_preview.setObjectName("colorPreview")
        self.color_preview.setMinimumHeight(28)
        self.color_preview.setAlignment(Qt.AlignCenter)
        status_row = QHBoxLayout()
        status_row.setSpacing(10)
        status_row.addWidget(self.status_label, stretch=1)
        status_row.addWidget(self.color_preview, stretch=2)

        self.scene = LabSceneGLWidget(self)
        scene_card = QFrame(self)
        scene_card.setObjectName("card")
        scene_layout = QVBoxLayout(scene_card)
        scene_layout.setContentsMargins(10, 8, 10, 10)
        scene_layout.setSpacing(6)
        scene_header = QHBoxLayout()
        scene_title = QLabel("محیط سه‌بعدی آزمایش")
        scene_title.setObjectName("panelTitle")
        scene_hint = QLabel("چرخش با کشیدن • زوم با اسکرول")
        scene_hint.setObjectName("hintLabel")
        scene_header.addWidget(scene_title)
        scene_header.addStretch()
        scene_header.addWidget(scene_hint)
        scene_layout.addLayout(scene_header)
        scene_layout.addWidget(self.scene, stretch=1)

        self.chart = ChartWidget(self)
        chart_card = QFrame(self)
        chart_card.setObjectName("card")
        chart_layout = QVBoxLayout(chart_card)
        chart_layout.setContentsMargins(8, 6, 8, 8)
        chart_layout.addWidget(self.chart)

        display_splitter = QSplitter(Qt.Vertical, self)
        display_splitter.addWidget(scene_card)
        display_splitter.addWidget(chart_card)
        display_splitter.setStretchFactor(0, 3)
        display_splitter.setStretchFactor(1, 2)
        display_splitter.setSizes([360, 290])
        scene_card.setMinimumHeight(200)
        scene_card.setMaximumHeight(100000)
        chart_card.setMinimumHeight(160)

        display = QWidget(self)
        display_layout = QVBoxLayout(display)
        display_layout.setContentsMargins(0, 0, 0, 0)
        display_layout.setSpacing(10)
        display_layout.addLayout(stats_row)
        display_layout.addLayout(status_row)
        display_layout.addWidget(display_splitter, stretch=1)

        main_splitter = QSplitter(Qt.Horizontal, self)
        main_splitter.addWidget(controls)
        main_splitter.addWidget(display)
        main_splitter.setStretchFactor(0, 0)
        main_splitter.setStretchFactor(1, 1)
        main_splitter.setSizes([366, 980])
        main_splitter.setChildrenCollapsible(False)
        self._main_splitter = main_splitter
        self._display_splitter = display_splitter

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.addWidget(main_splitter)

    def set_theme_mode(self, dark: bool = True):
        self.chart.apply_mode(bool(dark))
        if hasattr(self.scene, "set_theme_mode"):
            self.scene.set_theme_mode(bool(dark))

    def showEvent(self, event):
        super().showEvent(event)
        # QToolBox tab buttons are created during polish (on first show) and
        # sized from style metrics, which clip tall Vazirmatn glyphs; once
        # they exist, enforce a readable minimum height.
        if not self._tab_heights_fixed:
            self._tab_heights_fixed = True
            for child in self.toolbox.findChildren(QWidget):
                if child.metaObject().className() == "QToolBoxButton":
                    child.setMinimumHeight(40)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        width = self.width()
        if hasattr(self, "_main_splitter"):
            if width < 1280:
                self._main_splitter.setSizes([320, max(420, width - 320)])
            else:
                self._main_splitter.setSizes([366, max(600, width - 366)])
        if hasattr(self, "_display_splitter"):
            height = max(self.height() - 150, 360)
            scene_h = int(height * 0.54)
            self._display_splitter.setSizes([scene_h, max(160, height - scene_h)])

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
        self.added_label.setText(f"{added:.2f} mL")
        self.equivalence_label.setText(f"{eq_ml:.2f} mL")
        self.equivalence_ph_label.setText(f"{eq_ph:.2f}")
        self.burette_label.setText(f"{float(state.get('burette_remaining_ml') or 0):.2f} mL")
        self.beaker_label.setText(f"{float(state.get('beaker_volume_ml') or 0):.2f} mL")
        if abs(added - eq_ml) < 1e-9:
            self.status_label.setText("دقیقاً در نقطه هم‌ارزی هستید")
        elif added < eq_ml:
            self.status_label.setText("اسید اضافی وجود دارد؛ pH در حال افزایش است")
        else:
            self.status_label.setText("باز اضافی افزوده شده است؛ pH بالاتر از هم‌ارزی است")
        color = str(state.get("liquid_color") or "#38BDF8")
        self.color_preview.setStyleSheet(f"background-color: {color}; border-radius: 9px; padding: 6px 10px; font-weight: 700;")
        self.color_preview.setText(f"رنگ محلول با شناساگر: \u2066{color}\u2069")
        scene_state = dict(state)
        scene_state["pH_text"] = f"pH {ph:.2f}"
        self.scene.set_state(scene_state)

    def apply_context(self, context: dict):
        """Fill the experiment controls from a saved experiment context
        (history reopen / project file load). Caller then resets the
        simulation so build_specs() uses these values."""
        if not context:
            return
        self._building = True
        try:
            if context.get("acid_name"):
                self.acid_name_edit.setText(str(context["acid_name"]))
            if context.get("acid_kind"):
                idx = self.acid_kind_combo.findData(str(context["acid_kind"]))
                if idx >= 0:
                    self.acid_kind_combo.setCurrentIndex(idx)
            if isinstance(context.get("acid_concentration"), (int, float)):
                self.acid_conc_spin.setValue(float(context["acid_concentration"]))
            if isinstance(context.get("acid_volume_ml"), (int, float)):
                self.acid_volume_spin.setValue(float(context["acid_volume_ml"]))
            if isinstance(context.get("acid_protons"), (int, float)):
                self.protons_spin.setValue(int(context["acid_protons"]))
            kas = context.get("acid_kas") or []
            if len(kas) >= 1 and kas[0] is not None:
                self.ka1_edit.setText(f"{float(kas[0]):.6g}")
            if len(kas) >= 2 and kas[1] is not None:
                self.ka2_edit.setText(f"{float(kas[1]):.6g}")
            if context.get("base_name"):
                self.base_name_edit.setText(str(context["base_name"]))
            if context.get("base_kind"):
                idx = self.base_kind_combo.findData(str(context["base_kind"]))
                if idx >= 0:
                    self.base_kind_combo.setCurrentIndex(idx)
            if isinstance(context.get("base_concentration"), (int, float)):
                self.base_conc_spin.setValue(float(context["base_concentration"]))
            if isinstance(context.get("base_hydroxides"), (int, float)):
                self.hydroxide_spin.setValue(int(context["base_hydroxides"]))
            if context.get("base_kb") is not None:
                try:
                    self.kb_edit.setText(f"{float(context['base_kb']):.6g}")
                except (TypeError, ValueError):
                    pass
            if context.get("indicator"):
                idx = self.indicator_combo.findData(str(context["indicator"]))
                if idx >= 0:
                    self.indicator_combo.setCurrentIndex(idx)
            if isinstance(context.get("temperature_c"), (int, float)):
                self.temperature_spin.setValue(float(context["temperature_c"]))
        finally:
            self._building = False

    def set_curve(self, curve: dict, state: dict = None):
        state = state or {}
        self.chart.set_curve(
            curve.get("volume_added_ml") or [],
            curve.get("ph") or [],
            equivalence_ml=curve.get("equivalence_ml"),
            current_volume=state.get("added_ml"),
            current_ph=state.get("ph"),
        )
