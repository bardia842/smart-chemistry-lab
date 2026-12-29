import math

from PySide6.QtCore import QPoint, Qt, Signal
from PySide6.QtGui import QBrush, QColor, QFont, QLinearGradient, QMouseEvent, QPainter, QPen, QWheelEvent
from PySide6.QtWidgets import QWidget

from app.styles.theme import FONT_FAMILY
from modules.visualization.molecular_view import atoms_with_render


def _qcolor(rgb, alpha=255):
    return QColor(
        max(0, min(255, round(rgb[0] * 255))),
        max(0, min(255, round(rgb[1] * 255))),
        max(0, min(255, round(rgb[2] * 255))),
        alpha,
    )


class MoleculeViewer(QWidget):
    atom_selected = Signal(str)
    atom_selected_detail = Signal(dict)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.molecule = None
        self.style = "ball_and_stick"
        self.rot_x = -0.45
        self.rot_y = 0.65
        self.zoom = 1.0
        self.pan_x = 0.0
        self.pan_y = 0.0
        self.background_mode = "theme"  # theme | dark | light | transparent
        self._panning = False
        self.selected_index = None
        self._dragging = False
        self._last_pos = QPoint()
        self._projected = []
        self.setMinimumSize(420, 320)
        self.setMouseTracking(True)

    def set_molecule(self, molecule, style=None):
        self.molecule = molecule
        if style:
            self.style = style
        self.selected_index = None
        self.update()

    def set_style(self, style: str):
        self.style = style
        self.update()

    def reset_view(self):
        self.rot_x = -0.45
        self.rot_y = 0.65
        self.zoom = 1.0
        self.pan_x = 0.0
        self.pan_y = 0.0
        self.update()

    def set_background(self, mode: str):
        self.background_mode = mode if mode in ("theme", "dark", "light", "transparent") else "theme"
        self.update()

    def set_camera_preset(self, preset: str):
        presets = {
            "default": (-0.45, 0.65, 1.0),
            "front": (0.0, 0.0, 1.0),
            "top": (-1.45, 0.0, 1.0),
            "side": (0.0, 1.57, 1.0),
            "back": (0.0, 3.14, 1.0),
        }
        rot_x, rot_y, zoom = presets.get(preset, presets["default"])
        self.rot_x, self.rot_y, self.zoom = rot_x, rot_y, zoom
        self.pan_x = self.pan_y = 0.0
        self.update()

    def _rotate(self, x, y, z):
        cx, sx = math.cos(self.rot_x), math.sin(self.rot_x)
        y1 = y * cx - z * sx
        z1 = y * sx + z * cx
        cy, sy = math.cos(self.rot_y), math.sin(self.rot_y)
        x2 = x * cy + z1 * sy
        z2 = -x * sy + z1 * cy
        return x2, y1, z2

    def _project_all(self, width, height):
        if self.molecule is None or not self.molecule.atoms:
            self._projected = []
            return []
        data = atoms_with_render(self.molecule, self.style)
        bounds = max(float(data.get("bounds") or 1.0), 0.001)
        scale = min(width, height) * 0.34 / bounds * self.zoom
        cx, cy = width / 2.0 + self.pan_x, height / 2.0 + self.pan_y
        projected = []
        for idx, atom in enumerate(data["atoms"]):
            x, y, z = atom["pos"]
            rx, ry, rz = self._rotate(x, y, z)
            radius_factor = 0.42 if self.style == "stick" else (0.82 if self.style == "space_filling" else 0.62)
            screen_r = max(3.0, atom["radius"] * scale * radius_factor)
            projected.append({
                "index": idx,
                "element": atom["element"],
                "x": cx + rx * scale,
                "y": cy - ry * scale,
                "z": rz,
                "radius": screen_r,
                "color": atom["color"],
            })
        self._projected = projected
        return projected

    def _project_map(self, projected):
        return {item["index"]: item for item in projected}

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        w, h = max(1, self.width()), max(1, self.height())
        gradient = QLinearGradient(0, 0, w, h)
        mode = self.background_mode
        if mode != "transparent":
            if mode == "dark":
                is_dark = True
            elif mode == "light":
                is_dark = False
            else:
                is_dark = self.palette().color(self.backgroundRole()).lightness() < 128
            if is_dark:
                gradient.setColorAt(0.0, QColor("#0b1220"))
                gradient.setColorAt(1.0, QColor("#17233c"))
            else:
                gradient.setColorAt(0.0, QColor("#f8fbff"))
                gradient.setColorAt(1.0, QColor("#dbeafe"))
            painter.fillRect(self.rect(), gradient)
        if self.molecule is None or not self.molecule.atoms:
            painter.setPen(QColor("#94a3b8"))
            painter.setFont(QFont(FONT_FAMILY, 13))
            painter.drawText(
                self.rect(),
                Qt.AlignCenter | Qt.TextWordWrap,
                "ساختار سه‌بعدی مولکول پس از دریافت داده از PubChem در اینجا نمایش داده می‌شود.",
            )
            return
        projected = self._project_all(w, h)
        by_index = self._project_map(projected)
        bond_pen = QPen(QColor(226, 232, 240, 210), 3 if self.style != "space_filling" else 1)
        bond_pen.setCapStyle(Qt.RoundCap)
        painter.setPen(bond_pen)
        for bond in self.molecule.bonds:
            a = by_index.get(bond.a)
            b = by_index.get(bond.b)
            if a is None or b is None:
                continue
            if self.style == "space_filling":
                continue
            dx = b["x"] - a["x"]
            dy = b["y"] - a["y"]
            length = math.hypot(dx, dy) or 1.0
            nx, ny = -dy / length, dx / length
            order = max(1, bond.order)
            offsets = [0.0] if order == 1 else ([-4.0, 4.0] if order == 2 else [-6.0, 0.0, 6.0])
            for off in offsets:
                painter.drawLine(
                    int(a["x"] + nx * off),
                    int(a["y"] + ny * off),
                    int(b["x"] + nx * off),
                    int(b["y"] + ny * off),
                )
        for atom in sorted(projected, key=lambda item: item["z"]):
            color = _qcolor(atom["color"])
            cx, cy, r = atom["x"], atom["y"], atom["radius"]
            light = QLinearGradient(cx - r * 0.4, cy - r * 0.4, cx + r * 0.3, cy + r * 0.4)
            lighter = color.lighter(135)
            light.setColorAt(0.0, lighter)
            light.setColorAt(0.55, color)
            light.setColorAt(1.0, color.darker(135))
            painter.setBrush(QBrush(light))
            painter.setPen(QPen(QColor(15, 23, 42, 140), 1))
            painter.drawEllipse(int(cx - r), int(cy - r), int(r * 2), int(r * 2))
            if self.selected_index == atom["index"]:
                painter.setBrush(Qt.NoBrush)
                painter.setPen(QPen(QColor("#facc15"), 2.5))
                painter.drawEllipse(int(cx - r - 4), int(cy - r - 4), int((r + 4) * 2), int((r + 4) * 2))
            if r >= 10:
                painter.setPen(QColor("#ffffff"))
                painter.setFont(QFont(FONT_FAMILY, max(8, min(13, int(r * 0.75))), QFont.Bold))
                painter.drawText(int(cx - r), int(cy - r * 0.45), int(r * 2), int(r), Qt.AlignCenter, atom["element"])
        painter.setPen(QColor("#cbd5e1"))
        painter.setFont(QFont(FONT_FAMILY, 10))
        painter.drawText(12, h - 12, "بکشید تا بچرخد • اسکرول برای زوم • برای انتخاب اتم کلیک کنید")

    def mousePressEvent(self, event: QMouseEvent):
        if event.button() in (Qt.RightButton, Qt.MiddleButton) or (
            event.button() == Qt.LeftButton and event.modifiers() & Qt.ShiftModifier
        ):
            self._panning = True
            self._last_pos = event.position().toPoint()
        elif event.button() == Qt.LeftButton:
            self._dragging = True
            self._last_pos = event.position().toPoint()
            pos = event.position()
            best = None
            best_dist = None
            for atom in self._projected:
                dist = math.hypot(atom["x"] - pos.x(), atom["y"] - pos.y())
                if dist <= max(atom["radius"] + 4, 10) and (best_dist is None or dist < best_dist):
                    best = atom
                    best_dist = dist
            if best is not None:
                self.selected_index = best["index"]
                idx = best["index"]
                detail = {"index": idx, "element": best["element"]}
                if self.molecule is not None and 0 <= idx < len(self.molecule.atoms):
                    atom_obj = self.molecule.atoms[idx]
                    detail.update({
                        "x": getattr(atom_obj, "x", None),
                        "y": getattr(atom_obj, "y", None),
                        "z": getattr(atom_obj, "z", None),
                    })
                    bonds = []
                    for bond in getattr(self.molecule, "bonds", []) or []:
                        if getattr(bond, "a", None) == idx or getattr(bond, "b", None) == idx:
                            bonds.append({
                                "a": getattr(bond, "a", None),
                                "b": getattr(bond, "b", None),
                                "order": getattr(bond, "order", 1),
                            })
                    detail["bonds"] = bonds
                self.atom_selected.emit(f"اتم انتخاب‌شده: {best['element']} (#{idx + 1})")
                self.atom_selected_detail.emit(detail)
                self.update()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent):
        if self._dragging or self._panning:
            pos = event.position().toPoint()
            dx = pos.x() - self._last_pos.x()
            dy = pos.y() - self._last_pos.y()
            if self._panning:
                self.pan_x += dx
                self.pan_y += dy
            else:
                self.rot_y += dx * 0.01
                self.rot_x += dy * 0.01
            self._last_pos = pos
            self.update()
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent):
        if event.button() == Qt.LeftButton:
            self._dragging = False
        if event.button() in (Qt.RightButton, Qt.MiddleButton):
            self._panning = False
        super().mouseReleaseEvent(event)

    def wheelEvent(self, event: QWheelEvent):
        step = 1.12 if event.angleDelta().y() > 0 else 0.89
        self.zoom = max(0.35, min(3.5, self.zoom * step))
        self.update()
        super().wheelEvent(event)
