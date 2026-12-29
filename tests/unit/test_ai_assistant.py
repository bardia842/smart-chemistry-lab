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


def test_guest_provider_reconstructs_cumulative_frames():
    frames = [
        {"message": {"content": {"parts": ["Hello "]}}},
        {"message": {"content": {"parts": ["Hello world"]}}},
    ]
    assert GuestChatGPTProvider._reconstruct(frames) == "Hello world"


def test_guest_provider_reconstructs_patch_append_frames():
    frames = [
        {"o": "append", "p": "/message/content/parts/0", "v": "Hello "},
        {"o": "patch", "v": [{"o": "append", "p": "/message/content/parts/0", "v": "world"}]},
    ]
    assert GuestChatGPTProvider._reconstruct(frames) == "Hello world"


def test_guest_provider_ignores_non_text_patch_appends():
    frames = [
        {"o": "append", "p": "/message/content/parts/0", "v": "Hello "},
        {"o": "patch", "v": [
            {"o": "append", "p": "/message/metadata/genui", "v": "DIL.render(junk)"},
            {"o": "append", "p": "/message/content/parts/0", "v": "world"},
        ]},
    ]
    assert GuestChatGPTProvider._reconstruct(frames) == "Hello world"


def test_guest_provider_reconstructs_mixed_frame_shapes():
    frames = [
        "unexpected-string-frame",
        {"message": "plain-string-message", "text": "Hello "},
        {"o": "append", "p": "/message/content/parts/0", "v": "world"},
    ]
    assert GuestChatGPTProvider._reconstruct(frames) == "Hello world"


def test_guest_provider_handles_bare_patch_lists_and_escape_wrapper():
    frames = [
        {"v": {"message": {"id": "u1", "author": {"role": "user"}, "content": {"parts": ["prompt echo"]}}}, "c": "x"},
        {"v": {"message": {"id": "a1", "author": {"role": "assistant"}, "content": {"parts": ["<escape>"]}}}, "c": "x"},
        {"o": "patch", "v": [{"o": "append", "p": "/message/content/parts/0", "v": "Hello "}]},
        {"v": [
            {"o": "append", "p": "/message/content/parts/0", "v": "world"},
            {"o": "append", "p": "/message/metadata/model_dil_v2/code", "v": "DIL junk"},
        ]},
        {"v": [{"o": "append", "p": "/message/content/parts/0", "v": "</escape>"}]},
    ]
    assert GuestChatGPTProvider._reconstruct(frames) == "Hello world"


def test_assistant_safe_parse_ignores_trailing_junk():
    text = '{"topic": "acid_base_neutralization", "status": "complete"}DIL.render(junk)'
    assert Assistant._safe_parse(text) == {"topic": "acid_base_neutralization", "status": "complete"}


class _FakeResponse:
    def __init__(self, status_code=200, payload=None, lines=None):
        self.status_code = status_code
        self._payload = payload or {}
        self._lines = lines or []
        self.text = json.dumps(self._payload, ensure_ascii=False)

    def json(self):
        return self._payload

    def iter_lines(self, decode_unicode=True):
        return iter(self._lines)

    def raise_for_status(self):
        return None


class _FakeSession:
    def __init__(self):
        self.calls = []

    def post(self, url, headers=None, json=None, timeout=None, stream=False):
        self.calls.append({"url": url, "headers": dict(headers or {}), "json": json})
        if url.endswith("/backend-api/sentinel/chat-requirements"):
            return _FakeResponse(200, {"token": "sentinel-test-token"})
        if url.endswith("/backend-anon/f/conversation/prepare"):
            return _FakeResponse(200, {"status": "ok", "conduit_token": "conduit-test-token"})
        lines = [
            'data: {"type": "snapshot", "text": "Hello ", "conversation_id": "conv-2", "message": {"id": "msg-2"}}',
            'data: {"type": "append", "text": "world", "conversation_id": "conv-2", "message": {"id": "msg-2"}}',
            "data: [DONE]",
        ]
        return _FakeResponse(200, {}, lines)


def test_guest_provider_uses_android_guest_endpoints_and_headers():
    session = _FakeSession()
    provider = GuestChatGPTProvider(session=session)
    text, conv_id, parent_id = provider.complete(
        [{"role": "user", "content": "hello"}],
        conversation_id="conv-1",
        parent_id="parent-1",
    )
    assert text == "Hello world"
    assert conv_id == "conv-2"
    assert parent_id == "msg-2"
    assert len(session.calls) == 3
    assert session.calls[0]["url"].endswith("/backend-api/sentinel/chat-requirements")
    assert session.calls[1]["url"].endswith("/backend-anon/f/conversation/prepare")
    assert session.calls[2]["url"].endswith("/backend-anon/f/conversation")
    assert session.calls[2]["headers"]["OpenAI-Sentinel-Chat-Requirements-Token"] == "sentinel-test-token"
    assert session.calls[2]["headers"]["x-conduit-token"] == "conduit-test-token"
    assert session.calls[2]["headers"]["OAI-Client-Type"] == "android"
    assert session.calls[2]["headers"]["OAI-App-Brand"] == "chatgpt_android"
    assert session.calls[2]["json"]["action"] == "next"
    assert session.calls[2]["json"]["supported_encodings"] == ["v1"]
