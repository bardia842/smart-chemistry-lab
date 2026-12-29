import json

from database.database_manager import DatabaseManager
from modules.ai_assistant.assistant import Assistant
from modules.ai_assistant.context_manager import ContextManager
from modules.ai_assistant.providers import GuestChatGPTProvider


class FakeProvider:
    name = "fake"

    def __init__(self):
        self.calls = []

    def complete(self, messages, temperature=0.2, **kwargs):
        self.calls.append([dict(message) for message in messages])
        payload = {
            "topic": "acid_base_neutralization",
            "status": "complete",
            "reactants": ["HA", "B"],
            "reaction": {
                "balanced_equation": "HA + B -> HB + A",
                "net_ionic_equation": "H+ + OH- -> H2O",
                "type": "neutralization",
            },
            "products": ["salt", "water"],
            "limiting_reactant": "HA",
            "explanation_fa": "آزمایش را بر اساس داده ورودی تحلیل کردم.",
            "calculation_policy": {"ph_source": "chemistry_engine", "ph_calculated_by_model": False},
            "assumptions": ["محلول ایده‌آل در 25 درجه سلسیوس"],
            "warnings": [],
        }
        return json.dumps(payload, ensure_ascii=False)


def make_assistant(tmp_path):
    db = DatabaseManager(str(tmp_path / "ai.db"))
    context = ContextManager(db)
    provider = FakeProvider()
    assistant = Assistant(provider=provider, context_manager=context, database_manager=db)
    return db, context, provider, assistant


def test_assistant_validates_json_contract(tmp_path):
    db, context, provider, assistant = make_assistant(tmp_path)
    try:
        result = assistant.ask(
            "واکنش را توضیح بده",
            {"acid_concentration": 0.1, "acid_volume_ml": 25.0, "base_concentration": 0.1, "base_volume_ml": 25.0},
        )
        assert result["ok"] is True
        assert result["parsed"]["reaction"]["balanced_equation"]
        assert result["internal_computation"]["source"] == "chemistry_engine"
    finally:
        db.close()


def test_assistant_memory_keeps_multi_turn_history(tmp_path):
    db, context, provider, assistant = make_assistant(tmp_path)
    try:
        session_id = context.create_session("آزمایش")
        first = assistant.ask("سوال اول", {"acid_name": "sample"}, session_id=session_id)
        second = assistant.ask("سوال دوم", {"acid_name": "sample"}, session_id=session_id)
        assert first["ok"] and second["ok"]
        second_messages = provider.calls[1]
        contents = [message["content"] for message in second_messages]
        assert any("سوال اول" in content for content in contents)
        assert any("balanced_equation" in content or "HA + B" in content for content in contents)
        history_roles = [m.role for m in db.list_chat_messages(session_id)]
        assert history_roles.count("user") == 2
        assert history_roles.count("assistant") == 2
    finally:
        db.close()


def test_guest_state_is_persisted_for_memory(tmp_path):
    db = DatabaseManager(str(tmp_path / "guest.db"))
    try:
        context = ContextManager(db)
        session_id = context.create_session("آزمایش")
        context.set_guest_state(session_id, "conv-1", "parent-1")
        fresh = ContextManager(db)
        assert fresh.get_guest_state(session_id) == {"conversation_id": "conv-1", "parent_id": "parent-1"}
    finally:
        db.close()


def test_guest_provider_reconstructs_snapshot_and_append_frames():
    frames = [
        {"type": "snapshot", "text": "Hello "},
        {"type": "append", "text": "world"},
    ]
    assert GuestChatGPTProvider._reconstruct(frames) == "Hello world"
