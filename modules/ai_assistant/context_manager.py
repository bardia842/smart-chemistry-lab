import json
import uuid
from datetime import datetime, timezone

SYSTEM_PROMPT = (
    "تو دستیار آموزشی شیمی در نرم‌افزار شبیه‌ساز خنثی‌سازی اسید و باز هستی. "
    "فقط بر اساس داده‌های ورودی تحلیل کن؛ داده ناموجود را حدس نزن. "
    "معادله واکنش را موازنه کن و واکنش‌دهنده محدودکننده را توضیح بده. "
    "مقادیر pH را محاسبه یا جعل نکن؛ pH باید توسط موتور محاسبات شیمی "
    "با مدل تعادل معتبر تعیین شود. "
    "بخش agent_tools خروجی واقعی ابزارهای موتور است و وضعیت آزمایش، نقاط اندازه‌گیری، نمونه منحنی، بیشینه شیب و پیش‌بینی تغییر حجم را دارد؛ "
    "در پرسش‌های موقعیتی فقط از همین داده‌ها استفاده کن و اگر داده‌ای وجود ندارد صریح اعلام کن. "
    "خروجی را فقط در قالب JSON مطابق ساختار تعیین‌شده برگردان."
)

OUTPUT_CONTRACT = {
    "topic": "acid_base_neutralization",
    "status": "complete",
    "reactants": [],
    "reaction": {"balanced_equation": "", "net_ionic_equation": "", "type": "neutralization"},
    "products": [],
    "limiting_reactant": "",
    "explanation_fa": "",
    "calculation_policy": {"ph_source": "chemistry_engine", "ph_calculated_by_model": False},
    "assumptions": [],
    "warnings": [],
}


class ContextManager:
    def __init__(self, database_manager):
        self.db = database_manager
        self._guest_state = {}

    def create_session(self, project_name: str = "session") -> str:
        session_id = str(uuid.uuid4())
        self.db.add_chat_message(session_id, "system", SYSTEM_PROMPT, model="system", validated=True)
        self._guest_state[session_id] = {"conversation_id": None, "parent_id": None}
        return session_id

    def add_user_message(self, session_id: str, text: str):
        self.db.add_chat_message(session_id, "user", text, validated=True)

    def add_assistant_message(self, session_id: str, text: str, model: str, validated: bool):
        self.db.add_chat_message(session_id, "assistant", text, model=model, validated=validated)

    def get_history(self, session_id: str):
        messages = self.db.list_chat_messages(session_id)
        return [{"role": m.role, "content": m.content} for m in messages]

    def set_guest_state(self, session_id: str, conversation_id, parent_id):
        state = {"conversation_id": conversation_id, "parent_id": parent_id}
        self._guest_state[session_id] = state
        if self.db is not None:
            self.db.add_chat_message(session_id, "guest_state", json.dumps(state), model="guest", validated=True)

    def get_guest_state(self, session_id: str):
        if session_id in self._guest_state:
            return self._guest_state[session_id]
        if self.db is not None:
            for message in reversed(self.db.list_chat_messages(session_id)):
                if message.role == "guest_state":
                    try:
                        state = json.loads(message.content)
                    except json.JSONDecodeError:
                        continue
                    self._guest_state[session_id] = state
                    return state
        return {"conversation_id": None, "parent_id": None}

    @staticmethod
    def build_experiment_context(acid_name, acid_conc, acid_vol_ml, base_name, base_conc,
                                 temperature_c=25.0, extra=None) -> dict:
        return {
            "experiment_id": str(uuid.uuid4())[:8],
            "acid_name": acid_name,
            "acid_concentration": acid_conc,
            "acid_volume_ml": acid_vol_ml,
            "base_name": base_name,
            "base_concentration": base_conc,
            "temperature_c": temperature_c,
            "extra": extra or {},
        }

    def build_user_prompt(self, experiment_context: dict, question: str) -> str:
        lines = ["داده آزمایش:"]
        for key, value in experiment_context.items():
            if key == "extra":
                continue
            lines.append(f"{key}: {value}")
        if experiment_context.get("extra"):
            for k, v in experiment_context["extra"].items():
                lines.append(f"{k}: {v}")
        lines.append(f"پرسش: {question}")
        return "\n".join(lines)

    def build_messages(self, experiment_context: dict, question: str, session_id: str = None):
        system_content = (
            SYSTEM_PROMPT
            + "\nپاسخ را فقط به‌صورت یک شیء JSON معتبر، بدون Markdown و بدون هیچ متن اضافی برگردان. "
            + "همه کلیدهای ساختار زیر را با همان نام‌ها پر کن و explanation_fa را به فارسی بنویس:\n"
            + json.dumps(OUTPUT_CONTRACT, ensure_ascii=False)
        )
        messages = [{"role": "system", "content": system_content}]
        rich_prompt = self.build_user_prompt(experiment_context, question)
        history = []
        if session_id and self.db is not None:
            for item in self.get_history(session_id):
                if item["role"] not in ("user", "assistant"):
                    continue
                history.append({"role": item["role"], "content": item["content"]})
        replaced = False
        for item in history:
            if item["role"] == "user" and item["content"] == question:
                item["content"] = rich_prompt
                replaced = True
        messages.extend(history)
        if not replaced:
            messages.append({"role": "user", "content": rich_prompt})
        return messages

    def build_analysis_payload(self, experiment_context: dict, question: str) -> dict:
        return {
            "experiment_context": experiment_context,
            "user_question": question,
            "output_contract": OUTPUT_CONTRACT,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
