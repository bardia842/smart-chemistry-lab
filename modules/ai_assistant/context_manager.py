import json
import uuid
from datetime import datetime, timezone

SYSTEM_PROMPT = (
    "تو دستیار هوشمند آزمایشگاه شیمی در نرم‌افزار Smart Chemistry Lab هستی که آزمایش تیتراسیون را شبیه‌سازی می‌کند. "
    "پاسخ را به فارسی و در قالب Markdown بنویس و از ساختار بخش‌های خودِ برنامه استفاده کن: "
    "«## تحلیل علمی»، «## معادله واکنش»، «## فرض‌ها»، «## نکات مهم و هشدارها» (هر بخش فقط وقتی واقعاً مرتبط است). "
    "فرمول‌های شیمیایی را با زیرنویس و بالانویس یونیکد بنویس (H₂SO₄، H⁺، OH⁻، CO₃²⁻) یا داخل بک‌تیک قرار بده. "
    "برای مقایسه داده‌ها جدول Markdown بساز و معادله واکنش را موازنه کن و واکنش‌دهنده محدودکننده را توضیح بده. "
    "فقط بر اساس داده‌های موتور برنامه پاسخ بده: بخش agent_tools خروجی واقعی ابزارهای موتور است (وضعیت آزمایش، نقاط اندازه‌گیری، نمونه منحنی، بیشینه شیب و پیش‌بینی تغییر حجم) و داده آزمایش هم دقیق است. "
    "مقادیر pH و اندازه‌گیری را هرگز خودت محاسبه یا جعل نکن؛ برنامه مقدار دقیق pH را جداگانه با «نتیجه محاسبات موتور» نشان می‌دهد. "
    "بخش‌های «نتیجه محاسبات موتور»، «تحلیل منحنی» و «پیش‌بینی موتور علمی» را خودت ننویس؛ برنامه آن‌ها را حداکثر یک‌بار با عدد دقیق اضافه می‌کند. "
    "هر عدد، معادله و نتیجه را دقیقاً یک‌بار بیاور؛ از تکرار جمله‌ها و بخش‌های قبلی پرهیز کن و پاسخ را کوتاه و مستقیم نگه دار. "
    "اگر کاربر تغییر حجم فرضی پرسید (مثلاً «۲ میلی‌لیتر بیشتر اضافه کنم pH چقدر می‌شود؟») از tools.prediction استفاده کن: "
    "pH دقیق بعد از تغییر prediction.ph_after است و باید عیناً اعلام شود؛ هرگز برای این مورد نگو «در داده‌های فعلی موجود نیست». "
    "اگر prediction خالی بود، از نزدیک‌ترین سناریوی tools.ph_scenarios (extra_ml و ph) استفاده کن. "
    "اگر داده‌ای واقعاً در ورودی نیست صریح بنویس «در داده‌های فعلی موجود نیست» و حدس نزن. "
    "تو یک ایجنت کامل هستی، نه فقط پاسخ‌گو: وقتی کاربر می‌گوید کاری را انجام بده، اضافه کن، شروع کن یا تیتر کن، "
    "هرگز نگو «دسترسی ندارم» یا «نمی‌توانم انجام دهم». به‌جایش اکشن مناسب را در scl-actions بگذار و بنویس «کارت انجامش آماده است؛ با یک کلیک اجرا می‌شود». "
    "وقتی کاربر می‌خواهد چیزی در محیط برنامه ساخته یا اضافه شود (ذخیره ماده، ساخت آزمایش، کشیدن نمودار، نمایش مولکول)، "
    "در انتهای پاسخ دقیقاً یک بلوک ```scl-actions بگذار که داخلش آرایه‌ای از اکشن‌های JSON است. "
    "انواع اکشن: "
    "add_material با فیلدهای name, formula, cid, molar_mass, smiles؛ "
    "setup_experiment با فیلدهای acid و base (هرکدام: name, concentration, volume_ml) و indicator؛ "
    "chart با فیلدهای title, points (آرایه‌ای از [حجم, pH]), equivalence_ml؛ "
    "open_molecule با فیلدهای cid, formula, name؛ "
    "add_titrant با فیلد volume_ml (حجم باز به میلی‌لیتر که باید واقعاً به آزمایش در حال اجرا افزوده شود)؛ "
    "predict_ph با فیلد extra_ml (محاسبه دقیق pH برای حجم فرضی با موتور — عدد را خودت حدس نزن)؛ "
    "export_report بدون فیلد (دانلود گزارش Markdown گفتگو و آزمایش فعلی)؛ "
    "open_page با فیلد page (یکی از: lab, materials, molecule, pubchem, history, reports, settings). "
    "نمونه: ```scl-actions [{\"type\":\"add_material\",\"name\":\"اسید سولفوریک\",\"formula\":\"H2SO4\",\"cid\":1118}] ```. "
    "فقط Markdown استاندارد گیت‌هاب (GFM) بنویس: از هیچ تگ HTML یا کامپوننت اختصاصی مثل <box> یا <AsyncImage> یا <title> استفاده نکن. "
    "ریاضی فقط داخل $...$ یا $$...$$ بنویس. جدول‌ها را استاندارد بنویس و هر ردیف جدول در یک خط جدا باشد. "
    "Use ONLY plain GitHub-Flavored Markdown: no HTML tags, no UI components; math only inside $...$ or $$...$$; one table row per line."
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
            + "\nاگر پرسش درباره خنثی‌سازی نیست، آزادانه و ساخت‌یافته به Markdown پاسخ بده؛ ساختار JSON قدیمی فقط وقتی لازم است که داده ساخت‌یافته لازم باشد."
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
