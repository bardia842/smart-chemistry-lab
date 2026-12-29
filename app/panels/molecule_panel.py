from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QComboBox, QHBoxLayout, QLabel, QPushButton, QSplitter, QVBoxLayout, QWidget

from app.widgets.molecule_viewer import MoleculeViewer

STYLE_ITEMS = [
    ("گوی و میله (Ball and Stick)", "ball_and_stick"),
    ("فضا پرکن (Space Filling)", "space_filling"),
    ("میله‌ای (Stick)", "stick"),
]


class MoleculePanel(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        title = QLabel("ساختار مولکولی سه‌بعدی")
        title.setObjectName("panelTitle")
        self.viewer = MoleculeViewer()
        self.viewer.atom_selected.connect(lambda text: self.info_label.setText(text))
        self.style_combo = QComboBox()
        for label, value in STYLE_ITEMS:
            self.style_combo.addItem(label, value)
        self.style_combo.currentIndexChanged.connect(
            lambda _: self.viewer.set_style(str(self.style_combo.currentData()))
        )
        self.reset_button = QPushButton("بازنشانی زاویه دید")
        self.reset_button.clicked.connect(self.viewer.reset_view)
        self.info_label = QLabel("هنوز مولکولی بارگذاری نشده است. از پنل PubChem ساختار سه‌بعدی یک ماده را بگیرید.")
        self.info_label.setWordWrap(True)
        self.image_label = QLabel("تصویر دوبعدی PubChem")
        self.image_label.setAlignment(Qt.AlignCenter)
        self.image_label.setMinimumSize(260, 220)
        top_row = QHBoxLayout()
        self.molecule_name_label = QLabel("مولکولی بارگذاری نشده است")
        self.molecule_name_label.setObjectName("hintLabel")
        top_row.addWidget(self.style_combo)
        top_row.addWidget(self.reset_button)
        top_row.addStretch()
        top_row.addWidget(self.molecule_name_label)
        splitter = QSplitter()
        splitter.addWidget(self.viewer)
        splitter.addWidget(self.image_label)
        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 1)
        layout = QVBoxLayout(self)
        layout.addWidget(title)
        layout.addLayout(top_row)
        layout.addWidget(splitter)
        layout.addWidget(self.info_label)

    def set_molecule(self, molecule, title_text: str = ""):
        self.viewer.set_molecule(molecule, str(self.style_combo.currentData()))
        if molecule is None:
            self.info_label.setText("داده سه‌بعدی از PubChem برای این ماده یافت نشد.")
            return
        atoms = len(molecule.atoms)
        bonds = len(molecule.bonds)
        title = title_text or molecule.title or "مولکول"
        self.molecule_name_label.setText(title)
        self.info_label.setText(f"{title} — اتم‌ها: {atoms} — پیوندها: {bonds}")

    def set_2d_image(self, data: bytes):
        if not data:
            self.image_label.setText("تصویر دوبعدی یافت نشد.")
            return
        pixmap = QPixmap()
        if pixmap.loadFromData(data):
            scaled = pixmap.scaled(
                self.image_label.width() - 20,
                self.image_label.height() - 20,
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation,
            )
            self.image_label.setPixmap(scaled)
            self.image_label.setText("")
        else:
            self.image_label.setText("تصویر دوبعدی قابل نمایش نیست.")

    def clear(self):
        self.viewer.set_molecule(None)
        self.image_label.setPixmap(QPixmap())
        self.image_label.setText("تصویر دوبعدی PubChem")
        self.info_label.setText("هنوز مولکولی بارگذاری نشده است.")
