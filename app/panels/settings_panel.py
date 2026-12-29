from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QFileDialog, QFormLayout, QGroupBox, QHBoxLayout,
    QLabel, QLineEdit, QMessageBox, QPushButton, QSpinBox, QVBoxLayout, QWidget,
)

APP_VERSION = "1.0.0"


class SettingsPanel(QWidget):
    theme_changed = Signal(str)
    font_changed = Signal(int)
    animations_changed = Signal(bool)
    ai_settings_changed = Signal(dict)
    pubchem_settings_changed = Signal(str)
    database_path_changed = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        title = QLabel("تنظیمات")
        title.setObjectName("panelTitle")
        subtitle = QLabel("ظاهر، فونت، اتصال PubChem، کلید API دستیار، پایگاه داده و اطلاعات نسخه")
        subtitle.setObjectName("hintLabel")

        # Appearance
        appearance = QGroupBox("ظاهر و نمایش")
        appearance_layout = QFormLayout(appearance)
        self.theme_combo = QComboBox()
        self.theme_combo.addItem("تم تیره (Dark Navy)", "dark")
        self.theme_combo.addItem("تم روشن", "light")
        self.theme_combo.currentIndexChanged.connect(
            lambda _: self.theme_changed.emit(str(self.theme_combo.currentData()))
        )
        self.font_spin = QSpinBox()
        self.font_spin.setRange(11, 18)
        self.font_spin.setSuffix(" px")
        self.font_spin.valueChanged.connect(self.font_changed.emit)
        self.animations_check = QCheckBox("فعال بودن انیمیشن‌ها (صفحات، پنل‌ها و بازخورد کلیک)")
        self.animations_check.toggled.connect(self.animations_changed.emit)
        self.language_combo = QComboBox()
        self.language_combo.addItem("فارسی (رابط راست‌به‌چپ)", "fa")
        self.language_combo.addItem("English (به‌زودی)", "en")
        self.language_combo.setItemData(1, Qt.NoItemFlags)
        appearance_layout.addRow("تم", self.theme_combo)
        appearance_layout.addRow("اندازه فونت رابط", self.font_spin)
        appearance_layout.addRow("", self.animations_check)
        appearance_layout.addRow("زبان رابط", self.language_combo)

        # PubChem
        pubchem_group = QGroupBox("اتصال PubChem")
        pubchem_layout = QFormLayout(pubchem_group)
        self.pubchem_base_edit = QLineEdit()
        self.pubchem_base_edit.setPlaceholderText(
            "https://pubchem.ncbi.nlm.nih.gov/rest/pug (خالی = پیش‌فرض)"
        )
        pubchem_apply = QPushButton("اعمال نشانی PubChem")
        pubchem_apply.clicked.connect(
            lambda: self.pubchem_settings_changed.emit(self.pubchem_base_edit.text().strip())
        )
        pubchem_layout.addRow("نشانی پایه PUG REST", self.pubchem_base_edit)
        pubchem_layout.addRow(pubchem_apply)

        # AI
        ai_group = QGroupBox("دستیار هوشمند و کلید API")
        ai_layout = QFormLayout(ai_group)
        self.ai_mode_combo = QComboBox()
        self.ai_mode_combo.addItem("خودکار (مهمان یا کلید مستقیم)", "auto")
        self.ai_mode_combo.addItem("حالت مهمان (بدون کلید)", "guest")
        self.ai_mode_combo.addItem("مستقیم (OpenAI-compatible)", "direct")
        self.ai_url_edit = QLineEdit()
        self.ai_url_edit.setPlaceholderText("https://api.openai.com/v1/chat/completions")
        self.ai_key_edit = QLineEdit()
        self.ai_key_edit.setEchoMode(QLineEdit.Password)
        self.ai_key_edit.setPlaceholderText("کلید API (فقط روی همین رایانه ذخیره می‌شود)")
        self.ai_model_edit = QLineEdit()
        self.ai_model_edit.setPlaceholderText("gpt-4o-mini")
        ai_apply = QPushButton("ذخیره و اعمال تنظیمات دستیار", self)
        ai_apply.setObjectName("primaryButton")
        ai_apply.clicked.connect(self._emit_ai_settings)
        ai_layout.addRow("حالت اتصال", self.ai_mode_combo)
        ai_layout.addRow("نشانی API", self.ai_url_edit)
        ai_layout.addRow("کلید API", self.ai_key_edit)
        ai_layout.addRow("نام مدل", self.ai_model_edit)
        ai_layout.addRow(ai_apply)

        # Database
        db_group = QGroupBox("پایگاه داده محلی")
        db_layout = QVBoxLayout(db_group)
        self.db_path_label = QLabel("مسیر پایگاه داده: —")
        self.db_path_label.setWordWrap(True)
        db_pick = QPushButton("انتخاب مسیر پایگاه داده (نیازمند راه‌اندازی مجدد)")
        db_pick.clicked.connect(self._pick_database)
        db_layout.addWidget(self.db_path_label)
        db_layout.addWidget(db_pick)

        # About
        about_group = QGroupBox("درباره برنامه")
        about_layout = QVBoxLayout(about_group)
        about_text = QLabel(
            f"آزمایشگاه هوشمند شیمی — Smart Chemistry Lab\n"
            f"نسخه: {APP_VERSION}\n"
            "موتور محاسبات شیمی: داخلی (pH هرگز توسط مدل زبانی محاسبه نمی‌شود)\n"
            "داده مواد: PubChem (PUG REST/PUG View) + کش محلی SQLite\n"
            "رابط: PySide6، صحنه سه‌بعدی OpenGL سفارشی، نمودار زنده PyQtGraph"
        )
        about_text.setWordWrap(True)
        about_layout.addWidget(about_text)

        self.status_label = QLabel("")
        self.status_label.setObjectName("hintLabel")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)
        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addWidget(appearance)
        layout.addWidget(pubchem_group)
        layout.addWidget(ai_group)
        layout.addWidget(db_group)
        layout.addWidget(about_group)
        layout.addWidget(self.status_label)
        layout.addStretch()

    # --- values from MainWindow -------------------------------------------------
    def set_values(self, theme: str = "dark", font_px: int = 13, animations: bool = True,
                   ai: dict = None, pubchem_base: str = "", db_path: str = ""):
        ai = ai or {}
        self.theme_combo.blockSignals(True)
        idx = self.theme_combo.findData(theme)
        self.theme_combo.setCurrentIndex(idx if idx >= 0 else 0)
        self.theme_combo.blockSignals(False)
        self.font_spin.blockSignals(True)
        self.font_spin.setValue(int(font_px))
        self.font_spin.blockSignals(False)
        self.animations_check.blockSignals(True)
        self.animations_check.setChecked(bool(animations))
        self.animations_check.blockSignals(False)
        mode = ai.get("ai_mode") or "auto"
        mode_map = {"": "auto", "auto": "auto", "guest": "guest", "direct": "direct",
                    "openai": "direct"}
        idx = self.ai_mode_combo.findData(mode_map.get(mode, "auto"))
        self.ai_mode_combo.setCurrentIndex(idx if idx >= 0 else 0)
        self.ai_url_edit.setText(ai.get("ai_url") or "")
        self.ai_key_edit.setText(ai.get("ai_key") or "")
        self.ai_model_edit.setText(ai.get("ai_model") or "")
        self.pubchem_base_edit.setText(pubchem_base or "")
        if db_path:
            self.db_path_label.setText(f"مسیر پایگاه داده: {db_path}")

    def _emit_ai_settings(self):
        values = {
            "ai_mode": str(self.ai_mode_combo.currentData() or "auto"),
            "ai_url": self.ai_url_edit.text().strip(),
            "ai_key": self.ai_key_edit.text().strip(),
            "ai_model": self.ai_model_edit.text().strip(),
        }
        self.ai_settings_changed.emit(values)
        self.status_label.setText("تنظیمات دستیار ذخیره و اعمال شد.")
        QMessageBox.information(self, "تنظیمات دستیار", "تنظیمات دستیار ذخیره و اعمال شد.")

    def _pick_database(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "انتخاب پایگاه داده", "", "SQLite (*.db);;همه فایل‌ها (*)"
        )
        if not path:
            return
        self.db_path_label.setText(f"مسیر پایگاه داده: {path}")
        self.database_path_changed.emit(path)
        QMessageBox.information(
            self, "پایگاه داده",
            "مسیر جدید ذخیره شد. برای استفاده از پایگاه داده جدید، برنامه را راه‌اندازی مجدد کنید.",
        )
