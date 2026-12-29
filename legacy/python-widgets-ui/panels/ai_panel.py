import html
import json

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFileDialog, QHBoxLayout, QLabel, QLineEdit, QMessageBox, QPushButton,
    QScrollArea, QVBoxLayout, QWidget,
)

from app.widgets.chat_message import ChatLoadingWidget, ChatMessageWidget

QUICK_QUESTIONS = [
    "واکنش را با معادله موازنه‌شده توضیح بده",
    "نقطه هم‌ارزی کجاست و چطور از نمودار خوانده می‌شود؟",
    "فرض‌ها و محدودیت‌های این مدل محاسباتی چیست؟",
]


class AIPanel(QWidget):
    ask_requested = Signal(str)
    new_chat_requested = Signal()
    delete_chat_requested = Signal()
    clear_history_requested = Signal()
    rename_requested = Signal(str)
    stop_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        title = QLabel("گفت‌وگو با دستیار آزمایشگاه")
        title.setObjectName("panelTitle")
        self.chat_title_label = QLabel("گفت‌وگوی جاری")
        self.chat_title_label.setObjectName("hintLabel")

        context_card = QWidget(self)
        context_card.setObjectName("subtleCard")
        context_layout = QVBoxLayout(context_card)
        context_layout.setContentsMargins(12, 8, 12, 8)
        self.context_label = QLabel("زمینه آزمایش فعلی پس از هر تغییر در آزمایشگاه به‌روزرسانی می‌شود.")
        self.context_label.setObjectName("hintLabel")
        self.context_label.setWordWrap(True)
        context_layout.addWidget(self.context_label)
        self._context_summary = self.context_label.text()

        # Messages area: every message is a separate ChatMessageWidget.
        self.messages_container = QWidget()
        self.messages_layout = QVBoxLayout(self.messages_container)
        self.messages_layout.setContentsMargins(8, 8, 8, 8)
        self.messages_layout.setSpacing(8)
        self.messages_layout.addStretch(1)
        self.transcript = QScrollArea()  # compat alias for older callers
        self.transcript.setWidgetResizable(True)
        self.transcript.setWidget(self.messages_container)
        self.transcript.setMinimumHeight(220)
        self._messages = []
        self._loading_widget = None
        self._last_user_question = ""

        # Toolbar: new / rename / delete / clear / save conversation.
        self.title_edit = QLineEdit()
        self.title_edit.setPlaceholderText("عنوان گفت‌وگو...")
        rename_button = QPushButton("ثبت عنوان")
        rename_button.clicked.connect(self._emit_rename)
        self.new_chat_button = QPushButton("گفت‌وگوی جدید", self)
        self.new_chat_button.setObjectName("primaryButton")
        self.new_chat_button.clicked.connect(self.new_chat_requested.emit)
        self.delete_chat_button = QPushButton("حذف گفت‌وگو")
        self.delete_chat_button.setObjectName("dangerButton")
        self.delete_chat_button.clicked.connect(self._confirm_delete_chat)
        self.clear_button = QPushButton("پاک‌کردن تاریخچه")
        self.clear_button.clicked.connect(self._confirm_clear_history)
        self.save_conversation_button = QPushButton("ذخیره گفت‌وگو")
        self.save_conversation_button.clicked.connect(self._save_conversation)
        toolbar = QHBoxLayout()
        toolbar.setSpacing(8)
        toolbar.addWidget(self.new_chat_button)
        toolbar.addWidget(self.title_edit, stretch=1)
        toolbar.addWidget(rename_button)
        toolbar.addWidget(self.delete_chat_button)
        toolbar.addWidget(self.clear_button)
        toolbar.addWidget(self.save_conversation_button)

        quick_row = QHBoxLayout()
        quick_row.setSpacing(8)
        for question in QUICK_QUESTIONS:
            button = QPushButton(question, self)
            button.setCursor(Qt.PointingHandCursor)
            button.clicked.connect(lambda _checked=False, q=question: self._emit_ask_text(q))
            quick_row.addWidget(button)
        quick_row.addStretch()

        self.input_edit = QLineEdit(self)
        self.input_edit.setPlaceholderText("پرسش خود درباره آزمایش جاری را بنویسید...")
        self.input_edit.returnPressed.connect(lambda: self._emit_ask_text(self.input_edit.text()))
        self.send_button = QPushButton("ارسال", self)
        self.send_button.setObjectName("primaryButton")
        self.send_button.clicked.connect(lambda: self._emit_ask_text(self.input_edit.text()))
        self.stop_button = QPushButton("توقف تولید")
        self.stop_button.setEnabled(False)
        self.stop_button.clicked.connect(self.stop_requested.emit)
        row = QHBoxLayout()
        row.setSpacing(8)
        row.addWidget(self.input_edit, stretch=1)
        row.addWidget(self.send_button)
        row.addWidget(self.stop_button)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)
        title_row = QHBoxLayout()
        title_row.addWidget(title)
        title_row.addStretch()
        title_row.addWidget(self.chat_title_label)
        layout.addLayout(title_row)
        layout.addWidget(context_card)
        layout.addLayout(toolbar)
        layout.addWidget(self.transcript, stretch=1)
        layout.addLayout(quick_row)
        layout.addLayout(row)
        self.append_system(
            "دستیار آماده است. داده ماده‌ها از PubChem و pH از موتور محاسبات داخلی می‌آید؛ "
            "اعداد محاسباتی هرگز توسط مدل حدس زده نمی‌شوند."
        )

    # --- sending ------------------------------------------------------------
    def _emit_ask_text(self, text: str):
        text = (text or "").strip()
        if text:
            self.input_edit.clear()
            self.ask_requested.emit(text)

    def _emit_rename(self):
        title = self.title_edit.text().strip()
        if title:
            self.chat_title_label.setText(title)
            self.rename_requested.emit(title)

    def set_chat_title(self, title: str):
        if title:
            self.chat_title_label.setText(title)

    def _confirm_delete_chat(self):
        answer = QMessageBox.question(
            self, "حذف گفت‌وگو",
            "گفت‌وگوی جاری و پیام‌های آن حذف شود؟",
            QMessageBox.Yes | QMessageBox.No,
        )
        if answer == QMessageBox.Yes:
            self.delete_chat_requested.emit()

    def _confirm_clear_history(self):
        answer = QMessageBox.question(
            self, "پاک‌کردن تاریخچه",
            "تاریخچه پیام‌های این گفت‌وگو پاک شود؟",
            QMessageBox.Yes | QMessageBox.No,
        )
        if answer == QMessageBox.Yes:
            self.clear_history_requested.emit()

    def _save_conversation(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "ذخیره گفت‌وگو", "", "Markdown (*.md);;متن (*.txt)"
        )
        if not path:
            return
        lines = [f"# {self.chat_title_label.text()}", ""]
        for widget in self._messages:
            if isinstance(widget, ChatMessageWidget):
                lines.append(f"## {widget.plain_source[:40]}")
                lines.append(widget.plain_source or "")
                lines.append("")
        try:
            with open(path, "w", encoding="utf-8") as fh:
                fh.write("\n".join(lines))
        except Exception as exc:  # noqa: BLE001
            QMessageBox.warning(self, "خطا", f"ذخیره گفت‌وگو ناموفق بود:\n{exc}")
            return
        QMessageBox.information(self, "ذخیره گفت‌وگو", f"گفت‌وگو ذخیره شد:\n{path}")

    # --- busy / loading -------------------------------------------------------
    def set_busy(self, busy: bool):
        self.send_button.setEnabled(not busy)
        self.input_edit.setEnabled(not busy)
        self.stop_button.setEnabled(bool(busy))
        self.send_button.setText("در حال ارسال..." if busy else "ارسال")
        if busy:
            self.show_loading()
        else:
            self.hide_loading()

    def show_loading(self):
        if self._loading_widget is None:
            self._loading_widget = ChatLoadingWidget()
            self._insert_message(self._loading_widget)

    def hide_loading(self):
        if self._loading_widget is not None:
            widget = self._loading_widget
            self._loading_widget = None
            self._remove_message(widget)

    # --- message plumbing -----------------------------------------------------
    def _insert_message(self, widget):
        # Keep the trailing stretch last by inserting before it (removing a
        # QSpacerItem would delete its C++ object, so never reuse it).
        index = self.messages_layout.count() - 1
        if index < 0:
            self.messages_layout.addWidget(widget)
        else:
            self.messages_layout.insertWidget(index, widget)
        self._scroll_to_bottom()

    def _remove_message(self, widget):
        self.messages_layout.removeWidget(widget)
        widget.deleteLater()
        if widget in self._messages:
            self._messages.remove(widget)

    def _scroll_to_bottom(self):
        bar = self.transcript.verticalScrollBar()
        bar.setValue(bar.maximum())

    def _add(self, widget):
        widget.retry_requested.connect(self._emit_ask_text)
        self._messages.append(widget)
        self._insert_message(widget)
        return widget

    def clear_messages(self):
        for widget in list(self._messages):
            self.messages_layout.removeWidget(widget)
            widget.deleteLater()
        self._messages = []
        self.hide_loading()

    def load_history(self, messages):
        """Render stored messages ([{role, content, created_at}, ...])."""
        self.clear_messages()
        for message in messages or []:
            role = str(message.get("role") or "")
            content = str(message.get("content") or "")
            stamp = message.get("created_at") or None
            if role == "user":
                self.append_user(content, timestamp=stamp)
            elif role == "assistant":
                parsed_ok = False
                try:
                    data = json.loads(content)
                    parsed_ok = isinstance(data, dict)
                except (TypeError, ValueError):
                    data = None
                if parsed_ok:
                    self.append_result(data, timestamp=stamp)
                else:
                    self._add(ChatMessageWidget("assistant", content, plain_source=content, timestamp=stamp))
        self._scroll_to_bottom()

    # --- public append API (used by MainWindow / capture script) ---------------
    def append_system(self, text: str):
        return self._add(ChatMessageWidget("system", text, plain_source=text, status=""))

    def append_user(self, text: str, timestamp: str = None):
        self._last_user_question = text
        return self._add(ChatMessageWidget("user", text, plain_source=text, timestamp=timestamp))

    def append_error(self, message: str, user_question: str = None):
        question = user_question or self._last_user_question or ""
        widget = ChatMessageWidget(
            "error",
            f"پاسخ دستیار دریافت نشد.\n\n{message}",
            plain_source=question,
            status="خطا",
        )
        return self._add(widget)

    def set_context_summary(self, text: str):
        self._context_summary = text
        self.context_label.setText(text)

    # --- structured result -> Markdown -----------------------------------------
    def append_result(self, result: dict, user_question: str = None, timestamp: str = None):
        if not isinstance(result, dict):
            return self._add(ChatMessageWidget("assistant", str(result), plain_source=str(result), timestamp=timestamp))
        internal = result.get("internal_computation") or {}
        if not result.get("ok") and result.get("error"):
            lines = [f"**خطا:** {result.get('error')}"]
            if internal.get("ph") is not None:
                lines.append("")
                lines.append("## نتیجه محاسبات (موتور شیمی)")
                lines.append(f"- pH محاسبه‌شده توسط موتور شیمی: **{float(internal['ph']):.3f}**")
            widget = ChatMessageWidget(
                "error", "\n".join(lines),
                plain_source=user_question or self._last_user_question,
                timestamp=timestamp,
            )
            return self._add(widget)

        parsed = result.get("parsed")
        if isinstance(parsed, dict):
            markdown = self._result_to_markdown(parsed, internal)
            return self._add(ChatMessageWidget(
                "assistant", markdown, plain_source=markdown, timestamp=timestamp,
            ))
        text = result.get("raw_text") or ""
        if text:
            return self._add(ChatMessageWidget("assistant", text, plain_source=text, timestamp=timestamp))
        return self._add(ChatMessageWidget(
            "assistant", "پاسخ قابل‌اعتبارسنجی دریافت نشد.", timestamp=timestamp,
        ))

    def _result_to_markdown(self, parsed: dict, internal: dict) -> str:
        lines = []
        explanation = parsed.get("explanation_fa") or ""
        if explanation:
            lines.append("## تحلیل علمی")
            lines.append("")
            lines.append(str(explanation))
            lines.append("")
        reaction = parsed.get("reaction") or {}
        equations = []
        if reaction.get("balanced_equation"):
            equations.append(f"- **معادله موازنه‌شده:** `{reaction.get('balanced_equation')}`")
        if reaction.get("net_ionic_equation"):
            equations.append(f"- **معادله یونی خالص:** `{reaction.get('net_ionic_equation')}`")
        if parsed.get("limiting_reactant"):
            equations.append(f"- **واکنش‌دهنده محدودکننده:** {html.escape(str(parsed.get('limiting_reactant')))}")
        reactants = parsed.get("reactants") or []
        products = parsed.get("products") or []
        if reactants:
            equations.append("- **واکنش‌دهنده‌ها:** " + "، ".join(html.escape(str(x)) for x in reactants))
        if products:
            equations.append("- **فرآورده‌ها:** " + "، ".join(html.escape(str(x)) for x in products))
        if equations:
            lines.append("## معادله واکنش")
            lines.append("")
            lines.extend(equations)
            lines.append("")
        if internal.get("ph") is not None:
            lines.append("## نتیجه محاسبات")
            lines.append("")
            lines.append(f"- pH محاسبه‌شده توسط **موتور شیمی** (نه مدل زبانی): **{float(internal['ph']):.3f}**")
            lines.append("")
        if self._context_summary:
            lines.append("## شرایط آزمایش")
            lines.append("")
            lines.append(f"- {self._context_summary}")
            lines.append("")
        assumptions = parsed.get("assumptions") or []
        if assumptions:
            lines.append("## فرض‌ها")
            lines.append("")
            lines.extend([f"- {item}" for item in assumptions])
            lines.append("")
        warnings = parsed.get("warnings") or []
        if warnings:
            lines.append("## نکات مهم و هشدارها")
            lines.append("")
            for item in warnings:
                lines.append(f"> {item}")
            lines.append("")
        validation = {}
        lines = lines or ["پاسخ دستیار دریافت شد."]
        return "\n".join(lines).strip()
