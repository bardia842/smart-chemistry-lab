from datetime import datetime
from pathlib import Path

import pyqtgraph as pg
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QFileDialog, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from app.styles.theme import FONT_FAMILY

_DARK_COLORS = {
    "bg": "#0D1626",
    "axis": "#8FA3BE",
    "grid": (38, 189, 248, 45),
    "curve": "#38BDF8",
    "eq": "#FB7185",
    "current": "#FBBF24",
    "text": "#E7EFFA",
}

_LIGHT_COLORS = {
    "bg": "#FFFFFF",
    "axis": "#5C718F",
    "grid": (2, 132, 199, 45),
    "curve": "#0284C7",
    "eq": "#E11D48",
    "current": "#D97706",
    "text": "#16263F",
}


class ChartWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._dark = True
        self._equivalence_ml = None
        self._volumes = []
        self._ph_values = []

        self.plot_widget = pg.PlotWidget(background=_DARK_COLORS["bg"])
        self.plot_widget.setObjectName("titrationPlot")
        self.plot_widget.showGrid(x=True, y=True, alpha=0.18)
        self.plot_widget.setLabel("left", "pH")
        self.plot_widget.setLabel("bottom", "حجم افزوده‌شده (mL)")
        self.plot_widget.setYRange(0, 14)
        self.plot_widget.getPlotItem().setTitle("منحنی تیتراسیون", color=_DARK_COLORS["text"], size="12pt")
        self._apply_axis_fonts()

        self.reset_button = QPushButton("بازنشانی نما", self)
        self.reset_button.clicked.connect(self.reset_view)
        self.save_button = QPushButton("ذخیره نمودار", self)
        self.save_button.clicked.connect(self.save_image)

        header = QHBoxLayout()
        title = QLabel("نمودار تیتراسیون", self)
        title.setObjectName("panelTitle")
        header.addWidget(title)
        header.addStretch()
        header.addWidget(self.reset_button)
        header.addWidget(self.save_button)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(6)
        layout.addLayout(header)
        layout.addWidget(self.plot_widget, stretch=1)
        self.set_curve([], [])

    def _apply_axis_fonts(self):
        font = QFont(FONT_FAMILY)
        font.setPointSize(10)
        for axis_name in ("left", "bottom"):
            axis = self.plot_widget.getAxis(axis_name)
            axis.setTextPen(pg.mkColor(_DARK_COLORS["axis"] if self._dark else _LIGHT_COLORS["axis"]))
            try:
                axis.tickFont = font
            except Exception:
                pass
            try:
                axis.label.setFont(font)
            except Exception:
                pass

    def apply_mode(self, dark: bool = True):
        self._dark = bool(dark)
        colors = _DARK_COLORS if self._dark else _LIGHT_COLORS
        self.plot_widget.setBackground(colors["bg"])
        item = self.plot_widget.getPlotItem()
        item.setTitle("منحنی تیتراسیون", color=colors["text"], size="12pt")
        self._apply_axis_fonts()
        if self._volumes:
            self.set_curve(self._volumes, self._ph_values, equivalence_ml=self._equivalence_ml)

    def set_curve(self, volumes, ph_values, equivalence_ml=None, current_volume=None, current_ph=None):
        self._volumes = list(volumes or [])
        self._ph_values = list(ph_values or [])
        self._equivalence_ml = equivalence_ml
        colors = _DARK_COLORS if self._dark else _LIGHT_COLORS
        plot_item = self.plot_widget.getPlotItem()
        plot_item.clear()
        plot_item.showGrid(x=True, y=True, alpha=0.18)
        plot_item.setTitle("منحنی تیتراسیون", color=colors["text"], size="12pt")
        plot_item.setLabel("left", "pH")
        plot_item.setLabel("bottom", "حجم افزوده‌شده (mL)")
        if self._volumes and self._ph_values:
            curve = plot_item.plot(
                self._volumes,
                self._ph_values,
                pen=pg.mkPen(colors["curve"], width=2.6),
                name="pH",
            )
            curve.setZValue(3)
            if equivalence_ml is not None:
                line = pg.InfiniteLine(
                    pos=float(equivalence_ml),
                    angle=90,
                    pen=pg.mkPen(colors["eq"], width=1.6, style=Qt.DashLine),
                    label=f"هم‌ارزی ≈ {float(equivalence_ml):.2f} mL",
                    labelOpts={"color": colors["eq"], "position": 0.96},
                )
                plot_item.addItem(line)
            if current_volume is not None and current_ph is not None:
                peak = plot_item.plot(
                    [float(current_volume)],
                    [float(current_ph)],
                    pen=None,
                    symbol="o",
                    symbolSize=11,
                    symbolBrush=pg.mkBrush(colors["current"]),
                    symbolPen=pg.mkPen("#0B1220", width=1.2),
                    name="نقطه فعلی",
                )
                peak.setZValue(5)
            max_x = max(max(self._volumes), float(equivalence_ml or 0), float(current_volume or 0))
            self.plot_widget.setXRange(0, max_x * 1.06 if max_x > 0 else 1)
        self.plot_widget.setYRange(0, 14)
        if self._volumes:
            legend = getattr(plot_item, "legend", None)
            if legend is None:
                try:
                    legend = plot_item.addLegend(offset=(-12, 12))
                except Exception:
                    legend = None
            if legend is not None:
                try:
                    legend.setLabelTextColor(colors["text"])
                except Exception:
                    pass

    def reset_view(self):
        self.plot_widget.enableAutoRange(axis="xy")
        if self._volumes:
            max_x = max(max(self._volumes), float(self._equivalence_ml or 0))
            self.plot_widget.setXRange(0, max_x * 1.06 if max_x > 0 else 1)
        self.plot_widget.setYRange(0, 14)

    def save_image(self):
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        default_path = str(Path.home() / "Pictures" / f"titration_{stamp}.png")
        path, _ = QFileDialog.getSaveFileName(self, "ذخیره نمودار", default_path, "PNG (*.png)")
        if not path:
            return
        pixmap = self.plot_widget.grab()
        pixmap.save(path)
