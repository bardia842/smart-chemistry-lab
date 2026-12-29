import json

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame, QGridLayout, QHBoxLayout, QLabel, QListWidget, QPushButton,
    QVBoxLayout, QWidget,
)

from app.widgets.chart_widget import ChartWidget

SHORTCUTS = [
    ("آزمایشگاه مجازی", 1),
    ("بانک PubChem", 2),
    ("مواد ذخیره‌شده", 3),
    ("نمایشگر مولکول سه‌بعدی", 4),
    ("دستیار هوشمند", 5),
    ("تاریخچه آزمایش‌ها", 6),
    ("گزارش‌ها و خروجی", 7),
    ("تنظیمات", 8),
]


def _stat_card(parent, caption):
    card = QFrame(parent)
    card.setObjectName("statCard")
    layout = QVBoxLayout(card)
    layout.setContentsMargins(12, 8, 12, 8)
    label = QLabel(caption)
    label.setObjectName("statLabel")
    value = QLabel("—")
    value.setObjectName("statValue")
    layout.addWidget(label)
    layout.addWidget(value)
    return card, value


class DashboardPanel(QWidget):
    navigate_requested = Signal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._controller = None
        title = QLabel("داشبورد آزمایشگاه")
        title.setObjectName("panelTitle")
        subtitle = QLabel("نمای کلی وضعیت آزمایشگاه، آزمایش‌های اخیر و میان‌برهای اصلی")
        subtitle.setObjectName("hintLabel")

        stats = QHBoxLayout()
        self.materials_card, self.materials_value = _stat_card(self, "مواد ذخیره‌شده")
        self.chemicals_card, self.chemicals_value = _stat_card(self, "ترکیب‌های کش‌شده PubChem")
        self.experiments_card, self.experiments_value = _stat_card(self, "آزمایش‌های ثبت‌شده")
        self.ph_card, self.ph_value = _stat_card(self, "pH آزمایش جاری")
        for card in (self.materials_card, self.chemicals_card, self.experiments_card, self.ph_card):
            stats.addWidget(card, stretch=1)

        # Status card: PubChem + AI connection state (set by MainWindow).
        status_card = QFrame(self)
        status_card.setObjectName("card")
        status_layout = QVBoxLayout(status_card)
        status_layout.setContentsMargins(14, 10, 14, 10)
        status_title = QLabel("وضعیت اتصال")
        status_title.setObjectName("sectionTitle")
        self.pubchem_status = QLabel("PubChem: آماده دریافت داده")
        self.ai_status = QLabel("دستیار هوشمند: آماده")
        status_layout.addWidget(status_title)
        status_layout.addWidget(self.pubchem_status)
        status_layout.addWidget(self.ai_status)
        self.latest_label = QLabel("آخرین نتیجه: —")
        self.latest_label.setWordWrap(True)
        status_layout.addWidget(self.latest_label)
        self.notifications_label = QLabel("اعلان‌ها: —")
        self.notifications_label.setWordWrap(True)
        status_layout.addWidget(self.notifications_label)

        shortcuts_card = QFrame(self)
        shortcuts_card.setObjectName("card")
        shortcuts_layout = QVBoxLayout(shortcuts_card)
        shortcuts_layout.setContentsMargins(14, 10, 14, 10)
        shortcuts_title = QLabel("میان‌برها")
        shortcuts_title.setObjectName("sectionTitle")
        shortcuts_layout.addWidget(shortcuts_title)
        grid = QGridLayout()
        grid.setSpacing(8)
        for position, (label, page) in enumerate(SHORTCUTS):
            button = QPushButton(label)
            button.clicked.connect(lambda _checked=False, p=page: self.navigate_requested.emit(p))
            grid.addWidget(button, position // 4, position % 4)
        shortcuts_layout.addLayout(grid)
        self.refresh_button = QPushButton("بازخوانی داشبورد")
        self.refresh_button.clicked.connect(lambda: self.refresh(self._controller))
        shortcuts_layout.addWidget(self.refresh_button)

        recent_card = QFrame(self)
        recent_card.setObjectName("card")
        recent_layout = QVBoxLayout(recent_card)
        recent_layout.setContentsMargins(14, 10, 14, 10)
        recent_title = QLabel("آزمایش‌های اخیر")
        recent_title.setObjectName("sectionTitle")
        self.recent_list = QListWidget()
        recent_layout.addWidget(recent_title)
        recent_layout.addWidget(self.recent_list)

        self.mini_chart = ChartWidget(self)
        chart_card = QFrame(self)
        chart_card.setObjectName("card")
        chart_layout = QVBoxLayout(chart_card)
        chart_layout.setContentsMargins(10, 8, 10, 8)
        chart_title = QLabel("منحنی تیتراسیون آزمایش جاری")
        chart_title.setObjectName("sectionTitle")
        chart_layout.addWidget(chart_title)
        chart_layout.addWidget(self.mini_chart)

        top = QHBoxLayout()
        top.addLayout(stats, stretch=3)
        top.addWidget(status_card, stretch=2)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)
        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addLayout(top)
        layout.addWidget(shortcuts_card)
        body = QHBoxLayout()
        body.addWidget(recent_card, stretch=1)
        body.addWidget(chart_card, stretch=2)
        layout.addLayout(body, stretch=1)

    def set_status(self, pubchem_text: str = None, ai_text: str = None):
        if pubchem_text:
            self.pubchem_status.setText(pubchem_text)
        if ai_text:
            self.ai_status.setText(ai_text)

    def refresh(self, controller=None):
        if controller is not None:
            self._controller = controller
        controller = self._controller
        if controller is None:
            return
        try:
            materials = controller.list_materials()
        except Exception:
            materials = []
        self.materials_value.setText(str(len(materials)))
        try:
            cached = controller.list_cached_chemicals()
        except Exception:
            cached = []
        self.chemicals_value.setText(str(len(cached)))
        try:
            experiments = controller.list_experiments()
        except Exception:
            experiments = []
        self.experiments_value.setText(str(len(experiments)))
        try:
            context = controller.experiment_context()
            measured = context.get("measured_ph")
            self.ph_value.setText(f"{float(measured):.2f}" if measured is not None else "—")
            self.latest_label.setText(
                "آخرین نتیجه: "
                f"{context.get('acid_name') or '—'} + {context.get('base_name') or '—'}"
                f" | حجم افزوده: {context.get('base_volume_ml')} mL"
                f" | pH: {float(measured):.3f}" if measured is not None else "آخرین نتیجه: —"
            )
        except Exception:
            context = {}
        try:
            curve = controller.simulation_curve()
            self.mini_chart.set_curve(
                curve.get("volume_added_ml") or [], curve.get("ph") or [],
                equivalence_ml=curve.get("equivalence_ml"),
            )
        except Exception:
            pass
        self.recent_list.clear()
        for project in experiments[:6]:
            meta = {}
            try:
                meta = json.loads(project.get("meta") or "{}")
            except (TypeError, ValueError):
                meta = {}
            ctx = meta.get("context") or {}
            text = project.get("name") or "آزمایش"
            if ctx.get("acid_name") or ctx.get("base_name"):
                text += f" — {ctx.get('acid_name') or '—'} + {ctx.get('base_name') or '—'}"
            if project.get("created_at"):
                text += f" ({project['created_at'][:10]})"
            self.recent_list.addItem(text)
        if not experiments:
            self.recent_list.addItem("هنوز آزمایشی در تاریخچه ثبت نشده است.")
        notes = []
        if not materials:
            notes.append("ماده ذخیره‌شده‌ای وجود ندارد؛ از بانک PubChem ماده‌ای دریافت کنید.")
        if not cached:
            notes.append("کش محلی PubChem خالی است؛ نخستین جستجو داده را دریافت و ذخیره می‌کند.")
        if not experiments:
            notes.append("برای ثبت نتیجه، از صفحه گزارش‌ها «ثبت آزمایش جاری در تاریخچه» را بزنید.")
        self.notifications_label.setText(
            "اعلان‌ها: " + ("؛ ".join(notes) if notes else "همه‌چیز آماده است.")
        )
