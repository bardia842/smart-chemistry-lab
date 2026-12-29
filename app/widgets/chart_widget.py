from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg, NavigationToolbar2QT as NavigationToolbar
from matplotlib.figure import Figure
from PySide6.QtWidgets import QVBoxLayout, QWidget


class ChartWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.figure = Figure(figsize=(7, 4.2))
        self.axes = self.figure.add_subplot(111)
        self.canvas = FigureCanvasQTAgg(self.figure)
        self.toolbar = NavigationToolbar(self.canvas, self)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.canvas)
        layout.addWidget(self.toolbar)
        self.set_curve([], [])

    def set_curve(self, volumes, ph_values, equivalence_ml=None, current_volume=None, current_ph=None):
        self.axes.clear()
        if volumes and ph_values:
            self.axes.plot(volumes, ph_values, linewidth=2.2, color="#0284c7", label="pH")
            if equivalence_ml is not None:
                self.axes.axvline(equivalence_ml, color="#e11d48", linestyle="--", linewidth=1.4,
                                  label=f"Equivalence ≈ {equivalence_ml:.2f} mL")
            if current_volume is not None and current_ph is not None:
                self.axes.scatter([current_volume], [current_ph], s=55, color="#f59e0b", zorder=5,
                                  label="Current point")
        self.axes.set_xlabel("Added volume (mL)")
        self.axes.set_ylabel("pH")
        self.axes.set_title("Titration curve")
        self.axes.set_xlim(0, max([max(volumes) if volumes else 0, equivalence_ml or 0, current_volume or 0]) * 1.08 or 1)
        self.axes.set_ylim(0, 14)
        self.axes.grid(True, alpha=0.25)
        if volumes:
            self.axes.legend(loc="best", fontsize=8)
        self.figure.tight_layout()
        self.canvas.draw_idle()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.figure.tight_layout()
        self.canvas.draw_idle()
