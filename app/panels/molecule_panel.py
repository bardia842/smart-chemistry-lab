from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QComboBox, QFileDialog, QHBoxLayout, QLabel, QMessageBox, QPushButton,
    QSplitter, QVBoxLayout, QWidget,
)

from app.widgets.molecule_viewer import MoleculeViewer

STYLE_ITEMS = [
    ("گوی و میله (Ball and Stick)", "ball_and_stick"),
    ("فضا پرکن (Space Filling)", "space_filling"),
    ("میله‌ای (Stick)", "stick"),
]

BACKGROUND_ITEMS = [
    ("پس‌زمینه هماهنگ با تم", "theme"),
    ("تیره", "dark"),
    ("روشن", "light"),
    ("شفاف", "transparent"),
]

CAMERA_ITEMS = [
    ("نمای پیش‌فرض", "default"),
    ("نمای روبه‌رو", "front"),
    ("نمای بالا", "top"),
    ("نمای کنار", "side"),
    ("نمای پشت", "back"),
]


class MoleculePanel(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        title = QLabel("نمایشگر سه‌بعدی مولکول")
        title.setObjectName("panelTitle")
        subtitle = QLabel(
            "ساختار واقعی ماده (داده SDF از PubChem نمایش داده می‌شود؛ برای ماده انتخاب‌شده ساختار تصادفی تولید نمی‌شود). "
            "بکشید تا بچرخد، Shift+بکشید یا راست‌کلیک کنید تا جابه‌جا شود، اسکرول برای زوم."
        )
        subtitle.setObjectName("hintLabel")
        subtitle.setWordWrap(True)

        self.viewer = MoleculeViewer()
        self.viewer.atom_selected.connect(lambda text: self.info_label.setText(text))
        self.viewer.atom_selected_detail.connect(self._on_atom_detail)

        self.style_combo = QComboBox()
        for label, value in STYLE_ITEMS:
            self.style_combo.addItem(label, value)
        self.style_combo.currentIndexChanged.connect(
            lambda _: self.viewer.set_style(str(self.style_combo.currentData()))
        )

        self.background_combo = QComboBox()
        for label, value in BACKGROUND_ITEMS:
            self.background_combo.addItem(label, value)
        self.background_combo.currentIndexChanged.connect(
            lambda _: self.viewer.set_background(str(self.background_combo.currentData()))
        )

        self.camera_combo = QComboBox()
        for label, value in CAMERA_ITEMS:
            self.camera_combo.addItem(label, value)
        self.camera_combo.currentIndexChanged.connect(
            lambda _: self.viewer.set_camera_preset(str(self.camera_combo.currentData()))
        )

        self.reset_button = QPushButton("بازنشانی زاویه دید")
        self.reset_button.clicked.connect(self.viewer.reset_view)
        self.save_button = QPushButton("ذخیره تصویر مولکول", self)
        self.save_button.setObjectName("primaryButton")
        self.save_button.clicked.connect(self._save_image)

        self.info_label = QLabel("هنوز مولکولی بارگذاری نشده است. از پنل PubChem ساختار سه‌بعدی یک ماده را بگیرید.")
        self.info_label.setWordWrap(True)
        self.atom_detail_label = QLabel("برای دیدن جزئیات اتم، روی آن کلیک کنید.")
        self.atom_detail_label.setObjectName("hintLabel")
        self.atom_detail_label.setWordWrap(True)

        self.image_label = QLabel("تصویر دوبعدی PubChem")
        self.image_label.setAlignment(Qt.AlignCenter)
        self.image_label.setMinimumSize(260, 220)

        top_row = QHBoxLayout()
        self.molecule_name_label = QLabel("مولکولی بارگذاری نشده است")
        self.molecule_name_label.setObjectName("panelTitle")
        top_row.addWidget(self.style_combo)
        top_row.addWidget(self.background_combo)
        top_row.addWidget(self.camera_combo)
        top_row.addWidget(self.reset_button)
        top_row.addWidget(self.save_button)
        top_row.addStretch()
        top_row.addWidget(self.molecule_name_label)

        splitter = QSplitter()
        splitter.addWidget(self.viewer)
        splitter.addWidget(self.image_label)
        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([980, 340])
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)
        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addLayout(top_row)
        layout.addWidget(splitter, stretch=1)
        layout.addWidget(self.info_label)
        layout.addWidget(self.atom_detail_label)

    def _on_atom_detail(self, detail: dict):
        if not isinstance(detail, dict):
            return
        element = detail.get("element") or "؟"
        index = detail.get("index")
        lines = [f"اتم #{(index + 1) if isinstance(index, int) else '؟'} — {element}"]
        coords = [detail.get("x"), detail.get("y"), detail.get("z")]
        if all(isinstance(v, (int, float)) for v in coords):
            lines.append(
                f"مختصات: x={coords[0]:.3f}، y={coords[1]:.3f}، z={coords[2]:.3f} (Å)"
            )
        bonds = detail.get("bonds") or []
        if bonds:
            parts = []
            for bond in bonds:
                other = bond.get("b") if bond.get("a") == index else bond.get("a")
                parts.append(f"اتم #{(other + 1) if isinstance(other, int) else '؟'} (مرتبه {bond.get('order', 1)})")
            lines.append("پیوندها: " + "، ".join(parts))
        self.atom_detail_label.setText(" | ".join(lines))

    def set_molecule(self, molecule, title_text: str = "", formula: str = "", cid=None):
        self.viewer.set_molecule(molecule, str(self.style_combo.currentData()))
        self.atom_detail_label.setText("برای دیدن جزئیات اتم، روی آن کلیک کنید.")
        if molecule is None:
            self.info_label.setText("داده سه‌بعدی از PubChem برای این ماده یافت نشد.")
            self.molecule_name_label.setText(title_text or "مولکولی بارگذاری نشده است")
            return
        atoms = len(molecule.atoms)
        bonds = len(molecule.bonds)
        title = title_text or molecule.title or "مولکول"
        meta_parts = [title]
        if formula:
            meta_parts.append(str(formula))
        if cid:
            meta_parts.append(f"CID {cid}")
        self.molecule_name_label.setText(" · ".join(meta_parts))
        self.info_label.setText(f"{title} — اتم‌ها: {atoms} — پیوندها: {bonds}")

    def set_2d_image(self, data: bytes):
        if not data:
            self.image_label.setText("تصویر دوبعدی یافت نشد.")
            return
        pixmap = QPixmap()
        if pixmap.loadFromData(data):
            scaled = pixmap.scaled(
                max(40, self.image_label.width() - 20),
                max(40, self.image_label.height() - 20),
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation,
            )
            self.image_label.setPixmap(scaled)
            self.image_label.setText("")
        else:
            self.image_label.setText("تصویر دوبعدی قابل نمایش نیست.")

    def _save_image(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "ذخیره تصویر مولکول", "", "PNG (*.png)"
        )
        if not path:
            return
        try:
            pixmap = self.viewer.grab()
            if not pixmap.save(path, "PNG"):
                raise OSError("ذخیره تصویر ناموفق بود.")
        except Exception as exc:  # noqa: BLE001
            QMessageBox.warning(self, "خطا", f"ذخیره تصویر ناموفق بود:\n{exc}")
            return
        QMessageBox.information(self, "ذخیره تصویر", f"تصویر مولکول ذخیره شد:\n{path}")

    def clear(self):
        self.viewer.set_molecule(None)
        self.image_label.setPixmap(QPixmap())
        self.image_label.setText("تصویر دوبعدی PubChem")
        self.info_label.setText("هنوز مولکولی بارگذاری نشده است.")
        self.atom_detail_label.setText("برای دیدن جزئیات اتم، روی آن کلیک کنید.")
