import json

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QHBoxLayout, QLabel, QLineEdit, QPushButton, QTextEdit, QVBoxLayout, QWidget


class AIPanel(QWidget):
    ask_requested = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        title = QLabel("دستیار هوشمند آزمایشگاه")
        title.setObjectName("panelTitle")
        self.context_label = QLabel("زمینه آزمایش فعلی پس از هر تغییر در آزمایشگاه به‌روزرسانی می‌شود.")
        self.context_label.setWordWrap(True)
        self.transcript = QTextEdit()
        self.transcript.setReadOnly(True)
        self.transcript.setPlaceholderText("گفت‌وگو با دستیار؛ پرسش خود را پایین بنویسید و ارسال کنید.")
        self.input_edit = QLineEdit()
        self.input_edit.setPlaceholderText("مثلاً واکنش را توضیح بده، نقطه هم‌ارزی کجاست، چه فرض‌هایی لازم است؟")
        self.input_edit.returnPressed.connect(self._emit_ask)
        self.send_button = QPushButton("ارسال", self)
        self.send_button.setObjectName("primaryButton")
        self.send_button.clicked.connect(self._emit_ask)
        self.clear_button = QPushButton("پاک کردن متن")
        self.clear_button.clicked.connect(lambda: self.transcript.clear())
        row = QHBoxLayout()
        row.addWidget(self.input_edit)
        row.addWidget(self.send_button)
        row.addWidget(self.clear_button)
        layout = QVBoxLayout(self)
        layout.addWidget(title)
        layout.addWidget(self.context_label)
        layout.addWidget(self.transcript)
        layout.addLayout(row)
        self._append_system("دستیار آماده است. داده ماده‌ها از PubChem و pH از موتور محاسبات داخلی می‌آید.")

    def _emit_ask(self):
        text = self.input_edit.text().strip()
        if text:
            self.input_edit.clear()
            self.ask_requested.emit(text)

    def set_busy(self, busy: bool):
        self.send_button.setEnabled(not busy)
        self.input_edit.setEnabled(not busy)

    def set_context_summary(self, text: str):
        self.context_label.setText(text)

    def _append_system(self, text: str):
        self.transcript.append(f"<b>سامانه:</b> {text}")

    def append_user(self, text: str):
        self.transcript.append(f"<b>شما:</b> {text}")

    def append_result(self, result: dict):
        if not isinstance(result, dict):
            self.transcript.append(str(result))
            return
        if not result.get("ok") and result.get("error"):
            self.transcript.append(f"<b>خطا:</b> {result.get('error')}")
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
                lines.append(str(explanation))
            reaction = parsed.get("reaction") or {}
            if reaction.get("balanced_equation"):
                lines.append(f"<b>معادله موازنه‌شده:</b> {reaction.get('balanced_equation')}")
            if reaction.get("net_ionic_equation"):
                lines.append(f"<b>معادله یونی خالص:</b> {reaction.get('net_ionic_equation')}")
            if parsed.get("limiting_reactant"):
                lines.append(f"<b>واکنش‌دهنده محدودکننده:</b> {parsed.get('limiting_reactant')}")
            reactants = parsed.get("reactants") or []
            products = parsed.get("products") or []
            if reactants:
                lines.append(f"<b>واکنش‌دهنده‌ها:</b> {', '.join([str(x) for x in reactants])}")
            if products:
                lines.append(f"<b>فرآورده‌ها:</b> {', '.join([str(x) for x in products])}")
            assumptions = parsed.get("assumptions") or []
            if assumptions:
                lines.append("<b>فرض‌ها:</b>")
                lines.extend([f"• {item}" for item in assumptions])
            warnings = parsed.get("warnings") or []
            if warnings:
                lines.append("<b>هشدارها:</b>")
                lines.extend([f"• {item}" for item in warnings])
            validation = result.get("validation") or {}
            if validation.get("errors"):
                lines.append("<b>اعتبارسنجی:</b> " + "؛ ".join([str(e) for e in validation["errors"]]))
            if internal.get("ph") is not None:
                lines.append(f"<b>pH محاسبه‌شده توسط موتور شیمی:</b> {float(internal['ph']):.3f}")
            self.transcript.append("<br/>".join(lines))
        else:
            text = result.get("raw_text") or ""
            if text:
                self.transcript.append(f"<b>دستیار:</b><br/>{text}")
            else:
                self.transcript.append("<b>دستیار:</b> پاسخ قابل‌اعتبارسنجی دریافت نشد.")
            try:
                self.transcript.append("<pre>" + json.dumps(result, ensure_ascii=False, indent=2)[:2000] + "</pre>")
            except Exception:
                pass

    def append_error(self, message: str):
        self.transcript.append(f"<b>خطا:</b> {message}")
