"""Lightweight UI animations built on QPropertyAnimation.

Every helper is a no-op when animations are disabled (Settings page ->
"فعال بودن انیمیشن‌ها"), which keeps the app usable on weak machines.
Animations are short (<= 220 ms) and use easing curves only.
"""

from PySide6.QtCore import QEasingCurve, QPropertyAnimation, QVariantAnimation
from PySide6.QtWidgets import QGraphicsOpacityEffect

_enabled = True
_keep_alive = []


def set_enabled(enabled: bool):
    global _enabled
    _enabled = bool(enabled)


def is_enabled() -> bool:
    return _enabled


def fade_in(widget, duration_ms: int = 180):
    """Fade a widget from transparent to opaque."""
    if not _enabled or widget is None:
        return None
    effect = QGraphicsOpacityEffect(widget)
    effect.setOpacity(0.0)
    widget.setGraphicsEffect(effect)
    anim = QPropertyAnimation(effect, b"opacity", widget)
    anim.setDuration(duration_ms)
    anim.setStartValue(0.0)
    anim.setEndValue(1.0)
    anim.setEasingCurve(QEasingCurve.OutCubic)

    def _cleanup():
        widget.setGraphicsEffect(None)
        if anim in _keep_alive:
            _keep_alive.remove(anim)

    anim.finished.connect(_cleanup)
    _keep_alive.append(anim)
    anim.start()
    return anim


def animate_fixed_width(widget, target_width: int, duration_ms: int = 200, on_done=None):
    """Animate a widget's fixed width (used for the collapsible sidebar)."""
    if not _enabled or widget is None:
        widget.setFixedWidth(target_width)
        if on_done:
            on_done()
        return None
    start = widget.width() or widget.minimumWidth()
    anim = QVariantAnimation(widget)
    anim.setDuration(duration_ms)
    anim.setStartValue(start)
    anim.setEndValue(target_width)
    anim.setEasingCurve(QEasingCurve.OutCubic)

    def _apply(value):
        widget.setFixedWidth(int(value))

    def _done():
        widget.setFixedWidth(target_width)
        if anim in _keep_alive:
            _keep_alive.remove(anim)
        if on_done:
            on_done()

    anim.valueChanged.connect(_apply)
    anim.finished.connect(_done)
    _keep_alive.append(anim)
    anim.start()
    return anim
