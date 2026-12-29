"""Per-message chat containers with real Markdown rendering.

Each message is its own widget: user messages sit on the right, assistant
messages on the left. Assistant bodies are rendered from Markdown via
QTextBrowser/QTextDocument (headings, lists, tables, code blocks,
blockquotes, links) — no QWebEngine involved.
"""

import html
import re
from datetime import datetime

from PySide6.QtCore import Qt, Signal, QTimer
from PySide6.QtWidgets import (
    QApplication, QFileDialog, QFrame, QHBoxLayout, QLabel, QMessageBox,
    QPushButton, QTextBrowser, QVBoxLayout, QWidget,
)

ROLE_META = {
    "user": ("شما", "👤", "chatUserCard", "ارسال شد"),
    "assistant": ("دستیار آزمایشگاه", "🤖", "chatAssistantCard", "دریافت شد"),
    "system": ("سامانه", "ℹ", "chatAssistantCard", ""),
    "error": ("خطا", "⚠", "chatErrorCard", "خطا"),
}


def _extract_code_blocks(markdown_text: str):
    return re.findall(r"```(?:\w*)\n(.*?)```", markdown_text or "", flags=re.S)


class ChatMessageWidget(QWidget):
    retry_requested = Signal(str)

    def __init__(self, role: str, body: str, plain_source: str = None,
                 status: str = None, timestamp: str = None, parent=None):
        super().__init__(parent)
        self.role = role if role in ROLE_META else "assistant"
        self.plain_source = plain_source if plain_source is not None else body
        name, icon, card_name, default_status = ROLE_META[self.role]
        self.setLayoutDirection(Qt.LeftToRight)

        card = QFrame(self)
        card.setObjectName(card_name)
        card.setMaximumWidth(780)
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(12, 8, 12, 10)
        card_layout.setSpacing(6)

        header = QHBoxLayout()
        header.setSpacing(6)
        icon_label = QLabel(icon)
        icon_label.setStyleSheet("font-size: 15px;")
        name_label = QLabel(name)
        name_label.setStyleSheet("font-weight: 800;")
        time_label = QLabel(timestamp or datetime.now().strftime("%H:%M"))
        time_label.setObjectName("hintLabel")
        status_label = QLabel(status if status is not None else default_status)
        status_label.setObjectName("hintLabel")
        header.addWidget(icon_label)
        header.addWidget(name_label)
        header.addWidget(time_label)
        header.addStretch()
        header.addWidget(status_label)
        card_layout.addLayout(header)

        self.body_browser = QTextBrowser(card)
        self.body_browser.setOpenExternalLinks(True)
        self.body_browser.setOpenLinks(True)
        self.body_browser.setLayoutDirection(Qt.RightToLeft)
        self.body_browser.setMinimumHeight(28)
        card_layout.addWidget(self.body_browser)

        actions = QHBoxLayout()
        actions.setSpacing(6)
        copy_button = QPushButton("کپی پیام")
        copy_button.setObjectName("ghostButton")
        copy_button.clicked.connect(self._copy_message)
        actions.addWidget(copy_button)
        code_blocks = _extract_code_blocks(body or "")
        if code_blocks:
            code_button = QPushButton("کپی کد")
            code_button.setObjectName("ghostButton")
            code_button.clicked.connect(
                lambda: QApplication.clipboard().setText(code_blocks[0])
            )
            actions.addWidget(code_button)
        if self.role == "assistant":
            save_button = QPushButton("ذخیره پاسخ")
            save_button.setObjectName("ghostButton")
            save_button.clicked.connect(self._save_message)
            actions.addWidget(save_button)
        if self.role == "error":
            retry_button = QPushButton("تلاش مجدد")
            retry_button.setObjectName("ghostButton")
            retry_button.clicked.connect(
                lambda: self.retry_requested.emit(self.plain_source)
            )
            actions.addWidget(retry_button)
        actions.addStretch()
        card_layout.addLayout(actions)

        outer = QHBoxLayout(self)
        outer.setContentsMargins(4, 4, 4, 4)
        outer.setSpacing(0)
        if self.role == "user":
            outer.addStretch(1)
            outer.addWidget(card, stretch=3)
        else:
            outer.addWidget(card, stretch=3)
            outer.addStretch(1)

        self.set_body(body)

    def set_body(self, body: str):
        if self.role == "user":
            escaped = html.escape(body or "")
            self.body_browser.setHtml(
                "<p style='margin:0'>" + escaped.replace("\n", "<br/>") + "</p>"
            )
        else:
            self.body_browser.setMarkdown(body or "")
        # Grow/shrink the browser to fit the rendered content so long
        # Markdown answers are fully visible without inner scrolling.
        QTimer.singleShot(0, self._fit_body_height)

    def _fit_body_height(self):
        document = self.body_browser.document()
        width = self.body_browser.viewport().width()
        if width <= 0 or document is None:
            return
        document.setTextWidth(width)
        height = int(document.size().height()) + 16
        self.body_browser.setFixedHeight(max(28, height))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._fit_body_height()

    def _copy_message(self):
        QApplication.clipboard().setText(self.plain_source or "")

    def _save_message(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "ذخیره پاسخ دستیار", "", "Markdown (*.md);;متن (*.txt)"
        )
        if not path:
            return
        try:
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(self.plain_source or "")
        except Exception as exc:  # noqa: BLE001
            QMessageBox.warning(self, "خطا", f"ذخیره پاسخ ناموفق بود:\n{exc}")
            return
        QMessageBox.information(self, "ذخیره پاسخ", f"پاسخ ذخیره شد:\n{path}")


class ChatLoadingWidget(QWidget):
    """Animated 'thinking' bubble shown while the assistant computes."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setLayoutDirection(Qt.LeftToRight)
        self._dots = 0
        card = QFrame(self)
        card.setObjectName("chatAssistantCard")
        card.setMaximumWidth(780)
        layout = QVBoxLayout(card)
        layout.setContentsMargins(12, 8, 12, 10)
        header = QHBoxLayout()
        icon_label = QLabel("🤖")
        name_label = QLabel("دستیار آزمایشگاه")
        name_label.setStyleSheet("font-weight: 800;")
        header.addWidget(icon_label)
        header.addWidget(name_label)
        header.addStretch()
        layout.addLayout(header)
        self.label = QLabel("در حال تحلیل آزمایش و محاسبه با موتور شیمی")
        self.label.setObjectName("loadingLabel")
        layout.addWidget(self.label)
        outer = QHBoxLayout(self)
        outer.setContentsMargins(4, 4, 4, 4)
        outer.addWidget(card, stretch=3)
        outer.addStretch(1)
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(450)

    def _tick(self):
        self._dots = (self._dots + 1) % 4
        self.label.setText(
            "در حال تحلیل آزمایش و محاسبه با موتور شیمی" + "…" * self._dots
        )

    def stop(self):
        self._timer.stop()
