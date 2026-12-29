import math

from PySide6.QtCore import QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QBrush, QColor, QFont, QLinearGradient, QMouseEvent, QPainter, QPen
from PySide6.QtWidgets import QWidget


class LabSceneWidget(QWidget):
    drop_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.state = None
        self._angle = 0.0
        self.setMinimumSize(430, 320)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)
        self.timer.start(60)
        self._burette_rect = QRectF()

    def set_state(self, state: dict):
        self.state = state or {}
        self.update()

    def _tick(self):
        rpm = 0
        if self.state:
            rpm = int(self.state.get("stirrer_rpm") or 0)
        if rpm > 0 and self.state.get("stirrer_on"):
            self._angle = (self._angle + max(3, rpm / 45.0)) % 360
            self.update()

    def _draw_beaker(self, painter: QPainter, rect: QRectF):
        if not self.state:
            return
        x, y, w, h = rect.x(), rect.y(), rect.width(), rect.height()
        glass = QLinearGradient(x, y, x + w, y + h)
        glass.setColorAt(0.0, QColor(191, 219, 254, 70))
        glass.setColorAt(1.0, QColor(147, 197, 253, 45))
        painter.setBrush(QBrush(glass))
        painter.setPen(QPen(QColor("#7dd3fc"), 2.5))
        path_x0 = x + w * 0.18
        path_x1 = x + w * 0.82
        top = y + h * 0.08
        bottom = y + h * 0.96
        painter.drawLine(int(path_x0), int(top), int(path_x0 + 14), int(bottom))
        painter.drawLine(int(path_x1), int(top), int(path_x1 - 14), int(bottom))
        painter.drawLine(int(path_x0 + 14), int(bottom), int(path_x1 - 14), int(bottom))
        painter.drawLine(int(path_x0), int(top), int(path_x1), int(top))
        fill = float(self.state.get("beaker_fill_fraction") or 0.0)
        liquid_h = (bottom - top) * min(1.0, max(0.0, fill)) * 0.92
        if liquid_h > 2:
            color = QColor(str(self.state.get("liquid_color") or "#38bdf8"))
            color.setAlpha(205)
            liquid_gradient = QLinearGradient(x, bottom - liquid_h, x, bottom)
            liquid_gradient.setColorAt(0.0, color.lighter(125))
            liquid_gradient.setColorAt(1.0, color)
            painter.setBrush(QBrush(liquid_gradient))
            painter.setPen(Qt.NoPen)
            liq_x0 = path_x0 + 12 + (bottom - (bottom - liquid_h)) * 0.0
            taper = 14.0
            painter.drawRect(int(liq_x0), int(bottom - liquid_h), int((path_x1 - path_x0) - 24), int(liquid_h))
            painter.setPen(QPen(QColor(255, 255, 255, 120), 2))
            painter.drawLine(int(path_x0 + 22), int(bottom - liquid_h + 4), int(path_x1 - 22), int(bottom - liquid_h + 4))
            taper = taper
        if self.state.get("hotplate_on"):
            painter.setPen(QPen(QColor("#fb923c"), 3))
            for i in range(3):
                bx = x + w * (0.35 + i * 0.14)
                by = bottom - liquid_h - 12 - i * 5
                painter.drawEllipse(int(bx), int(by), 7, 7)
        if self.state.get("stirrer_on"):
            cx = x + w / 2.0
            cy = bottom - max(18.0, liquid_h * 0.18)
            ang = math.radians(self._angle)
            painter.setPen(QPen(QColor("#f8fafc"), 5))
            painter.setCapStyle(Qt.RoundCap)
            painter.drawLine(
                int(cx - math.cos(ang) * w * 0.13),
                int(cy - math.sin(ang) * 8),
                int(cx + math.cos(ang) * w * 0.13),
                int(cy + math.sin(ang) * 8),
            )
        painter.setPen(QColor("#cbd5e1"))
        painter.setFont(QFont("Segoe UI", 10, QFont.Bold))
        label = f"Beaker {float(self.state.get('beaker_volume_ml') or 0):.1f} mL"
        painter.drawText(int(x + w * 0.18), int(bottom + 18), label)

    def _draw_burette(self, painter: QPainter, rect: QRectF):
        x, y, w, h = rect.x(), rect.y(), rect.width(), rect.height()
        self._burette_rect = rect
        painter.setPen(QPen(QColor("#94a3b8"), 2))
        painter.drawLine(int(x + w * 0.82), int(y + 16), int(x + w * 0.82), int(y + h - 30))
        painter.drawLine(int(x + w * 0.62), int(y + 42), int(x + w * 0.82), int(y + 42))
        tube_x = x + w * 0.50
        tube_w = 26
        top = y + 22
        bottom = y + h * 0.58
        remaining = 50.0
        capacity = 50.0
        if self.state:
            remaining = float(self.state.get("burette_remaining_ml") or 0.0)
        frac = max(0.0, min(1.0, remaining / capacity)) if capacity else 0.0
        painter.setBrush(QBrush(QColor(219, 234, 254, 70)))
        painter.setPen(QPen(QColor("#7dd3fc"), 2))
        painter.drawRect(int(tube_x), int(top), int(tube_w), int(bottom - top))
        fill_h = (bottom - top) * frac
        if fill_h > 1:
            painter.setBrush(QBrush(QColor("#38bdf8")))
            painter.setPen(Qt.NoPen)
            painter.drawRect(int(tube_x + 2), int(bottom - fill_h), int(tube_w - 4), int(fill_h))
        painter.setPen(QPen(QColor("#e2e8f0"), 1.5))
        for i in range(6):
            yy = top + (bottom - top) * i / 5.0
            painter.drawLine(int(tube_x + tube_w), int(yy), int(tube_x + tube_w + 9), int(yy))
        painter.setPen(QPen(QColor("#7dd3fc"), 2))
        painter.drawLine(int(tube_x + tube_w / 2), int(bottom), int(tube_x + tube_w / 2), int(bottom + 22))
        painter.setPen(QColor("#fb7185"))
        painter.setBrush(QBrush(QColor("#fb7185")))
        painter.drawEllipse(int(tube_x + tube_w / 2 - 4), int(bottom + 18), 8, 12)
        painter.setPen(QColor("#cbd5e1"))
        painter.setFont(QFont("Segoe UI", 10, QFont.Bold))
        painter.drawText(int(tube_x - 28), int(top - 6), f"Burette {remaining:.1f} mL")

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        w, h = max(1, self.width()), max(1, self.height())
        bg = QLinearGradient(0, 0, 0, h)
        bg.setColorAt(0.0, QColor("#0b1220"))
        bg.setColorAt(0.72, QColor("#111c31"))
        bg.setColorAt(1.0, QColor("#1e1b3a"))
        painter.fillRect(self.rect(), bg)
        painter.setPen(QPen(QColor(56, 189, 248, 90), 1))
        for gx in range(0, w, 42):
            painter.drawLine(gx, 0, gx, int(h * 0.78))
        bench = QRectF(18, h * 0.78, w - 36, h * 0.16)
        bench_grad = QLinearGradient(bench.topLeft(), bench.bottomLeft())
        bench_grad.setColorAt(0.0, QColor("#334155"))
        bench_grad.setColorAt(1.0, QColor("#0f172a"))
        painter.setBrush(QBrush(bench_grad))
        painter.setPen(QPen(QColor("#475569")))
        painter.drawRoundedRect(bench, 12, 12)
        ph_text = "pH --"
        if self.state is not None and "ph" in self.state:
            ph_text = f"pH {float(self.state['ph']):.2f}"
        painter.setPen(QColor("#7dd3fc"))
        painter.setFont(QFont("Segoe UI", 18, QFont.Bold))
        painter.drawText(22, 34, ph_text)
        if self.state:
            status = []
            if self.state.get("stirrer_on"):
                status.append(f"Stir {int(self.state.get('stirrer_rpm') or 0)} rpm")
            if self.state.get("hotplate_on"):
                status.append(f"Heat {float(self.state.get('hotplate_temperature_c') or 0):.0f} °C")
            painter.setPen(QColor("#cbd5e1"))
            painter.setFont(QFont("Segoe UI", 10))
            painter.drawText(22, 56, "  •  ".join(status))
        beaker_rect = QRectF(w * 0.30, h * 0.30, w * 0.42, h * 0.46)
        burette_rect = QRectF(w * 0.52, h * 0.06, w * 0.42, h * 0.72)
        self._draw_burette(painter, burette_rect)
        self._draw_beaker(painter, beaker_rect)
        painter.setPen(QColor("#94a3b8"))
        painter.setFont(QFont("Segoe UI", 9))
        painter.drawText(18, h - 12, "کلیک روی بورت: افزودن قطره")

    def mousePressEvent(self, event: QMouseEvent):
        if event.button() == Qt.LeftButton and self._burette_rect.contains(event.position()):
            self.drop_requested.emit()
        super().mousePressEvent(event)
