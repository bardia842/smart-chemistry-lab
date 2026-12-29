import html
import json

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QHBoxLayout, QLabel, QLineEdit, QPushButton, QTextEdit, QVBoxLayout, QWidget

QUICK_QUESTIONS = [
    "واکنش را با معادله موازنه‌شده توضیح بده",
    "نقطه هم‌ارزی کجاست و چطور از نمودار خوانده می‌شود؟",
    "فرض‌ها و محدودیت‌های این مدل محاسباتی چیست؟",
]


class AIPanel(QWidget):
    ask_requested = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        title = QLabel("گفت‌وگو با دستیار آزمایشگاه")
        title.setObjectName("panelTitle")

        context_card = QWidget(self)
        context_card.setObjectName("subtleCard")
        context_layout = QVBoxLayout(context_card)
        context_layout.setContentsMargins(12, 8, 12, 8)
        self.context_label = QLabel("زمینه آزمایش فعلی پس از هر تغییر در آزمایشگاه به‌روزرسانی می‌شود.")
        self.context_label.setObjectName("hintLabel")
        self.context_label.setWordWrap(True)
        context_layout.addWidget(self.context_label)

        self.transcript = QTextEdit(self)
        self.transcript.setObjectName("chatTranscript")
        self.transcript.setReadOnly(True)
        self.transcript.setPlaceholderText("گفت‌وگو با دستیار؛ پرسش خود را پایین بنویسید و ارسال کنید.")
        self.transcript.setMinimumHeight(220)

        quick_row = QHBoxLayout()
        quick_row.setSpacing(8)
        for question in QUICK_QUESTIONS:
            button = QPushButton(question, self)
            button.setCursor(Qt.PointingHandCursor)
            button.clicked.connect(lambda _checked=False, q=question: self.ask_requested.emit(q))
            quick_row.addWidget(button)
        quick_row.addStretch()

        self.input_edit = QLineEdit(self)
        self.input_edit.setPlaceholderText("پرسش خود درباره آزمایش جاری را بنویسید...")
        self.input_edit.returnPressed.connect(self._emit_ask)
        self.send_button = QPushButton("ارسال", self)
        self.send_button.setObjectName("primaryButton")
        self.send_button.clicked.connect(self._emit_ask)
        self.clear_button = QPushButton("پاک کردن", self)
        self.clear_button.clicked.connect(lambda: self.transcript.clear())
        row = QHBoxLayout()
        row.setSpacing(8)
        row.addWidget(self.input_edit, stretch=1)
        row.addWidget(self.send_button)
        row.addWidget(self.clear_button)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)
        layout.addWidget(title)
        layout.addWidget(context_card)
        layout.addWidget(self.transcript, stretch=1)
        layout.addLayout(quick_row)
        layout.addLayout(row)
        self._append_system("دستیار آماده است. داده ماده‌ها از PubChem و pH از موتور محاسبات داخلی می‌آید؛ حافظه این گفت‌وگو بین پرسش‌ها حفظ می‌شود.")

    def _emit_ask(self):
        text = self.input_edit.text().strip()
        if text:
            self.input_edit.clear()
            self.ask_requested.emit(text)

    def set_busy(self, busy: bool):
        self.send_button.setEnabled(not busy)
        self.input_edit.setEnabled(not busy)
        self.send_button.setText("در حال ارسال..." if busy else "ارسال")

    def set_context_summary(self, text: str):
        self.context_label.setText(text)

    def _append_system(self, text: str):
        self.transcript.append(f'<div style="color:#8FA3BE"><b>سامانه:</b> {html.escape(text)}</div>')

    def append_user(self, text: str):
        self.transcript.append(
            f'<div style="background:#17324E;border-radius:10px;padding:7px 10px;margin:6px 0;color:#E7EFFA"><b>شما:</b> {html.escape(text)}</div>'
        )

    def append_result(self, result: dict):
        if not isinstance(result, dict):
            self.transcript.append(html.escape(str(result)))
            return
        if not result.get("ok") and result.get("error"):
            self.transcript.append(f'<div style="color:#FB7185"><b>خطا:</b> {html.escape(str(result.get("error")))}</div>')
            internal = result.get("internal_computation") or {}
            if internal.get("ph") is not None:
                self.transcript.append(f"<b>pH موتور شیمی:</b> {float(internal['ph']):.3f}")
            return
        parsed = result.get("parsed")
        internal = result.get("internal_computation") or {}
        if isinstance(parsed, dict):
            lines = ["<b>دستیار:</b>"]
            explanation = parsed.get("explanation_fa") or ""
            if explanation:
                lines.append(html.escape(str(explanation)))
            reaction = parsed.get("reaction") or {}
            if reaction.get("balanced_equation"):
                lines.append(f"<b>معادله موازنه‌شده:</b> {html.escape(str(reaction.get('balanced_equation')))}")
            if reaction.get("net_ionic_equation"):
                lines.append(f"<b>معادله یونی خالص:</b> {html.escape(str(reaction.get('net_ionic_equation')))}")
            if parsed.get("limiting_reactant"):
                lines.append(f"<b>واکنش‌دهنده محدودکننده:</b> {html.escape(str(parsed.get('limiting_reactant')))}")
            reactants = parsed.get("reactants") or []
            products = parsed.get("products") or []
            if reactants:
                lines.append(f"<b>واکنش‌دهنده‌ها:</b> {html.escape(', '.join([str(x) for x in reactants]))}")
            if products:
                lines.append(f"<b>فرآورده‌ها:</b> {html.escape(', '.join([str(x) for x in products]))}")
            assumptions = parsed.get("assumptions") or []
            if assumptions:
                lines.append("<b>فرض‌ها:</b>")
                lines.extend([f"• {html.escape(str(item))}" for item in assumptions])
            warnings = parsed.get("warnings") or []
            if warnings:
                lines.append("<b>هشدارها:</b>")
                lines.extend([f"• {html.escape(str(item))}" for item in warnings])
            validation = result.get("validation") or {}
            if validation.get("errors"):
                lines.append("<b>اعتبارسنجی:</b> " + html.escape("؛ ".join([str(e) for e in validation["errors"]])))
            if internal.get("ph") is not None:
                lines.append(f"<b>pH محاسبه‌شده توسط موتور شیمی:</b> {float(internal['ph']):.3f}")
            self.transcript.append("<div>" + "<br/>".join(lines) + "</div>")
        else:
            text = result.get("raw_text") or ""
            if text:
                self.transcript.append(f"<div><b>دستیار:</b><br/>{html.escape(str(text))}</div>")
            else:
                self.transcript.append("<b>دستیار:</b> پاسخ قابل‌اعتبارسنجی دریافت نشد.")
            try:
                self.transcript.append("<pre>" + html.escape(json.dumps(result, ensure_ascii=False, indent=2)[:2000]) + "</pre>")
            except Exception:
                pass

    def append_error(self, message: str):
        self.transcript.append(f'<div style="color:#FB7185"><b>خطا:</b> {html.escape(str(message))}</div>')
